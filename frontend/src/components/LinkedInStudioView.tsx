import React, { useState, useEffect } from 'react';
import {
  Sparkles,
  Send,
  CalendarClock,
  Copy,
  ExternalLink,
  Trash2,
  Loader2,
  CheckCircle2,
  AlertTriangle,
  SlidersHorizontal,
  Image as ImageIcon,
} from 'lucide-react';
import type { HealthStatus, LinkedInPost, PortfolioItem } from '../types';
import { CATEGORY_META } from '../types';
import { api } from '../api';

interface Props {
  items: PortfolioItem[];
  posts: LinkedInPost[];
  selectedItem: PortfolioItem | null;
  health: HealthStatus | null;
  onRefresh: () => Promise<void>;
  onNotify: (msg: string, type?: 'success' | 'error') => void;
}

export const LinkedInStudioView: React.FC<Props> = ({
  items,
  posts,
  selectedItem,
  health,
  onRefresh,
  onNotify,
}) => {
  const [itemId, setItemId] = useState<number>(selectedItem?.id || items[0]?.id || 0);
  const [provider, setProvider] = useState<'auto' | 'custom' | 'ollama' | 'gemini' | 'template'>('auto');
  const [tone, setTone] = useState<'professional' | 'storytelling' | 'technical' | 'founder'>('storytelling');
  const [language, setLanguage] = useState<'id' | 'en'>('id');
  const [showAdvanced, setShowAdvanced] = useState(false);

  const [content, setContent] = useState('');
  const [imageEvidenceId, setImageEvidenceId] = useState<number | ''>('');
  const [scheduledAt, setScheduledAt] = useState('');
  const [generating, setGenerating] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (selectedItem) {
      setItemId(selectedItem.id);
      const firstImg = selectedItem.evidences.find((e) => e.file_type === 'image');
      setImageEvidenceId(firstImg ? firstImg.id : '');
    } else if (!itemId && items.length > 0) {
      setItemId(items[0].id);
    }
  }, [selectedItem, items]);

  const activeItem = items.find((i) => i.id === itemId) || null;
  const imageEvidences = activeItem?.evidences.filter((e) => e.file_type === 'image') || [];

  const handleGenerate = async () => {
    if (!itemId) return;
    setGenerating(true);
    try {
      const res = await api.generateLinkedInPost({
        item_id: itemId,
        provider,
        tone,
        language,
      });
      setContent(res.content);
      onNotify('Draf postingan siap! Silakan cek atau langsung bagikan.');
    } catch (err: any) {
      onNotify(err.message || 'Gagal membuat draf', 'error');
    } finally {
      setGenerating(false);
    }
  };

  const handleSaveOrPublish = async (mode: 'now' | 'schedule') => {
    if (!content.trim()) {
      onNotify('Buat atau tulis isi postingan dulu.', 'error');
      return;
    }
    if (mode === 'schedule' && !scheduledAt) {
      onNotify('Pilih tanggal & jam jadwal dulu.', 'error');
      return;
    }
    setSubmitting(true);
    try {
      const created = await api.createLinkedInPost({
        item_id: itemId || undefined,
        content: content.trim(),
        ai_provider: provider,
        tone,
        language,
        visibility: 'PUBLIC',
        image_evidence_id: imageEvidenceId ? Number(imageEvidenceId) : null,
        scheduled_at: mode === 'schedule' ? new Date(scheduledAt).toISOString() : null,
        publish_now: mode === 'now',
      });
      await onRefresh();
      if (mode === 'now') {
        if (created.status === 'posted') {
          onNotify('Berhasil diposting ke LinkedIn!');
        } else {
          onNotify('LinkedIn API belum terhubung. Gunakan "Salin & Buka LinkedIn" atau atur di Pengaturan.', 'error');
        }
      } else {
        onNotify('Postingan berhasil dijadwalkan!');
      }
    } catch (err: any) {
      onNotify(err.message || 'Gagal memproses', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  const handleCopyAndOpenLinkedIn = async () => {
    if (!content.trim()) return;
    await navigator.clipboard.writeText(content);
    onNotify('Teks disalin! Membuka LinkedIn...');
    window.open('https://www.linkedin.com/feed/?shareActive=true', '_blank');
  };

  const handleDeletePost = async (postId: number) => {
    await api.deleteLinkedInPost(postId);
    await onRefresh();
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
      {/* Left: Simple 3-Step Post Composer */}
      <div className="lg:col-span-7 bg-white rounded-2xl border border-slate-200/80 shadow-sm p-5 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-base font-bold text-slate-900">Bagikan ke LinkedIn</h1>
            <p className="text-xs text-slate-500">Pilih karya, buat tulisan otomatis, lalu posting atau jadwalkan.</p>
          </div>
          <button
            type="button"
            onClick={() => setShowAdvanced((v) => !v)}
            className={`inline-flex items-center gap-1 rounded-xl border px-2.5 py-1.5 text-[11px] font-medium transition ${
              showAdvanced
                ? 'border-indigo-200 bg-indigo-50 text-indigo-700'
                : 'border-slate-200 text-slate-500 hover:bg-slate-50'
            }`}
          >
            <SlidersHorizontal className="w-3.5 h-3.5" />
            Opsi
          </button>
        </div>

        {/* Step 1: Pick Portfolio Item */}
        <div className="flex flex-col sm:flex-row gap-2">
          <select
            value={itemId}
            onChange={(e) => {
              const id = Number(e.target.value);
              setItemId(id);
              const found = items.find((i) => i.id === id);
              const img = found?.evidences.find((ev) => ev.file_type === 'image');
              setImageEvidenceId(img ? img.id : '');
            }}
            className="flex-1 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-xs font-medium text-slate-800 focus:bg-white focus:border-indigo-500 focus:outline-none"
          >
            {items.map((item) => (
              <option key={item.id} value={item.id}>
                [{CATEGORY_META[item.category].shortLabel}] {item.title}
              </option>
            ))}
          </select>

          <button
            onClick={handleGenerate}
            disabled={generating || !itemId}
            className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 px-4 py-2.5 text-xs font-semibold text-white shrink-0 shadow-sm transition"
          >
            {generating ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
            Buat Teks Otomatis
          </button>
        </div>

        {/* Optional Hidden Controls */}
        {showAdvanced && (
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5 rounded-2xl bg-slate-50 border border-slate-200/80 p-3">
            <div>
              <label className="block text-[11px] text-slate-500 mb-1">Gaya Bahasa</label>
              <select
                value={tone}
                onChange={(e) => setTone(e.target.value as any)}
                className="w-full rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-800"
              >
                <option value="storytelling">Cerita Personal</option>
                <option value="professional">Profesional</option>
                <option value="technical">Teknis</option>
                <option value="founder">Startup / Bisnis</option>
              </select>
            </div>
            <div>
              <label className="block text-[11px] text-slate-500 mb-1">Bahasa</label>
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value as any)}
                className="w-full rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-800"
              >
                <option value="id">Indonesia</option>
                <option value="en">English</option>
              </select>
            </div>
            <div>
              <label className="block text-[11px] text-slate-500 mb-1">Model AI</label>
              <select
                value={provider}
                onChange={(e) => setProvider(e.target.value as any)}
                className="w-full rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-800"
              >
                <option value="auto">Otomatis</option>
                <option value="custom">AI Sendiri {health?.custom_model?.available ? '✓' : ''}</option>
                <option value="gemini">Gemini</option>
                <option value="ollama">Ollama Lokal</option>
              </select>
            </div>
          </div>
        )}

        {/* Step 2: Edit Post */}
        <textarea
          rows={10}
          value={content}
          onChange={(e) => setContent(e.target.value)}
          placeholder="Tekan 'Buat Teks Otomatis' atau ketik postingan LinkedIn Anda di sini..."
          className="w-full rounded-2xl border border-slate-200 bg-slate-50/50 focus:bg-white p-3.5 text-sm text-slate-800 leading-relaxed focus:border-indigo-500 focus:outline-none"
        />

        {/* Optional Image Attachment */}
        {imageEvidences.length > 0 && (
          <div className="space-y-1.5">
            <span className="text-[11px] font-medium text-slate-500 inline-flex items-center gap-1">
              <ImageIcon className="w-3.5 h-3.5" /> Lampirkan Foto Bukti:
            </span>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => setImageEvidenceId('')}
                className={`rounded-xl border px-3 py-1.5 text-xs ${
                  imageEvidenceId === '' ? 'border-indigo-600 bg-indigo-50 text-indigo-700 font-semibold' : 'border-slate-200 text-slate-500'
                }`}
              >
                Tanpa Foto
              </button>
              {imageEvidences.map((ev) => (
                <button
                  type="button"
                  key={ev.id}
                  onClick={() => setImageEvidenceId(ev.id)}
                  className={`rounded-xl border p-1 flex items-center gap-2 ${
                    imageEvidenceId === ev.id ? 'border-indigo-600 bg-indigo-50' : 'border-slate-200'
                  }`}
                >
                  <img src={ev.file_url} alt={ev.original_name} className="w-8 h-8 rounded-lg object-cover" />
                  <span className="text-[11px] text-slate-700 max-w-[100px] truncate pr-1">{ev.caption || ev.original_name}</span>
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Step 3: Schedule or Publish */}
        <div className="pt-3 border-t border-slate-100 space-y-3">
          <div className="flex flex-col sm:flex-row gap-2">
            <input
              type="datetime-local"
              value={scheduledAt}
              onChange={(e) => setScheduledAt(e.target.value)}
              className="flex-1 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-700"
            />
            <button
              onClick={() => handleSaveOrPublish('schedule')}
              disabled={submitting || !content.trim()}
              className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-indigo-200 bg-indigo-50 hover:bg-indigo-100 disabled:opacity-40 px-4 py-2 text-xs font-semibold text-indigo-700 transition"
            >
              <CalendarClock className="w-4 h-4" />
              Jadwalkan
            </button>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2">
            <button
              onClick={handleCopyAndOpenLinkedIn}
              disabled={!content.trim()}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 disabled:opacity-40 px-3.5 py-2.5 text-xs font-semibold text-slate-700 transition"
            >
              <Copy className="w-3.5 h-3.5" />
              Salin & Buka LinkedIn
              <ExternalLink className="w-3 h-3" />
            </button>

            <button
              onClick={() => handleSaveOrPublish('now')}
              disabled={submitting || !content.trim()}
              className="inline-flex items-center gap-2 rounded-xl bg-sky-600 hover:bg-sky-700 disabled:opacity-40 px-5 py-2.5 text-xs font-semibold text-white shadow-sm transition"
            >
              {submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
              Auto-Post Sekarang
            </button>
          </div>
        </div>
      </div>

      {/* Right: Simple Queue & History */}
      <div className="lg:col-span-5 bg-white rounded-2xl border border-slate-200/80 shadow-sm p-5 space-y-3">
        <h2 className="text-sm font-bold text-slate-900">Riwayat & Jadwal ({posts.length})</h2>
        <div className="space-y-2.5 max-h-[65vh] overflow-y-auto pr-1">
          {posts.map((p) => (
            <div key={p.id} className="rounded-2xl border border-slate-200/80 bg-slate-50/70 p-3.5 space-y-2">
              <div className="flex items-center justify-between">
                <span
                  className={`inline-flex items-center gap-1 text-[10px] font-semibold px-2 py-0.5 rounded-full ${
                    p.status === 'posted'
                      ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                      : p.status === 'scheduled'
                      ? 'bg-sky-50 text-sky-700 border border-sky-200'
                      : p.status === 'failed'
                      ? 'bg-rose-50 text-rose-700 border border-rose-200'
                      : 'bg-slate-200 text-slate-600'
                  }`}
                >
                  {p.status === 'posted' && <CheckCircle2 className="w-3 h-3" />}
                  {p.status === 'failed' && <AlertTriangle className="w-3 h-3" />}
                  {p.status === 'posted'
                    ? 'Terbit'
                    : p.status === 'scheduled'
                    ? 'Terjadwal'
                    : p.status === 'failed'
                    ? 'Perlu Koneksi'
                    : 'Draf'}
                </span>
                <button onClick={() => handleDeletePost(p.id)} className="text-slate-400 hover:text-rose-600">
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
              {p.scheduled_at && p.status === 'scheduled' && (
                <p className="text-[11px] font-medium text-indigo-600">
                  {new Date(p.scheduled_at).toLocaleString('id-ID')}
                </p>
              )}
              <p className="text-xs text-slate-700 whitespace-pre-line line-clamp-3">{p.content}</p>
            </div>
          ))}
          {posts.length === 0 && (
            <div className="rounded-2xl border border-dashed border-slate-200 py-10 text-center text-xs text-slate-400">
              Belum ada postingan.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
