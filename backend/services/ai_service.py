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
            "message": "Ollama belum berjalan di localhost:11434. Install Ollama & jalankan `ollama pull llama3.2`.",
        }


async def check_gemini_status(db: Session) -> Dict[str, Any]:
    api_key = get_setting(db, "gemini_api_key")
    model = get_setting(db, "gemini_model") or "gemini-2.5-flash"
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
    # Use official Gemini REST API via httpx for clean async support without blocking event loop
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.75},
    }
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
        candidates = data.get("candidates", [])
        if not candidates:
            raise RuntimeError("Gemini mengembalikan respons kosong.")
        parts = candidates[0].get("content", {}).get("parts", [])
        return "".join(p.get("text", "") for p in parts).strip()


async def _invoke_llm(
    db: Session,
    provider: str,
    model: Optional[str],
    prompt: str,
    system_prompt: str,
) -> Tuple[Optional[str], str, str]:
    """
    Returns (text_or_none, provider_used, model_used).
    If provider == 'auto', tries Gemini (if configured) -> Ollama (if running) -> template fallback.
    """
    gemini_key = get_setting(db, "gemini_api_key")
    gemini_model = model if (provider == "gemini" and model) else (get_setting(db, "gemini_model") or "gemini-2.5-flash")
    ollama_url = get_setting(db, "ollama_base_url") or "http://localhost:11434"
    ollama_model = model if (provider == "ollama" and model) else (get_setting(db, "ollama_model") or "llama3.2")

    if provider == "template":
        return None, "template", "smart-template-v1"

    order: List[str] = []
    if provider == "gemini":
        order = ["gemini"]
    elif provider == "ollama":
        order = ["ollama"]
    else:
        default_pref = get_setting(db, "default_ai_provider") or "auto"
        if default_pref == "ollama":
            order = ["ollama", "gemini"]
        else:
            order = ["gemini", "ollama"]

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
    return None, "template", "smart-template-v1"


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
    lang_label = "Bahasa Indonesia profesional yang modern & elegan" if language == "id" else "executive, crisp English"
    system_prompt = (
        "Kamu adalah Senior Career Strategist & Tech Portfolio Consultant. "
        "Tugasmu adalah mengubah deskripsi proyek kampus/mentah menjadi studi kasus portofolio profesional "
        "level industri/startup yang menarik bagi recruiter & hiring manager. "
        "Jangan mengarang fakta yang tidak ada, tetapi angkat arsitektur, problem-solving, dan business value-nya. "
        "Selalu balas HANYA dengan JSON valid dengan key: "
        "professional_title, subtitle, professional_description, suggested_metrics, suggested_tags (array string)."
    )
    user_prompt = f"""
Ubah item berikut menjadi portofolio profesional dalam {lang_label}:
- Kategori: {category}
- Judul Awal: {raw_title}
- Deskripsi Mentah: {raw_description}
- Tech Stack: {", ".join(tech_stack) if tech_stack else "Belum ditentukan"}
- Dampak / Metrik Awal: {impact_metrics or "Belum diisi"}

Format output JSON persis:
{{
  "professional_title": "Judul proyek yang terdengar profesional & produk-oriented",
  "subtitle": "Tagline 1 kalimat singkat tentang nilai bisnis/teknisnya",
  "professional_description": "Deskripsi studi kasus terstruktur (Tantangan, Solusi & Arsitektur, Dampak) dalam 2-3 paragraf ringkas",
  "suggested_metrics": "Contoh metrik dampak yang realistis atau disempurnakan",
  "suggested_tags": ["Tag1", "Tag2", "Tag3", "Tag4"]
}}
"""
    raw_out, used_provider, used_model = await _invoke_llm(db, provider, model, user_prompt, system_prompt)
    if raw_out:
        parsed = _extract_json(raw_out)
        if parsed and parsed.get("professional_title"):
            return {
                "professional_title": str(parsed.get("professional_title", raw_title)),
                "subtitle": str(parsed.get("subtitle", "")),
                "professional_description": str(parsed.get("professional_description", raw_description)),
                "suggested_metrics": str(parsed.get("suggested_metrics", impact_metrics or "")),
                "suggested_tags": [str(t) for t in parsed.get("suggested_tags", [])][:6],
                "provider_used": used_provider,
                "model_used": used_model,
            }

    # Smart Template Fallback (works offline without API key or Ollama)
    clean_title = raw_title.strip()
    tech_str = ", ".join(tech_stack) if tech_stack else "arsitektur modern"
    if language == "en":
        pro_title = f"{clean_title} — Production-Ready Engineering Case Study"
        subtitle = f"End-to-end solution engineered with {tech_str} to solve real operational challenges."
        pro_desc = (
            f"Challenge & Objective: Designed and delivered {clean_title} to address real-world workflow bottlenecks with scalable engineering standards.\n\n"
            f"Solution & Execution: {raw_description.strip()} Built using {tech_str}, focusing on maintainability, clean UX, and measurable reliability.\n\n"
            f"Key Outcome: {impact_metrics or 'Validated through iterative testing, structured documentation, and demo-ready deployment.'}"
        )
        metrics = impact_metrics or "End-to-end prototype validated with structured user testing & clean architecture"
    else:
        pro_title = f"{clean_title} — Studi Kasus Solusi Digital Terintegrasi"
        subtitle = f"Solusi end-to-end berbasis {tech_str} yang dirancang dengan standar produksi & dampak terukur."
        pro_desc = (
            f"Latar Belakang & Tantangan: Merancang dan membangun {clean_title} untuk menjawab kebutuhan nyata secara sistematis dengan pendekatan rekayasa perangkat lunak modern.\n\n"
            f"Solusi & Implementasi: {raw_description.strip()} Dikembangkan menggunakan {tech_str} dengan fokus pada performa, kemudahan penggunaan, dan dokumentasi yang rapi.\n\n"
            f"Hasil & Dampak: {impact_metrics or 'Berhasil diuji secara menyeluruh dan siap dikembangkan lebih lanjut menuju skala produksi.'}"
        )
        metrics = impact_metrics or "Arsitektur modular, terdokumentasi lengkap, dan tervalidasi melalui pengujian fungsional"

    tags = list(dict.fromkeys((tech_stack[:3] if tech_stack else ["SoftwareEngineering"]) + ["Portfolio", "CaseStudy", "Innovation"]))
    return {
        "professional_title": pro_title,
        "subtitle": subtitle,
        "professional_description": pro_desc,
        "suggested_metrics": metrics,
        "suggested_tags": tags[:6],
        "provider_used": "template",
        "model_used": "smart-template-v1",
    }


CATEGORY_LABELS = {
    "achievement": "Pencapaian / Prestasi",
    "campus_pro": "Project Kampus (Di-branding Profesional)",
    "real_project": "Real Project Profesional / Startup",
    "pro_activity": "Aktivitas Profesional & Komunitas",
    "social_impact": "Social Impact & Pengabdian Masyarakat",
    "other_activity": "Aktivitas Lainnya & Pengembangan Diri",
}


async def generate_linkedin_post(
    db: Session,
    item: Any,
    related_project_title: Optional[str],
    provider: str = "auto",
    model: Optional[str] = None,
    tone: str = "professional",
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
        "professional": "Profesional, kredibel, ringkas, fokus pada impact & value.",
        "storytelling": "Storytelling personal yang hangat, dimulai dari hook kuat, tantangan, proses belajar, dan takeaway.",
        "technical": "Technical engineering breakdown, menyoroti arsitektur, keputusan teknis, dan hasil.",
        "founder": "Startup builder / founder mindset: problem market, eksekusi cepat, traksi, dan visi.",
    }
    tone_desc = tone_map.get(tone, tone_map["professional"])

    system_prompt = (
        "Kamu adalah LinkedIn Personal Branding & Ghostwriting Expert untuk Tech Talent, Engineer, dan Startup Builder. "
        "Buat postingan LinkedIn yang siap publish: punya hook 1-2 baris yang kuat, paragraf pendek mudah dibaca di mobile, "
        "bullet point singkat untuk highlight/impact, call-to-action (CTA) diskusi yang natural, dan 4-6 hashtag relevan. "
        "Hindari bahasa kaku atau terlalu klise. Jangan pakai markdown **bold** karena LinkedIn tidak merender markdown bold."
    )
    desc = item.professional_description or item.raw_description or ""
    tech = ", ".join(item.tech_stack or [])
    related_line = f"\n- Berkaitan dengan Real Project: {related_project_title}" if related_project_title else ""
    angle_line = f"\n- Arahan Tambahan User: {custom_angle}" if custom_angle else ""

    user_prompt = f"""
Buat postingan LinkedIn siap publish dalam {lang_str}.
Gaya bahasa: {tone_desc}

Detail Portofolio:
- Kategori: {CATEGORY_LABELS.get(item.category, item.category)}
- Judul: {item.title}
- Subjudul: {item.subtitle or "-"}
- Organisasi/Klien: {item.organization or "-"}
- Peran: {item.role or "-"}
- Periode: {item.date_start or ""} - {item.date_end or "Sekarang"}
- Deskripsi: {desc}
- Dampak/Metrik: {item.impact_metrics or "-"}
- Tech Stack: {tech or "-"}
- Link Demo/Project: {item.project_url or "-"}
- Link Repo: {item.repo_url or "-"}{related_line}{angle_line}

Langsung tulis teks postingan LinkedIn-nya saja tanpa pengantar.
"""
    raw_out, used_provider, used_model = await _invoke_llm(db, provider, model, user_prompt, system_prompt)
    if raw_out:
        return {
            "content": raw_out.strip(),
            "provider_used": used_provider,
            "model_used": used_model,
        }

    # Smart Template Fallback
    tags_list = [f"#{re.sub(r'[^A-Za-z0-9]', '', t)}" for t in (item.tags or item.tech_stack or ["Portfolio", "Tech", "Career"])[:5] if t]
    if "#LinkedIn" not in tags_list:
        tags_list.append("#PersonalBranding")
    hashtags = " ".join(tags_list)

    if language == "en":
        hook = f"Excited to share a recent milestone: {item.title} 🚀"
        body = (
            f"{hook}\n\n"
            f"{item.subtitle or desc[:220]}\n\n"
            f"Key highlights from this journey:\n"
            f"• Role: {item.role or 'Builder / Contributor'}{f' at {item.organization}' if item.organization else ''}\n"
            f"• Focus & Stack: {tech or 'End-to-end execution & problem solving'}\n"
            f"• Impact: {item.impact_metrics or 'Delivered measurable outcomes with clean documentation'}\n"
            f"{f'• Connected to: {related_project_title}' + chr(10) if related_project_title else ''}"
            f"{f'🔗 Explore more: {item.project_url}' + chr(10) if item.project_url else ''}\n"
            f"Always open to feedback and connecting with fellow builders. What are you currently working on?\n\n"
            f"{hashtags}"
        )
    else:
        hook_map = {
            "achievement": f"Bersyukur bisa berbagi pencapaian terbaru: {item.title} 🏆",
            "campus_pro": f"Dari ruang kuliah menuju standar industri — cerita di balik {item.title} 🚀",
            "real_project": f"Behind the build: bagaimana kami mengeksekusi {item.title} 💡",
            "pro_activity": f"Refleksi aktivitas profesional terbaru: {item.title} ✨",
            "social_impact": f"Karya terbaik adalah yang memberi dampak nyata bagi sesama — cerita di balik {item.title} 🌱",
            "other_activity": f"Berbagi pengalaman & pelajaran berharga dari {item.title} 🌟",
        }
        hook = hook_map.get(item.category, f"Berbagi milestone terbaru: {item.title} 🚀")
        body = (
            f"{hook}\n\n"
            f"{item.subtitle or desc[:240]}\n\n"
            f"Beberapa highlight utama yang saya pelajari & kerjakan:\n"
            f"• Peran: {item.role or 'Builder / Contributor'}{f' di {item.organization}' if item.organization else ''}\n"
            f"• Teknologi & Pendekatan: {tech or 'Eksekusi end-to-end & problem solving'}\n"
            f"• Dampak / Hasil: {item.impact_metrics or 'Terdokumentasi lengkap dan siap dikembangkan lebih lanjut'}\n"
            f"{f'• Terhubung dengan Project: {related_project_title}' + chr(10) if related_project_title else ''}"
            f"{f'🔗 Lihat detail / demo: {item.project_url}' + chr(10) if item.project_url else ''}\n"
            f"Senang sekali bisa terus belajar dan bertumbuh lewat karya nyata. Kalau ada masukan atau ingin berdiskusi soal topik ini, yuk ngobrol di kolom komentar!\n\n"
            f"{hashtags}"
        )

    return {
        "content": body.strip(),
        "provider_used": "template",
        "model_used": "smart-template-v1",
    }


VALID_CATEGORIES = {
    "achievement",
    "campus_pro",
    "real_project",
    "pro_activity",
    "social_impact",
    "other_activity",
}


def _heuristic_classify_category(text: str) -> str:
    t = text.lower()
    if any(k in t for k in ["juara", "menang", "hackathon", "lomba", "sertifikat", "beasiswa", "penghargaan", "award", "cumlaude"]):
        return "achievement"
    if any(k in t for k in ["relawan", "volunteer", "sosial", "pengabdian", "masyarakat", "desa", "donasi", "lingkungan", "ngo", "amal", "mengajar anak"]):
        return "social_impact"
    if any(k in t for k in ["tugas akhir", "skripsi", "kuliah", "kampus", "mata kuliah", "capstone", "semester", "dosen", "praktikum"]):
        return "campus_pro"
    if any(k in t for k in ["speaker", "pembicara", "mentor", "meetup", "komunitas", "panelis", "webinar", "sharing session"]):
        return "pro_activity"
    if any(k in t for k in ["startup", "klien", "client", "freelance", "saas", "produk", "perusahaan", "toko", "umkm", "produksi", "bisnis", "aplikasi"]):
        return "real_project"
    return "other_activity"


def _extract_tech_keywords(text: str) -> List[str]:
    known = [
        "Python", "React", "TypeScript", "JavaScript", "FastAPI", "Django", "Flask",
        "Node.js", "Next.js", "Vue", "Laravel", "PHP", "MySQL", "PostgreSQL", "MongoDB",
        "Docker", "Kubernetes", "AWS", "Azure", "GCP", "Flutter", "Kotlin", "Swift",
        "Tailwind", "OpenCV", "TensorFlow", "PyTorch", "Scikit-Learn", "ESP32", "IoT",
        "PWA", "Figma", "AI", "Machine Learning", "Blockchain", "Scratch", "Excel",
    ]
    lower = text.lower()
    found = [k for k in known if k.lower() in lower]
    return found[:6]


async def smart_intake_and_expand(
    db: Session,
    raw_input: str,
    provider: str = "auto",
    language: str = "id",
) -> Dict[str, Any]:
    """
    Takes a single free-form text or voice transcript, classifies it into 1 of 6 categories,
    and expands it into a complete professional portfolio entry.
    """
    lang_label = "Bahasa Indonesia profesional, ringkas, dan elegan" if language == "id" else "clean executive English"
    system_prompt = (
        "Kamu adalah AI Career & Portfolio Architect. "
        "Dari SATU cerita singkat (teks atau transkrip suara), tugasmu adalah memetakan kategori yang paling tepat "
        "dan mengembangkannya menjadi entri portofolio profesional lengkap. "
        "Kategori yang tersedia HANYA salah satu dari: "
        "achievement, campus_pro, real_project, pro_activity, social_impact, other_activity. "
        "Selalu balas HANYA dengan JSON valid dengan key persis: "
        "category, title, subtitle, organization, role, professional_description, impact_metrics, tech_stack (array), tags (array)."
    )
    user_prompt = f"""
Analisis cerita singkat / transkrip suara berikut dan petakan + kembangkan menjadi portofolio profesional dalam {lang_label}:

\"\"\"{raw_input.strip()}\"\"\"

Balas HANYA JSON valid:
{{
  "category": "achievement | campus_pro | real_project | pro_activity | social_impact | other_activity",
  "title": "Judul profesional yang kuat & jelas",
  "subtitle": "Tagline 1 kalimat singkat tentang nilai/dampaknya",
  "organization": "Nama organisasi/kampus/startup/komunitas (kosongkan jika tidak disebut)",
  "role": "Peran yang paling sesuai (mis: Lead Developer, Volunteer Educator, Co-Founder, Speaker)",
  "professional_description": "Deskripsi studi kasus profesional 2-3 paragraf ringkas (Latar Belakang, Eksekusi, Hasil)",
  "impact_metrics": "Angka/dampak nyata yang disebut atau dirapikan",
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
                cat = _heuristic_classify_category(raw_input)
            return {
                "category": cat,
                "title": str(parsed.get("title", "")).strip(),
                "subtitle": str(parsed.get("subtitle", "")).strip(),
                "organization": str(parsed.get("organization", "")).strip(),
                "role": str(parsed.get("role", "")).strip(),
                "professional_description": str(parsed.get("professional_description", raw_input)).strip(),
                "impact_metrics": str(parsed.get("impact_metrics", "")).strip(),
                "tech_stack": [str(x) for x in parsed.get("tech_stack", [])][:6],
                "tags": [str(x) for x in parsed.get("tags", [])][:6],
                "provider_used": used_provider,
                "model_used": used_model,
            }

    # Smart Offline / Custom-Trained Fallback
    cat = _heuristic_classify_category(raw_input)
    tech = _extract_tech_keywords(raw_input)

    # Extract numbers/metrics snippets from text
    metric_matches = re.findall(r"\b\d+[.,]?\d*\s*(?:\+|%|orang|siswa|mahasiswa|outlet|tim|jam|hari|bulan|pengguna|user|transaksi|cabang|peserta|klien)\b", raw_input, flags=re.IGNORECASE)
    metrics_str = " | ".join(metric_matches[:4]) if metric_matches else "Terdokumentasi lengkap dengan hasil nyata & terukur"

    # Build clean concise title from first clause
    first_sentence = re.split(r"[.!?\n]", raw_input.strip())[0].strip()
    short_title = first_sentence[:72].rstrip(" ,;:-")
    if len(short_title) < 6:
        short_title = raw_input.strip()[:72]

    role_map = {
        "achievement": "Awardee / Contributor",
        "campus_pro": "Project Lead & Developer",
        "real_project": "Builder & Engineer",
        "pro_activity": "Speaker / Mentor",
        "social_impact": "Volunteer & Community Impact Lead",
        "other_activity": "Active Organizer & Contributor",
    }
    cat_label = CATEGORY_LABELS.get(cat, "Portofolio")

    pro_desc = (
        f"Latar Belakang & Tujuan: {raw_input.strip()}\n\n"
        f"Eksekusi & Pendekatan: Dirancang dan dijalankan secara terstruktur dalam kategori {cat_label}"
        f"{f' menggunakan {', '.join(tech)}' if tech else ''}, dengan fokus pada kualitas hasil dan dampak nyata.\n\n"
        f"Dampak & Pembelajaran: {metrics_str}."
    )

    tags = list(dict.fromkeys(tech[:3] + [cat.replace("_", "").title(), "Portfolio"]))
    return {
        "category": cat,
        "title": short_title[0].upper() + short_title[1:] if short_title else "Karya Baru",
        "subtitle": f"Inisiatif {cat_label} yang dikembangkan secara terstruktur dan berdampak nyata.",
        "organization": "",
        "role": role_map.get(cat, "Contributor"),
        "professional_description": pro_desc,
        "impact_metrics": metrics_str,
        "tech_stack": tech,
        "tags": tags[:6],
        "provider_used": "smart-local",
        "model_used": "smart-intake-v1",
    }
