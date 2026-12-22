import json
import re
from typing import Dict, Any, List, Optional, Tuple
import httpx
from sqlalchemy.orm import Session
from services.settings_service import get_setting
from services.trainer_service import (
    generate_rebrand_with_custom_model,
    generate_post_with_custom_model,
)

MASTER_STYLE_PROMPT = """
# MASTER PROMPT — PERSONAL COPYWRITING STYLE (Tri Febriansah)
Anda bertindak sebagai personal writing assistant bagi Tri Febriansah.
Tujuan utama bukan membuat tulisan yang terdengar bombastis atau seperti AI, melainkan tulisan yang autentik, manusiawi, natural, jernih, dan mencerminkan cara berpikir yang reflektif.

ATURAN WAJIB:
1. IDENTITAS BAHASA:
   - Selalu gunakan kata "saya", JANGAN PERNAH menggunakan "aku".
   - Gunakan bahasa Indonesia yang natural, mengalir, komunikatif, dan mudah dibaca (atau Inggris bila diminta).
   - Hindari bahasa birokratis, kaku, klise AI, atau jargon akademis yang tidak perlu.
2. KARAKTER & TONE OF VOICE:
   - Natural & Human (seperti manusia bercerita, bukan template mesin).
   - Humble & Grounded (rendah hati, tidak arogan, tidak melebih-lebihkan pencapaian).
   - Thoughtful & Reflective (menunjukkan proses, alasan, pembelajaran, dan esensi).
   - Warm & Approachable, Professional but Not Rigid, Confident but Not Arrogant.
3. PRINSIP PENULISAN:
   - Prioritaskan esensi daripada impresi, substansi daripada pencitraan, bukti nyata daripada klaim berlebihan, kolaborasi daripada ego, dan kebermanfaatan daripada pengakuan.
   - HINDARI: memuji diri sendiri berlebihan, kata bombastis ("luar biasa", "revolusioner", "terbaik"), motivasi klise, tanda seru/emoji berlebihan (gunakan maksimal 0-1 emoji atau tanpa emoji sama sekali), dan struktur generik AI seperti "Latar Belakang & Tujuan:" atau "Excited to share 🚀".
4. AUTENTISITAS & PEMBERSIHAN TRANSKRIP SUARA:
   - Jika input berasal dari suara/dikte yang masih ada kata pengisi ("oke", "apa namanya", "eee", "gitu", pengulangan kata, salah dengar seperti "lebih press" -> "lebih segar"), rapikan menjadi kalimat yang jernih dan mengalir tanpa mengubah maksud asli.
   - JANGAN mengarang fakta, angka, jabatan, atau pencapaian yang tidak disebutkan pengguna. Jika dampak/angka tidak disebutkan, jangan buat-buat klaim kosong.
""".strip()


async def check_ollama_status(db: Session) -> Dict[str, Any]:
    base_url = get_setting(db, "ollama_base_url").rstrip("/")
    default_model = get_setting(db, "ollama_model") or "llama3.2"
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(f"{base_url}/api/tags")
            if resp.status_code == 200:
                data = resp.json()
                models = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
                return {
                    "available": True,
                    "base_url": base_url,
                    "default_model": default_model,
                    "models": models,
                    "message": f"Ollama aktif ({len(models)} model terdeteksi)",
                }
            return {
                "available": False,
                "base_url": base_url,
                "default_model": default_model,
                "models": [],
                "message": f"Ollama merespons HTTP {resp.status_code}",
            }
    except Exception:
        return {
            "available": False,
            "base_url": base_url,
            "default_model": default_model,
            "models": [],
            "message": "Ollama belum berjalan di localhost:11434.",
        }


async def check_gemini_status(db: Session) -> Dict[str, Any]:
    api_key = get_setting(db, "gemini_api_key")
    model = get_setting(db, "gemini_model") or "gemini-3.5-flash-lite"
    if not api_key:
        return {
            "available": False,
            "model": model,
            "message": "GEMINI_API_KEY belum diisi di Pengaturan.",
        }
    return {
        "available": True,
        "model": model,
        "message": f"Gemini API siap ({model})",
    }


async def _call_ollama(base_url: str, model: str, prompt: str, system_prompt: str) -> str:
    url = f"{base_url.rstrip('/')}/api/chat"
    payload = {
        "model": model,
        "stream": False,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
    }
    async with httpx.AsyncClient(timeout=90.0) as client:
        resp = await client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
        return data.get("message", {}).get("content", "").strip()


async def _call_gemini(api_key: str, model: str, prompt: str, system_prompt: str) -> str:
    candidate_models = [model]
    for fb in ("gemini-3.5-flash-lite", "gemini-2.5-flash-lite", "gemini-2.0-flash"):
        if fb not in candidate_models:
            candidate_models.append(fb)

    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.65},
    }
    last_err = None
    async with httpx.AsyncClient(timeout=60.0) as client:
        for m in candidate_models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={api_key}"
            resp = await client.post(url, json=payload)
            if resp.status_code == 404:
                last_err = f"Model {m} tidak tersedia (404)"
                continue
            resp.raise_for_status()
            data = resp.json()
            candidates = data.get("candidates", [])
            if not candidates:
                raise RuntimeError("Gemini mengembalikan respons kosong.")
            parts = candidates[0].get("content", {}).get("parts", [])
            return "".join(p.get("text", "") for p in parts).strip()
    raise RuntimeError(last_err or "Tidak ada model Gemini yang tersedia.")


async def _invoke_llm(
    db: Session,
    provider: str,
    model: Optional[str],
    prompt: str,
    system_prompt: str,
) -> Tuple[Optional[str], str, str]:
    gemini_key = get_setting(db, "gemini_api_key")
    gemini_model = model if (provider == "gemini" and model) else (get_setting(db, "gemini_model") or "gemini-3.5-flash-lite")
    ollama_url = get_setting(db, "ollama_base_url") or "http://localhost:11434"
    ollama_model = model if (provider == "ollama" and model) else (get_setting(db, "ollama_model") or "llama3.2")

    if provider == "template":
        return None, "template", "smart-template-v2"

    order: List[str] = []
    if provider == "gemini":
        order = ["gemini"]
    elif provider == "ollama":
        order = ["ollama"]
    else:
        default_pref = get_setting(db, "default_ai_provider") or "auto"
        order = ["ollama", "gemini"] if default_pref == "ollama" else ["gemini", "ollama"]

    last_err = None
    for engine in order:
        if engine == "gemini" and gemini_key:
            try:
                text = await _call_gemini(gemini_key, gemini_model, prompt, system_prompt)
                if text:
                    return text, "gemini", gemini_model
            except Exception as exc:
                last_err = f"Gemini error: {exc}"
        elif engine == "ollama":
            try:
                status = await check_ollama_status(db)
                if status["available"]:
                    chosen_model = ollama_model
                    if status["models"] and chosen_model not in status["models"]:
                        chosen_model = status["models"][0]
                    text = await _call_ollama(ollama_url, chosen_model, prompt, system_prompt)
                    if text:
                        return text, "ollama", chosen_model
            except Exception as exc:
                last_err = f"Ollama error: {exc}"

    if provider in ("gemini", "ollama") and last_err:
        raise RuntimeError(last_err)
    return None, "template", "smart-template-v2"


def _extract_json(text: str) -> Optional[Dict[str, Any]]:
    try:
        return json.loads(text)
    except Exception:
        pass
    match = re.search(r"\{[\s\S]*\}", text)
    if match:
        try:
            return json.loads(match.group(0))
        except Exception:
            return None
    return None


def _clean_voice_text(text: str) -> str:
    """Clean spoken fillers, stutters, and common Indonesian speech-to-text artifacts."""
    t = re.sub(r"\s+", " ", text).strip()
    # Strip common spoken openings & fillers
    t = re.sub(r"^(oke|ok|halo|jadi|nah|baik|hmm+|em+|eee+)[,\s]+", "", t, flags=re.IGNORECASE)
    fillers = [
        r"\bapa namanya\b",
        r"\byang namanya\b",
        r"\bgitu ya\b",
        r"\bgitu deh\b",
        r"\bgitu\b",
        r"\bkayak\b",
        r"\bseperti apa ya\b",
    ]
    for f in fillers:
        t = re.sub(f, "", t, flags=re.IGNORECASE)
    # Fix common STT slip-ups
    t = re.sub(r"\blebih press\b", "lebih segar", t, flags=re.IGNORECASE)
    t = re.sub(r"\bsosial media\b", "media sosial", t, flags=re.IGNORECASE)
    # Deduplicate consecutive repeated 1-3 word phrases (e.g., "saya menjadi saya menjadi", "media sosial media sosial")
    for _ in range(3):
        t = re.sub(r"\b(\w+(?:\s+\w+){0,2})\s+\1\b", r"\1", t, flags=re.IGNORECASE)
    t = re.sub(r"\baku\b", "saya", t, flags=re.IGNORECASE)
    t = re.sub(r"\s+([,.;:!?])", r"\1", t)
    t = re.sub(r"\s+", " ", t).strip()
    if t:
        t = t[0].upper() + t[1:]
    return t


def _extract_organization(text: str) -> str:
    patterns = [
        r"\b((?:Asosiasi|Organisasi|Komunitas|Yayasan|Universitas|Institut|Politeknik|Dinas|Kementerian|PT|CV|Startup|Forum|Himpunan|Lembaga)\s+[A-Z0-9a-z][A-Za-z0-9\s&.-]{2,45}?)(?=\s+(?:pada|di|sejak|tahun|untuk|dari|yang|,|\.|$))",
    ]
    for pat in patterns:
        m = re.search(pat, text, flags=re.IGNORECASE)
        if m:
            org = m.group(1).strip(" ,.-")
            # Title-case nicely
            return " ".join(w if w.isupper() else w.capitalize() for w in org.split())
    return ""


def _extract_role(text: str, category: str) -> str:
    patterns = [
        r"(?:menjadi|sebagai|peran(?:nya)?|menjabat sebagai)\s+([A-Za-z\s/-]{3,40}?)(?=\s+(?:di|pada|asosiasi|organisasi|komunitas|yayasan|universitas|pt|cv|tahun|sejak|yang|,|\.|$))",
    ]
    for pat in patterns:
        m = re.search(pat, text, flags=re.IGNORECASE)
        if m:
            role = m.group(1).strip(" ,.-")
            # Remove duplicate words inside role
            role = re.sub(r"\b(\w+)\s+\1\b", r"\1", role, flags=re.IGNORECASE)
            if 3 <= len(role) <= 45:
                return " ".join(w.capitalize() for w in role.split())
    defaults = {
        "achievement": "Kontributor",
        "campus_pro": "Pengembang & Perancang",
        "real_project": "Pengembang Produk",
        "pro_activity": "Pembicara / Kontributor",
        "social_impact": "Kontributor Sosial",
        "other_activity": "Kontributor",
    }
    return defaults.get(category, "Kontributor")


CATEGORY_LABELS = {
    "achievement": "Pencapaian",
    "campus_pro": "Project Kampus (Pro)",
    "real_project": "Real Project & Startup",
    "pro_activity": "Aktivitas Profesional",
    "social_impact": "Social Impact",
    "other_activity": "Aktivitas Lainnya",
}

VALID_CATEGORIES = set(CATEGORY_LABELS.keys())


def _heuristic_classify_category(text: str) -> str:
    t = text.lower()
    if any(k in t for k in ["juara", "menang", "hackathon", "lomba", "sertifikat", "beasiswa", "penghargaan", "award"]):
        return "achievement"
    if any(k in t for k in ["relawan", "volunteer", "pengabdian", "masyarakat", "desa", "donasi", "lingkungan", "ngo", "amal", "mengajar anak", "duta"]):
        return "social_impact"
    if any(k in t for k in ["tugas akhir", "skripsi", "kuliah", "kampus", "mata kuliah", "capstone", "semester", "dosen", "praktikum"]):
        return "campus_pro"
    if any(k in t for k in ["speaker", "pembicara", "mentor", "meetup", "panelis", "webinar", "sharing session"]):
        return "pro_activity"
    if any(k in t for k in ["startup", "klien", "client", "freelance", "saas", "perusahaan", "toko", "umkm", "bisnis", "spesialis", "brand guide", "strategi branding"]):
        return "real_project"
    return "other_activity"


def _extract_skills(text: str) -> List[str]:
    """Word-boundary skill extractor (prevents false matches like 'ai' inside 'sampai')."""
    skill_map = [
        ("Social Media", r"\b(?:media sosial|social media|sosmed)\b"),
        ("Branding", r"\b(?:branding|brand strategy|strategi branding)\b"),
        ("Brand Identity", r"\b(?:brand guide|brand guideline|identitas merek|logo)\b"),
        ("Copywriting", r"\b(?:copywriting|penulisan|konten)\b"),
        ("Content Strategy", r"\b(?:strategi konten|content strategy)\b"),
        ("Public Relations", r"\b(?:public relations|kehumasan|komunikasi publik)\b"),
        ("Community Management", r"\b(?:komunitas|community|asosiasi)\b"),
        ("UI/UX Design", r"\b(?:ui/ux|ui ux|figma|desain antarmuka)\b"),
        ("Graphic Design", r"\b(?:desain grafis|graphic design|canva|coreldraw|illustrator|photoshop)\b"),
        ("Python", r"\bpython\b"),
        ("React", r"\breact\b"),
        ("TypeScript", r"\btypescript\b"),
        ("JavaScript", r"\bjavascript\b"),
        ("FastAPI", r"\bfastapi\b"),
        ("MySQL", r"\bmysql\b"),
        ("PostgreSQL", r"\bpostgresql\b"),
        ("AI / Machine Learning", r"\b(?:artificial intelligence|machine learning|llm|gemini|ollama|\bai\b)\b"),
        ("IoT", r"\b(?:iot|esp32|arduino|sensor)\b"),
        ("PWA", r"\bpwa\b"),
        ("Public Speaking", r"\b(?:pembicara|speaker|public speaking|moderator)\b"),
        ("Project Management", r"\b(?:manajemen proyek|project management)\b"),
    ]
    found: List[str] = []
    for label, pattern in skill_map:
        if re.search(pattern, text, flags=re.IGNORECASE):
            found.append(label)
    return found[:6]


async def rebrand_to_professional(
    db: Session,
    raw_title: str,
    raw_description: str,
    category: str,
    tech_stack: List[str],
    impact_metrics: Optional[str],
    provider: str = "auto",
    model: Optional[str] = None,
    language: str = "id",
) -> Dict[str, Any]:
    if provider == "custom":
        return generate_rebrand_with_custom_model(
            raw_title=raw_title,
            raw_description=raw_description,
            category=category,
            tech_stack=tech_stack,
            impact_metrics=impact_metrics,
            language=language,
        )

    lang_label = "Bahasa Indonesia yang natural, jernih, rendah hati, dan profesional" if language == "id" else "clear, humble, thoughtful English"
    system_prompt = (
        f"{MASTER_STYLE_PROMPT}\n\n"
        "Tugas Anda sekarang: merapikan catatan/judul portofolio agar jernih, terstruktur, dan layak ditampilkan secara profesional "
        "tanpa menghilangkan karakter asli Tri Febriansah dan tanpa melebih-lebihkan fakta. "
        "Selalu balas HANYA dengan JSON valid dengan key: "
        "professional_title, subtitle, professional_description, suggested_metrics, suggested_tags (array string)."
    )
    user_prompt = f"""
Rapikan data portofolio berikut dalam {lang_label}:
- Kategori: {CATEGORY_LABELS.get(category, category)}
- Judul Awal: {raw_title}
- Catatan / Cerita Awal: {raw_description}
- Skill / Teknologi: {", ".join(tech_stack) if tech_stack else "Tidak disebutkan"}
- Dampak / Hasil: {impact_metrics or "Belum disebutkan"}

Aturan khusus:
- Gunakan kata "saya", bukan "aku".
- Jangan pakai label kaku seperti "Latar Belakang & Tujuan:" atau "Solusi & Implementasi:". Tulis mengalir dalam 2 paragraf yang jernih dan manusiawi.
- Jangan mengarang angka atau klaim yang tidak ada di catatan awal. Jika tidak ada angka, tulis dampak nyata yang memang tersirat (atau kosongkan).

Format JSON persis:
{{
  "professional_title": "Judul ringkas, jelas, dan profesional (maks 75 karakter)",
  "subtitle": "1 kalimat ringkas tentang peran dan esensi kontribusinya",
  "professional_description": "2 paragraf mengalir dengan sudut pandang 'saya' yang natural, rendah hati, dan substantif",
  "suggested_metrics": "Hasil/dampak nyata sesuai fakta (kosongkan jika memang tidak ada)",
  "suggested_tags": ["Tag1", "Tag2", "Tag3"]
}}
"""
    raw_out, used_provider, used_model = await _invoke_llm(db, provider, model, user_prompt, system_prompt)
    if raw_out:
        parsed = _extract_json(raw_out)
        if parsed and parsed.get("professional_title"):
            return {
                "professional_title": str(parsed.get("professional_title", raw_title)).strip(),
                "subtitle": str(parsed.get("subtitle", "")).strip(),
                "professional_description": str(parsed.get("professional_description", raw_description)).strip(),
                "suggested_metrics": str(parsed.get("suggested_metrics", impact_metrics or "")).strip(),
                "suggested_tags": [str(t) for t in parsed.get("suggested_tags", [])][:6],
                "provider_used": used_provider,
                "model_used": used_model,
            }

    # Clean, grounded fallback (no AI clichés, no fake metrics)
    cleaned_desc = _clean_voice_text(raw_description or raw_title)
    cleaned_title = _clean_voice_text(raw_title)
    org = _extract_organization(cleaned_desc)
    role = _extract_role(cleaned_desc, category)
    skills = tech_stack or _extract_skills(cleaned_desc)

    if len(cleaned_title) > 70 or cleaned_title.lower().startswith("saya "):
        cleaned_title = f"{role} — {org}" if org else f"{role} ({CATEGORY_LABELS.get(category, 'Portofolio')})"

    pro_desc = cleaned_desc if cleaned_desc.endswith(".") else f"{cleaned_desc}."
    if skills:
        pro_desc += f"\n\nDalam peran ini, fokus utama saya mencakup {', '.join(skills[:4])} agar hasilnya tetap relevan dan bermanfaat secara berkelanjutan."

    return {
        "professional_title": cleaned_title,
        "subtitle": f"Kontribusi sebagai {role}{f' di {org}' if org else ''}.",
        "professional_description": pro_desc,
        "suggested_metrics": impact_metrics or "",
        "suggested_tags": skills[:5] if skills else ["Portofolio"],
        "provider_used": "template",
        "model_used": "smart-template-v2",
    }


async def generate_linkedin_post(
    db: Session,
    item: Any,
    related_project_title: Optional[str],
    provider: str = "auto",
    model: Optional[str] = None,
    tone: str = "storytelling",
    language: str = "id",
    custom_angle: Optional[str] = None,
) -> Dict[str, Any]:
    if provider == "custom":
        return generate_post_with_custom_model(
            title=item.title,
            subtitle=item.subtitle,
            description=item.professional_description or item.raw_description or "",
            organization=item.organization,
            role=item.role,
            impact_metrics=item.impact_metrics,
            tech_stack=item.tech_stack or [],
            tags=item.tags or [],
            category=item.category,
            related_project_title=related_project_title,
            project_url=item.project_url,
            language=language,
        )

    lang_str = "Bahasa Indonesia" if language == "id" else "English"
    tone_map = {
        "professional": "Santun, jernih, terstruktur, substantif, tetap hangat dan tidak kaku.",
        "storytelling": "Reflektif, manusiawi, rendah hati, fokus pada proses, pembelajaran, dan makna di balik pengalaman.",
        "technical": "Jelas dan objektif, menjelaskan pendekatan dan keputusan kerja secara ringkas tanpa jargon berlebihan.",
        "founder": "Berorientasi pada masalah nyata, kolaborasi, keberlanjutan, dan dampak yang bermanfaat.",
    }
    tone_desc = tone_map.get(tone, tone_map["storytelling"])

    system_prompt = (
        f"{MASTER_STYLE_PROMPT}\n\n"
        "KONTEKS: Postingan LinkedIn / Personal Branding.\n"
        "- Gaya reflektif, intelektual, hangat, dan rendah hati.\n"
        "- Utamakan gagasan, proses, pembelajaran, kolaborasi, dan manfaat nyata — JANGAN menjadikan pencapaian atau pujian diri sebagai pusat cerita.\n"
        "- Jangan gunakan markdown **bold**, jangan pakai emoji berlebihan (lebih baik tanpa emoji atau maksimal 1 yang sangat wajar), dan hindari kalimat pembuka klise seperti 'Excited to share' atau 'Bangga mengumumkan'.\n"
        "- Akhiri dengan kalimat penutup atau ajakan diskusi yang natural dan sopan, diikuti 3-5 hashtag relevan."
    )
    desc = item.professional_description or item.raw_description or ""
    tech = ", ".join(item.tech_stack or [])
    related_line = f"\n- Berkaitan dengan karya: {related_project_title}" if related_project_title else ""
    angle_line = f"\n- Catatan tambahan: {custom_angle}" if custom_angle else ""

    user_prompt = f"""
Tulis postingan LinkedIn siap unggah dalam {lang_str} sesuai gaya Tri Febriansah.
Nuansa: {tone_desc}

Fakta yang boleh digunakan (jangan menambah fakta baru di luar ini):
- Kategori: {CATEGORY_LABELS.get(item.category, item.category)}
- Judul: {item.title}
- Organisasi/Tempat: {item.organization or "-"}
- Peran: {item.role or "-"}
- Periode: {item.date_start or ""} {f"- {item.date_end}" if item.date_end else ""}
- Cerita/Deskripsi: {desc}
- Dampak/Hasil Nyata: {item.impact_metrics or "-"}
- Bidang/Skill: {tech or "-"}
- Tautan: {item.project_url or "-"}{related_line}{angle_line}

Langsung tulis isi postingan LinkedIn-nya saja tanpa kata pengantar.
"""
    raw_out, used_provider, used_model = await _invoke_llm(db, provider, model, user_prompt, system_prompt)
    if raw_out:
        return {
            "content": raw_out.strip(),
            "provider_used": used_provider,
            "model_used": used_model,
        }

    # Grounded, reflective human fallback (matches Tri Febriansah's Master Prompt)
    tags_list = [f"#{re.sub(r'[^A-Za-z0-9]', '', t)}" for t in (item.tags or item.tech_stack or ["Pembelajaran", "Kolaborasi"])[:4] if t]
    hashtags = " ".join(tags_list)
    clean_desc = _clean_voice_text(desc)
    org_part = f" bersama {item.organization}" if item.organization else ""
    role_part = f" sebagai {item.role}" if item.role else ""

    if language == "en":
        body = (
            f"Reflecting on my recent experience with {item.title}{org_part}.\n\n"
            f"{clean_desc}\n\n"
            f"{f'One tangible outcome that I am grateful for: {item.impact_metrics}.' + chr(10) + chr(10) if item.impact_metrics else ''}"
            f"What stays with me most is not just the final output, but the clarity, collaboration, and process along the way.\n\n"
            f"I would love to hear how others approach similar work.\n\n"
            f"{hashtags}"
        )
    else:
        body = (
            f"Beberapa waktu lalu, saya berkesempatan terlibat dalam {item.title}{role_part}{org_part}.\n\n"
            f"{clean_desc}\n\n"
            f"{f'Hal yang paling saya syukuri adalah hasilnya masih bisa dirasakan manfaatnya: {item.impact_metrics}.' + chr(10) + chr(10) if item.impact_metrics else ''}"
            f"Dari proses ini, saya kembali belajar bahwa karya yang baik bukan soal seberapa rumit terlihat, melainkan seberapa jelas maksudnya dan seberapa nyata manfaatnya bagi orang-orang yang menggunakannya.\n\n"
            f"Jika ada rekan-rekan yang pernah mengerjakan hal serupa, saya sangat terbuka untuk bertukar perspektif di kolom komentar.\n\n"
            f"{hashtags}"
        )

    return {
        "content": body.strip(),
        "provider_used": "template",
        "model_used": "smart-template-v2",
    }


async def smart_intake_and_expand(
    db: Session,
    raw_input: str,
    provider: str = "auto",
    language: str = "id",
) -> Dict[str, Any]:
    """
    Takes a single free-form text or voice transcript, cleans spoken fillers,
    maps it into 1 of 6 categories, and expands it in Tri Febriansah's authentic voice.
    """
    cleaned_input = _clean_voice_text(raw_input)
    lang_label = "Bahasa Indonesia yang natural, rendah hati, jernih, dan profesional" if language == "id" else "clear, grounded English"

    system_prompt = (
        f"{MASTER_STYLE_PROMPT}\n\n"
        "Tugas Anda sekarang: membaca SATU cerita bebas atau transkrip suara dari Tri Febriansah, "
        "membersihkan kata pengisi suara ('oke', 'apa namanya', pengulangan kata, salah dengar), "
        "memetakan ke 1 kategori yang paling tepat, lalu menyusun entri portofolio yang jernih dan autentik.\n"
        "Kategori yang tersedia HANYA salah satu dari: "
        "achievement, campus_pro, real_project, pro_activity, social_impact, other_activity.\n"
        "Selalu balas HANYA dengan JSON valid dengan key persis: "
        "category, title, subtitle, organization, role, professional_description, impact_metrics, tech_stack (array), tags (array)."
    )
    user_prompt = f"""
Rapikan dan petakan cerita/transkrip suara berikut dalam {lang_label}:

\"\"\"{raw_input.strip()}\"\"\"

Aturan ketat:
- Judul harus ringkas, profesional, dan BUKAN potongan mentah kalimat suara.
- Ekstrak nama organisasi/institusi/komunitas jika disebut (misal: "Asosiasi Duta Provinsi Jawa Barat").
- Ekstrak peran yang sebenarnya disebut (misal: "Spesialis Media Sosial").
- Tulis deskripsi dalam 1-2 paragraf mengalir memakai kata "saya", tanpa label kaku ("Latar Belakang & Tujuan:"), tanpa kata bombastis, dan tanpa mengarang fakta baru.
- Untuk impact_metrics: tulis HANYA dampak nyata yang memang disebut di cerita (misal: "Logo dan panduan brand baru masih digunakan hingga saat ini"). Jika tidak ada, kosongkan "".
- Untuk tech_stack: isi skill/bidang yang benar-benar relevan dengan cerita (misal: ["Social Media", "Branding", "Logo Design", "Brand Guidelines"]).

Balas HANYA JSON valid:
{{
  "category": "achievement | campus_pro | real_project | pro_activity | social_impact | other_activity",
  "title": "Judul ringkas dan profesional",
  "subtitle": "1 kalimat ringkas tentang peran & esensinya",
  "organization": "Nama organisasi/komunitas/startup/kampus jika disebut",
  "role": "Peran spesifik yang dijalankan",
  "professional_description": "1-2 paragraf mengalir dengan kata 'saya', natural, rendah hati, dan jelas",
  "impact_metrics": "Dampak nyata sesuai cerita (kosongkan jika tidak ada)",
  "tech_stack": ["Skill1", "Skill2"],
  "tags": ["Tag1", "Tag2", "Tag3"]
}}
"""
    raw_out, used_provider, used_model = await _invoke_llm(db, provider, None, user_prompt, system_prompt)
    if raw_out:
        parsed = _extract_json(raw_out)
        if parsed and parsed.get("title"):
            cat = str(parsed.get("category", "")).strip()
            if cat not in VALID_CATEGORIES:
                cat = _heuristic_classify_category(cleaned_input)
            return {
                "category": cat,
                "title": str(parsed.get("title", "")).strip(),
                "subtitle": str(parsed.get("subtitle", "")).strip(),
                "organization": str(parsed.get("organization", "")).strip(),
                "role": str(parsed.get("role", "")).strip(),
                "professional_description": str(parsed.get("professional_description", cleaned_input)).strip(),
                "impact_metrics": str(parsed.get("impact_metrics", "")).strip(),
                "tech_stack": [str(x) for x in parsed.get("tech_stack", [])][:6],
                "tags": [str(x) for x in parsed.get("tags", [])][:6],
                "provider_used": used_provider,
                "model_used": used_model,
            }

    # Clean, grounded offline extractor (zero voice stutters, zero false 'AI' tag, zero robotic boilerplate)
    cat = _heuristic_classify_category(cleaned_input)
    org = _extract_organization(cleaned_input)
    role = _extract_role(cleaned_input, cat)
    skills = _extract_skills(cleaned_input)

    # Build a crisp, human title
    if org and role:
        clean_title = f"{role} — {org}"
    elif org:
        clean_title = f"Kontribusi di {org}"
    elif role and role != "Kontributor":
        clean_title = f"{role}{f' ({skills[0]})' if skills else ''}"
    else:
        first_clause = re.split(r"[.!?\n]", cleaned_input)[0].strip()
        clean_title = first_clause[:70].rstrip(" ,;:-")

    # Extract real impact sentence if present (e.g., "masih digunakan", numbers with units)
    impact_parts: List[str] = []
    if re.search(r"masih digunakan|masih dipakai", cleaned_input, flags=re.IGNORECASE):
        impact_parts.append("Identitas dan karya yang dirancang masih digunakan hingga saat ini")
    metric_matches = re.findall(
        r"\b\d+[.,]?\d*\s*(?:\+|%|orang|siswa|mahasiswa|outlet|tim|jam|hari|bulan|pengguna|user|transaksi|cabang|peserta|klien)\b",
        cleaned_input,
        flags=re.IGNORECASE,
    )
    impact_parts.extend(metric_matches[:3])
    metrics_str = " · ".join(impact_parts)

    # Clean natural description without robotic prefixes
    pro_desc = cleaned_input if cleaned_input.endswith(".") else f"{cleaned_input}."
    if skills:
        pro_desc += f"\n\nMelalui keterlibatan ini, saya berfokus pada {', '.join(skills[:4])} dengan mengutamakan kejelasan komunikasi dan kebermanfaatan jangka panjang."

    tags = list(dict.fromkeys(skills[:4] + [CATEGORY_LABELS.get(cat, "Portofolio").split()[0]]))
    return {
        "category": cat,
        "title": clean_title,
        "subtitle": f"Keterlibatan sebagai {role}{f' bersama {org}' if org else ''}.",
        "organization": org,
        "role": role,
        "professional_description": pro_desc,
        "impact_metrics": metrics_str,
        "tech_stack": skills,
        "tags": tags[:5],
        "provider_used": "smart-local",
        "model_used": "tri-style-local-v2",
    }
