from sqlalchemy.orm import Session
from models import PortfolioItem


def seed_initial_data(db: Session):
    if db.query(PortfolioItem).count() > 0:
        return

    # 1. Pencapaian
    item1 = PortfolioItem(
        category="achievement",
        title="Juara 1 National AI & FinTech Hackathon 2026",
        subtitle="Membangun prototipe deteksi fraud real-time dalam 36 jam bersama tim lintas disiplin",
        organization="Kementerian Kominfo & Tech Innovation Hub",
        role="Lead AI & Full-Stack Engineer",
        date_start="2026-03",
        date_end="2026-03",
        status="featured",
        raw_description="Menang juara 1 hackathon nasional dengan sistem deteksi transaksi mencurigakan.",
        professional_description=(
            "Memimpin pengembangan end-to-end arsitektur fraud detection berbasis machine learning dan streaming API "
            "yang mampu menilai risiko transaksi di bawah 120ms. Berhasil mengungguli 180+ tim dari seluruh Indonesia."
        ),
        impact_metrics="Top 1 dari 180+ tim | Latensi inferensi < 120ms | Akurasi F1-Score 94.2%",
        tech_stack=["Python", "FastAPI", "React", "Scikit-Learn"],
        tags=["Hackathon", "AI", "FinTech", "Award"],
        pos_x=60,
        pos_y=60,
        is_featured=True,
        linkedin_status="not_posted",
    )

    # 2. Project Kampus (Pro-Branded)
    item2 = PortfolioItem(
        category="campus_pro",
        raw_title="Tugas Akhir Aplikasi Absensi Wajah Mahasiswa",
        title="SmartAttend AI — Real-Time Computer Vision Attendance Platform",
        subtitle="Transformasi sistem presensi kampus menjadi platform computer vision anti-spoofing berstandar produksi",
        organization="Capstone Engineering Project (Universitas)",
        role="System Architect & Backend Developer",
        date_start="2025-09",
        date_end="2026-01",
        status="completed",
        raw_description="Membuat aplikasi absensi wajah untuk mata kuliah tugas akhir menggunakan Python dan React.",
        professional_description=(
            "Merancang ulang konsep presensi akademik menjadi platform biometrik terukur dengan liveness detection "
            "untuk mencegah kecurangan foto/video. Dilengkapi dashboard analitik kehadiran real-time dan REST API modular."
        ),
        impact_metrics="Diujicoba pada 350+ mahasiswa | Waktu verifikasi 0.8 detik | Mengurangi rekap manual 85%",
        tech_stack=["Python", "OpenCV", "FastAPI", "React", "SQLite"],
        tags=["ComputerVision", "CampusToPro", "CaseStudy"],
        pos_x=420,
        pos_y=60,
        is_featured=True,
        linkedin_status="not_posted",
    )

    # 3. Real Project Profesional / Startup
    item3 = PortfolioItem(
        category="real_project",
        title="KasirFlow SaaS — Multi-Outlet POS & Inventory Analytics",
        subtitle="Platform operasional UMKM & F&B berbasis cloud dengan sinkronisasi offline-first PWA",
        organization="KasirFlow Startup (Co-Founder & Tech Lead)",
        role="Co-Founder & Lead Engineer",
        date_start="2026-01",
        date_end="Sekarang",
        status="featured",
        raw_description="Membangun startup SaaS kasir dan manajemen stok untuk kedai kopi dan ritel.",
        professional_description=(
            "Mengarsiteki dan meluncurkan produk SaaS PWA yang melayani transaksi kasir harian, prediksi restok otomatis, "
            "dan laporan laba-rugi real-time bagi pemilik usaha multi-cabang."
        ),
        impact_metrics="18 outlet aktif | 12.000+ transaksi/bulan | Uptime 99.8%",
        tech_stack=["React", "TypeScript", "Python", "FastAPI", "PostgreSQL", "PWA"],
        tags=["Startup", "SaaS", "PWA", "ProductEngineering"],
        pos_x=60,
        pos_y=360,
        is_featured=True,
        linkedin_status="not_posted",
    )

    db.add_all([item1, item2, item3])
    db.flush()

    # 4. Aktivitas Profesional terkait Real Project (#3)
    item4 = PortfolioItem(
        category="pro_activity",
        title="Guest Speaker: Membangun PWA Offline-First untuk UMKM di Startup Dev Meetup",
        subtitle="Berbagi studi kasus arsitektur nyata dari pengembangan KasirFlow SaaS di hadapan 120+ developer",
        organization="Indonesia Web & Startup Builders Community",
        role="Speaker & Panelist",
        date_start="2026-05",
        date_end="2026-05",
        status="completed",
        raw_description="Menjadi pembicara sharing pengalaman membangun fitur offline-first di KasirFlow.",
        professional_description=(
            "Membawakan sesi live-architecture mengenai strategi caching PWA, sinkronisasi data transaksi saat koneksi tidak stabil, "
            "dan pelajaran validasi produk langsung ke pelaku UMKM bersama komunitas developer lokal."
        ),
        impact_metrics="120+ peserta hadir | Rating sesi 4.9/5 | 3 kolaborasi pilot outlet baru",
        tech_stack=["PWA", "SystemDesign", "PublicSpeaking"],
        tags=["TechSpeaker", "Community", "StartupJourney"],
        related_project_id=item3.id,
        pos_x=420,
        pos_y=360,
        is_featured=False,
        linkedin_status="not_posted",
    )

    db.add(item4)
    db.commit()
