# PortoPulse — 4-Pillar Portfolio Spreadsheet-Canvas, Dual AI & LinkedIn Auto-Post PWA

Aplikasi **Progressive Web App (PWA)** full-stack menggunakan **Python (FastAPI + SQLite + APScheduler)** dan **React (TypeScript + Tailwind CSS + Vite PWA)** untuk mengelola portofolio profesional dan auto-post ke LinkedIn.

## Fitur Utama
1. **4 Pilar Portofolio**:
   - **Pilar 1 — Pencapaian**: Penghargaan, sertifikasi, lomba, beasiswa, dan milestone.
   - **Pilar 2 — Project Kampus (Pro-Branded)**: Dilengkapi **AI Professional Rebrander** untuk mengubah tugas kuliah/capstone menjadi studi kasus berstandar industri.
   - **Pilar 3 — Real Project & Startup**: Produk nyata, klien, freelance, startup, dan SaaS.
   - **Pilar 4 — Aktivitas Profesional**: Speaker, mentoring, meetup, devlog — dapat dihubungkan langsung ke **Pilar 3** dan divisualisasikan garis relasinya di Kanvas Interaktif.
2. **Custom Spreadsheet + Kanvas Interaktif + Mode Portofolio**:
   - **Spreadsheet**: Input cepat inline, klik sel untuk edit langsung, filter per pilar, pencarian, dan Export CSV.
   - **Kanvas Interaktif**: Drag-and-drop kartu portofolio, auto-arrange 4 pilar, zoom, dan garis penghubung relasi Pilar 4 → Pilar 3.
   - **Mode Portofolio**: Tampilan siap presentasi/recruiter + galeri bukti dokumentasi + tombol Cetak / Save PDF.
3. **Dokumentasi Bukti**: Upload gambar screenshot, sertifikat, atau PDF langsung per item.
4. **Dual AI Engine**:
   - **Model Lokal AI (Ollama)**: Deteksi otomatis model di `http://localhost:11434` (gratis & privat).
   - **Google Gemini API**: Mendukung `gemini-2.5-flash`, `gemini-2.5-pro`, `gemini-2.0-flash`.
   - **Smart Template Fallback**: Tetap bekerja offline meski Ollama/Gemini belum dikonfigurasi.
5. **LinkedIn Auto-Post & Scheduler**:
   - OAuth 2.0 & Direct Publish (teks + gambar bukti) via LinkedIn API.
   - Background Scheduler (`APScheduler`) otomatis mem-publish postingan terjadwal.
   - 1-Klik Copy & Buka LinkedIn Composer sebagai fallback instan.

## Cara Menjalankan
Cukup jalankan:
```powershell
.\start-dev.ps1
```
Atau jalankan manual di 2 terminal:
- **Backend**: `cd backend; .\.venv\Scripts\uvicorn main:app --reload --port 8000`
- **Frontend**: `cd frontend; npm run dev`
