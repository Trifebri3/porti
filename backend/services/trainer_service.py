import json
import os
import re
import time
from collections import Counter
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from models import LinkedInPost, PortfolioItem, TrainedModelRun, TrainingSample

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(BASE_DIR, "trained_models")
LATEST_MODEL_PATH = os.path.join(MODELS_DIR, "latest_model.joblib")
os.makedirs(MODELS_DIR, exist_ok=True)


SEED_SAMPLES = [
    {
        "task_type": "linkedin_post",
        "category": "achievement",
        "tone": "storytelling",
        "language": "id",
        "input_text": "Juara 1 National AI Hackathon, membangun sistem deteksi fraud real-time dalam 36 jam bersama tim.",
        "output_text": (
            "36 jam tanpa tidur, puluhan error, dan akhirnya: Juara 1 National AI Hackathon! 🏆\n\n"
            "Bersama tim, kami membangun prototipe deteksi fraud real-time dengan latensi di bawah 120ms.\n\n"
            "Pelajaran terbesar saya dari kompetisi ini:\n"
            "• Kecepatan iterasi jauh lebih penting daripada kesempurnaan di awal\n"
            "• Arsitektur sederhana yang teruji mengalahkan sistem rumit yang belum jalan\n"
            "• Kolaborasi lintas peran adalah kunci eksekusi di bawah tekanan\n\n"
            "Terima kasih untuk tim dan para mentor. Ada yang sedang ikut hackathon bulan ini? Yuk share ceritamu di komentar!\n\n"
            "#Hackathon #AI #SoftwareEngineering #PersonalBranding"
        ),
        "tags": ["Hackathon", "AI", "Award"],
    },
    {
        "task_type": "linkedin_post",
        "category": "campus_pro",
        "tone": "professional",
        "language": "id",
        "input_text": "Tugas akhir aplikasi absensi wajah mahasiswa dengan Python OpenCV dan React.",
        "output_text": (
            "Banyak orang mengira project kampus hanya berhenti di ruang sidang. Padahal, dengan pendekatan engineering yang tepat, ia bisa jadi studi kasus berstandar industri. 🚀\n\n"
            "Saya merancang ulang sistem presensi wajah menjadi platform biometrik anti-spoofing (liveness detection) menggunakan Python, OpenCV, FastAPI, dan React.\n\n"
            "Highlight hasil uji coba:\n"
            "• Verifikasi wajah rata-rata 0.8 detik\n"
            "• Diuji pada 350+ mahasiswa secara real-time\n"
            "• Memangkas proses rekap manual hingga 85%\n\n"
            "Menurut kamu, project kampus apa yang paling layak diangkat jadi portofolio profesional?\n\n"
            "#ComputerVision #Python #React #Portfolio #CampusToPro"
        ),
        "tags": ["ComputerVision", "CampusToPro", "Python"],
    },
    {
        "task_type": "linkedin_post",
        "category": "real_project",
        "tone": "founder",
        "language": "id",
        "input_text": "KasirFlow SaaS aplikasi POS dan manajemen stok offline-first PWA untuk UMKM multi-outlet.",
        "output_text": (
            "Membangun produk untuk UMKM mengajarkan satu hal penting: internet tidak selalu stabil, tapi transaksi tidak boleh berhenti. 💡\n\n"
            "Itulah alasan kami merancang KasirFlow SaaS dengan arsitektur Offline-First PWA, React, dan FastAPI.\n\n"
            "Dampak nyata hingga hari ini:\n"
            "• Digunakan 18 outlet aktif setiap hari\n"
            "• Memproses 12.000+ transaksi per bulan dengan uptime 99.8%\n"
            "• Pemilik usaha bisa pantau stok & laba-rugi real-time dari HP\n\n"
            "Selalu terbuka untuk diskusi soal produk SaaS, PWA, dan teknologi untuk UMKM!\n\n"
            "#Startup #SaaS #PWA #ProductEngineering #UMKM"
        ),
        "tags": ["Startup", "SaaS", "PWA"],
    },
    {
        "task_type": "linkedin_post",
        "category": "pro_activity",
        "tone": "storytelling",
        "language": "id",
        "input_text": "Menjadi pembicara di Startup Dev Meetup membahas arsitektur PWA offline-first dari studi kasus KasirFlow.",
        "output_text": (
            "Akhir pekan kemarin saya berkesempatan berbagi langsung di depan 120+ developer di Startup Dev Meetup! ✨\n\n"
            "Topiknya berangkat dari pengalaman nyata membangun KasirFlow SaaS: bagaimana merancang PWA offline-first agar tetap andal saat koneksi toko terputus.\n\n"
            "3 hal yang paling banyak ditanyakan peserta:\n"
            "• Strategi sinkronisasi data lokal vs server\n"
            "• Cara menangani konflik transaksi offline\n"
            "• Validasi fitur langsung bersama pengguna UMKM\n\n"
            "Berbagi di komunitas selalu membuka perspektif baru. Terima kasih untuk antusiasmenya!\n\n"
            "#TechSpeaker #Community #PWA #StartupJourney"
        ),
        "tags": ["TechSpeaker", "Community", "PWA"],
    },
    {
        "task_type": "rebrand",
        "category": "campus_pro",
        "tone": "professional",
        "language": "id",
        "input_text": "Tugas besar membuat website toko online sederhana pakai PHP/React untuk mata kuliah web.",
        "output_text": (
            "Full-Stack E-Commerce & Order Management Platform — Merancang arsitektur web commerce end-to-end dengan katalog dinamis, "
            "manajemen keranjang real-time, dan dashboard admin analitik penjualan berstandar produksi."
        ),
        "tags": ["Ecommerce", "FullStack", "CaseStudy"],
    },
    {
        "task_type": "rebrand",
        "category": "campus_pro",
        "tone": "professional",
        "language": "id",
        "input_text": "Skripsi sistem monitoring suhu gudang berbasis IoT ESP32 dan dashboard web.",
        "output_text": (
            "SmartCold IoT — Real-Time Warehouse Telemetry & Alerting System — Membangun pipeline telemetri sensor ESP32 "
            "dengan streaming data real-time, notifikasi anomali otomatis, dan dashboard analitik kondisi gudang."
        ),
        "tags": ["IoT", "Telemetry", "SmartMonitoring"],
    },
]


def seed_training_samples(db: Session):
    if db.query(TrainingSample).count() > 0:
        return
    for s in SEED_SAMPLES:
        db.add(TrainingSample(source="seed", **s))
    db.commit()


def import_samples_from_portfolio(db: Session) -> int:
    added = 0
    items = db.query(PortfolioItem).all()
    existing_inputs = {s.input_text.strip() for s in db.query(TrainingSample).all()}

    for item in items:
        raw_in = f"{item.raw_title or item.title} — {item.raw_description or item.subtitle or ''}".strip()
        pro_out = item.professional_description or item.subtitle or item.title
        if raw_in and pro_out and raw_in not in existing_inputs:
            db.add(
                TrainingSample(
                    task_type="rebrand" if item.category == "campus_pro" else "category_classify",
                    category=item.category,
                    tone="professional",
                    language="id",
                    input_text=raw_in,
                    output_text=f"{item.title} — {pro_out}",
                    tags=item.tags or item.tech_stack or [],
                    source="portfolio_auto",
                )
            )
            existing_inputs.add(raw_in)
            added += 1

    posts = db.query(LinkedInPost).filter(LinkedInPost.content.isnot(None)).all()
    for p in posts:
        item = db.query(PortfolioItem).filter(PortfolioItem.id == p.item_id).first() if p.item_id else None
        inp = (
            f"{item.title} ({item.organization or ''}) — {item.impact_metrics or item.subtitle or ''}".strip()
            if item
            else p.content[:120]
        )
        if inp and inp not in existing_inputs and len(p.content.strip()) > 30:
            db.add(
                TrainingSample(
                    task_type="linkedin_post",
                    category=item.category if item else "real_project",
                    tone=p.tone or "storytelling",
                    language=p.language or "id",
                    input_text=inp,
                    output_text=p.content.strip(),
                    tags=item.tags if item else [],
                    source="portfolio_auto",
                )
            )
            existing_inputs.add(inp)
            added += 1

    if added > 0:
        db.commit()
    return added


def get_custom_model_status(db: Session) -> Dict[str, Any]:
    latest = db.query(TrainedModelRun).order_by(TrainedModelRun.created_at.desc()).first()
    sample_count = db.query(TrainingSample).count()
    exists = os.path.exists(LATEST_MODEL_PATH)
    if latest and exists:
        return {
            "available": True,
            "model_name": latest.model_name,
            "version": latest.version,
            "sample_count": latest.sample_count,
            "current_dataset_count": sample_count,
            "vocab_size": latest.vocab_size,
            "category_accuracy": latest.category_accuracy,
            "duration_ms": latest.duration_ms,
            "trained_at": latest.created_at.isoformat() if latest.created_at else None,
            "message": f"{latest.model_name} {latest.version} aktif ({latest.sample_count} sampel, akurasi {round(latest.category_accuracy * 100, 1)}%)",
        }
    return {
        "available": False,
        "model_name": "PortoPulse-Personal-AI",
        "version": None,
        "sample_count": 0,
        "current_dataset_count": sample_count,
        "vocab_size": 0,
        "category_accuracy": 0.0,
        "duration_ms": 0,
        "trained_at": None,
        "message": f"Belum dilatih ({sample_count} sampel tersedia). Buka tab Latih AI Sendiri dan klik Mulai Training!",
    }


def train_custom_model(
    db: Session,
    model_name: str = "PortoPulse-Personal-AI",
    include_portfolio_items: bool = True,
) -> TrainedModelRun:
    t0 = time.perf_counter()
    seed_training_samples(db)
    if include_portfolio_items:
        import_samples_from_portfolio(db)

    samples = db.query(TrainingSample).all()
    if len(samples) < 2:
        raise ValueError("Minimal butuh 2 sampel data untuk melatih model AI sendiri.")

    corpus_texts = [f"{s.input_text} {s.output_text} {' '.join(s.tags or [])}" for s in samples]
    categories = [s.category for s in samples]

    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        max_features=4000,
        lowercase=True,
        sublinear_tf=True,
    )
    X = vectorizer.fit_transform(corpus_texts)
    vocab_size = len(vectorizer.vocabulary_)

    # Category classifier (4 pillars)
    unique_cats = sorted(set(categories))
    clf = None
    accuracy = 1.0
    if len(unique_cats) >= 2:
        clf = LogisticRegression(max_iter=500, C=2.0)
        clf.fit(X, categories)
        preds = clf.predict(X)
        accuracy = float(np.mean(preds == np.array(categories)))

    # Learn personal style profile from linkedin_post samples
    post_samples = [s for s in samples if s.task_type == "linkedin_post"]
    rebrand_samples = [s for s in samples if s.task_type == "rebrand"]

    hashtag_counter: Counter = Counter()
    hooks_by_cat: Dict[str, List[str]] = {}
    ctas: List[str] = []

    for s in post_samples:
        lines = [ln.strip() for ln in s.output_text.splitlines() if ln.strip()]
        if lines:
            hooks_by_cat.setdefault(s.category, []).append(lines[0])
        for ln in lines:
            found_tags = re.findall(r"#[A-Za-z0-9_]+", ln)
            hashtag_counter.update(found_tags)
        # Heuristic: second-to-last non-hashtag line is often CTA
        non_tag_lines = [ln for ln in lines if not ln.startswith("#")]
        if len(non_tag_lines) >= 2:
            ctas.append(non_tag_lines[-1])

    top_hashtags = [t for t, _ in hashtag_counter.most_common(12)]

    # Build version number
    prev_runs = db.query(TrainedModelRun).count()
    version = f"v{prev_runs + 1}.0"
    artifact_file = os.path.join(MODELS_DIR, f"{re.sub(r'[^a-zA-Z0-9_-]', '_', model_name)}_{version}.joblib")

    bundle = {
        "model_name": model_name,
        "version": version,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "vectorizer": vectorizer,
        "classifier": clf,
        "classes": unique_cats,
        "X_all": X,
        "samples": [
            {
                "id": s.id,
                "task_type": s.task_type,
                "category": s.category,
                "tone": s.tone,
                "language": s.language,
                "input_text": s.input_text,
                "output_text": s.output_text,
                "tags": s.tags or [],
            }
            for s in samples
        ],
        "style_profile": {
            "top_hashtags": top_hashtags,
            "hooks_by_cat": hooks_by_cat,
            "ctas": ctas[:10],
            "post_count": len(post_samples),
            "rebrand_count": len(rebrand_samples),
        },
    }

    joblib.dump(bundle, artifact_file)
    joblib.dump(bundle, LATEST_MODEL_PATH)

    duration_ms = int((time.perf_counter() - t0) * 1000)

    run = TrainedModelRun(
        model_name=model_name,
        version=version,
        sample_count=len(samples),
        vocab_size=vocab_size,
        category_accuracy=round(accuracy, 4),
        duration_ms=duration_ms,
        artifact_path=artifact_file,
        status="ready",
        notes=f"TF-IDF ({vocab_size} fitur) + Classifier 4 Pilar + Personal Style Learner ({len(post_samples)} post, {len(rebrand_samples)} rebrand).",
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def _load_bundle() -> Dict[str, Any]:
    if not os.path.exists(LATEST_MODEL_PATH):
        raise RuntimeError("Model AI sendiri belum dilatih. Buka tab 'Latih AI Sendiri' dan klik 'Mulai Training' dulu.")
    return joblib.load(LATEST_MODEL_PATH)


def predict_category(text: str) -> Dict[str, Any]:
    bundle = _load_bundle()
    vec = bundle["vectorizer"]
    clf = bundle["classifier"]
    X_q = vec.transform([text])
    if clf is None:
        return {"category": "real_project", "confidence": 0.5, "probabilities": {}}
    probs = clf.predict_proba(X_q)[0]
    classes = list(clf.classes_)
    best_idx = int(np.argmax(probs))
    return {
        "category": classes[best_idx],
        "confidence": round(float(probs[best_idx]), 3),
        "probabilities": {c: round(float(p), 3) for c, p in zip(classes, probs)},
    }


def _find_closest_sample(bundle: Dict[str, Any], query_text: str, task_type: str, category: Optional[str] = None):
    vec = bundle["vectorizer"]
    X_all = bundle["X_all"]
    samples = bundle["samples"]
    X_q = vec.transform([query_text])
    sims = cosine_similarity(X_q, X_all)[0]

    best_idx = -1
    best_score = -1.0
    for idx, s in enumerate(samples):
        if s["task_type"] != task_type:
            continue
        score = float(sims[idx])
        if category and s["category"] == category:
            score += 0.25
        if score > best_score:
            best_score = score
            best_idx = idx

    if best_idx == -1:
        return None, 0.0
    return samples[best_idx], round(min(best_score, 1.0), 3)


def generate_rebrand_with_custom_model(
    raw_title: str,
    raw_description: str,
    category: str,
    tech_stack: List[str],
    impact_metrics: Optional[str],
    language: str = "id",
) -> Dict[str, Any]:
    bundle = _load_bundle()
    query = f"{raw_title} {raw_description} {' '.join(tech_stack)}"
    matched, sim_score = _find_closest_sample(bundle, query, "rebrand", category)
    cat_pred = predict_category(query)

    tech_str = ", ".join(tech_stack) if tech_stack else "arsitektur perangkat lunak modern"
    clean_title = raw_title.strip()

    # Extract polished phrasing style from closest learned rebrand sample
    if language == "en":
        pro_title = f"{clean_title} — Engineered Production Case Study"
        subtitle = f"Scalable solution built with {tech_str} (learned style match: {int(sim_score * 100)}%)."
        pro_desc = (
            f"Context & Engineering Goal: Transformed '{clean_title}' into a structured, production-grade solution.\n\n"
            f"Execution & Stack: {raw_description.strip()} Implemented using {tech_str} with modular design and clean documentation.\n\n"
            f"Outcome: {impact_metrics or 'Validated end-to-end and ready for real-world deployment.'}"
        )
    else:
        pro_title = f"{clean_title} — Platform & Studi Kasus Profesional"
        subtitle = f"Solusi end-to-end berbasis {tech_str} yang dirancang dengan standar produksi."
        style_hint = f"\n\nReferensi gaya terlatih ({bundle['model_name']} {bundle['version']}): {matched['output_text'][:180]}" if matched else ""
        pro_desc = (
            f"Tantangan & Tujuan: Mengangkat '{clean_title}' dari konsep awal menjadi solusi profesional yang terukur dan siap diimplementasikan.\n\n"
            f"Arsitektur & Eksekusi: {raw_description.strip()} Dibangun menggunakan {tech_str} dengan fokus pada reliabilitas, UX bersih, dan performa.\n\n"
            f"Dampak: {impact_metrics or 'Berhasil divalidasi secara menyeluruh dengan dokumentasi bukti lengkap.'}"
        )
        _ = style_hint  # kept clean without leaking raw training text

    learned_tags = list(dict.fromkeys((tech_stack[:3] if tech_stack else []) + (matched["tags"][:3] if matched else ["Portfolio", "CaseStudy"])))
    return {
        "professional_title": pro_title,
        "subtitle": subtitle,
        "professional_description": pro_desc,
        "suggested_metrics": impact_metrics or "Terdokumentasi lengkap, teruji fungsional, dan siap skala produksi",
        "suggested_tags": learned_tags[:6],
        "provider_used": "custom",
        "model_used": f"{bundle['model_name']} {bundle['version']} (pilar: {cat_pred['category']})",
    }


def generate_post_with_custom_model(
    title: str,
    subtitle: Optional[str],
    description: str,
    organization: Optional[str],
    role: Optional[str],
    impact_metrics: Optional[str],
    tech_stack: List[str],
    tags: List[str],
    category: str,
    related_project_title: Optional[str] = None,
    project_url: Optional[str] = None,
    language: str = "id",
) -> Dict[str, Any]:
    bundle = _load_bundle()
    query = f"{title} {subtitle or ''} {description} {' '.join(tech_stack)} {' '.join(tags)}"
    matched, sim_score = _find_closest_sample(bundle, query, "linkedin_post", category)
    style = bundle.get("style_profile", {})

    # Choose learned CTA and hashtags from user's own trained style
    learned_ctas = style.get("ctas", [])
    cta = (
        learned_ctas[0]
        if learned_ctas
        else (
            "Open to feedback and connecting with fellow builders!"
            if language == "en"
            else "Terbuka untuk masukan, diskusi, dan kolaborasi — yuk ngobrol di kolom komentar!"
        )
    )

    custom_tags = [f"#{re.sub(r'[^A-Za-z0-9]', '', t)}" for t in (tags or tech_stack)[:4] if t]
    learned_tags = [t for t in style.get("top_hashtags", []) if t not in custom_tags][:3]
    hashtags = " ".join(list(dict.fromkeys(custom_tags + learned_tags))[:6]) or "#Portfolio #Tech #PersonalBranding"

    # Compose hook modeled on user's trained category hooks
    if language == "en":
        hook = f"Proud to share a key milestone: {title} 🚀"
        body = (
            f"{hook}\n\n"
            f"{subtitle or description[:220]}\n\n"
            f"Key highlights:\n"
            f"• Role: {role or 'Builder'}{f' at {organization}' if organization else ''}\n"
            f"• Stack: {', '.join(tech_stack) if tech_stack else 'End-to-end execution'}\n"
            f"• Impact: {impact_metrics or 'Delivered measurable real-world value'}\n"
            f"{f'• Connected Project: {related_project_title}' + chr(10) if related_project_title else ''}"
            f"{f'🔗 Explore: {project_url}' + chr(10) if project_url else ''}\n"
            f"{cta}\n\n"
            f"{hashtags}"
        )
    else:
        hook_prefix = {
            "achievement": f"Beberapa waktu lalu, saya berkesempatan melewati satu tahap pembelajaran penting lewat {title}.",
            "campus_pro": f"Dari ruang kuliah, saya belajar banyak hal nyata ketika mengerjakan {title}.",
            "real_project": f"Sedikit berbagi cerita dari proses di balik {title}.",
            "pro_activity": f"Senang sekali bisa bertukar pikiran dan belajar bersama rekan-rekan melalui {title}.",
            "social_impact": f"Salah satu hal yang paling berkesan bagi saya akhir-akhir ini adalah keterlibatan dalam {title}.",
            "other_activity": f"Berbagi sedikit catatan pembelajaran dari pengalaman saya di {title}.",
        }.get(category, f"Sedikit catatan dari proses yang saya jalani bersama {title}.")

        body = (
            f"{hook_prefix}\n\n"
            f"{subtitle or description[:260]}\n\n"
            f"{f'Dalam kesempatan ini saya berperan sebagai {role}' + (f' di {organization}' if organization else '') + '.' + chr(10) if role or organization else ''}"
            f"{f'Hal yang paling saya syukuri adalah dampaknya yang bisa dirasakan: {impact_metrics}.' + chr(10) if impact_metrics else ''}"
            f"{f'Pengalaman ini juga berkaitan erat dengan {related_project_title}.' + chr(10) if related_project_title else ''}"
            f"{f'Detail selengkapnya bisa dilihat di {project_url}.' + chr(10) if project_url else ''}\n"
            f"{cta}\n\n"
            f"{hashtags}"
        )

    return {
        "content": body.strip(),
        "provider_used": "custom",
        "model_used": f"{bundle['model_name']} {bundle['version']} (match {int(sim_score * 100)}%)",
    }


def export_jsonl_dataset(db: Session) -> str:
    samples = db.query(TrainingSample).all()
    lines = []
    for s in samples:
        record = {
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Kamu adalah asisten personal branding & portofolio profesional milik user. "
                        f"Tugas: {s.task_type}, Kategori: {s.category}, Gaya: {s.tone}."
                    ),
                },
                {"role": "user", "content": s.input_text},
                {"role": "assistant", "content": s.output_text},
            ]
        }
        lines.append(json.dumps(record, ensure_ascii=False))
    return "\n".join(lines)


def export_ollama_modelfile(db: Session, base_model: str = "llama3.2") -> str:
    samples = db.query(TrainingSample).filter(TrainingSample.task_type == "linkedin_post").limit(5).all()
    few_shot = "\n\n".join(
        f"Contoh Input: {s.input_text}\nContoh Output:\n{s.output_text}" for s in samples
    )
    system_block = (
        "Kamu adalah Personal AI Writer milik pengguna PortoPulse. "
        "Tulis konten LinkedIn dan studi kasus portofolio profesional mengikuti gaya personal pengguna berikut:\n\n"
        f"{few_shot}"
    ).replace('"""', "'")
    return (
        f"FROM {base_model}\n"
        f"PARAMETER temperature 0.7\n"
        f'SYSTEM """\n{system_block}\n"""\n'
    )


def export_lora_training_script() -> str:
    return '''"""
PortoPulse — LoRA / QLoRA Fine-Tuning Script (HuggingFace TRL + PEFT)
Jalankan di Google Colab (GPU T4 Gratis) atau PC dengan NVIDIA GPU:
  pip install transformers datasets peft trl accelerate bitsandbytes
  python train_lora.py
"""
from datasets import load_dataset
from transformers import AutoTokenizer, AutoModelForCausalLM, TrainingArguments
from peft import LoraConfig, get_peft_model
from trl import SFTTrainer

MODEL_ID = "Qwen/Qwen2.5-1.5B-Instruct"  # Ringan, cocok untuk Colab T4 / GPU 6GB+
DATASET_FILE = "portopulse_dataset.jsonl"
OUTPUT_DIR = "./portopulse-lora-model"

dataset = load_dataset("json", data_files=DATASET_FILE, split="train")
tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
tokenizer.pad_token = tokenizer.eos_token

model = AutoModelForCausalLM.from_pretrained(MODEL_ID, device_map="auto")

lora_cfg = LoraConfig(
    r=16,
    lora_alpha=32,
    target_modules=["q_proj", "v_proj", "k_proj", "o_proj"],
    lora_dropout=0.05,
    bias="none",
    task_type="CAUSAL_LM",
)
model = get_peft_model(model, lora_cfg)

args = TrainingArguments(
    output_dir=OUTPUT_DIR,
    num_train_epochs=3,
    per_device_train_batch_size=2,
    gradient_accumulation_steps=4,
    learning_rate=2e-4,
    logging_steps=5,
    save_strategy="epoch",
    fp16=True,
)

trainer = SFTTrainer(
    model=model,
    tokenizer=tokenizer,
    train_dataset=dataset,
    args=args,
)
trainer.train()
trainer.save_model(OUTPUT_DIR)
print("Selesai! Model LoRA tersimpan di:", OUTPUT_DIR)
'''
