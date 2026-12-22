import React, { useState, useEffect, useRef } from 'react';
import {
  X,
  Sparkles,
  Upload,
  Trash2,
  FileText,
  Loader2,
  Save,
  Link2,
  Mic,
  MicOff,
  CheckCircle2,
  Wand2,
} from 'lucide-react';
import type { CategoryKey, HealthStatus, PortfolioItem } from '../types';
import { CATEGORY_META } from '../types';
import { api } from '../api';
import { compressImageIfNeeded, formatBytes, type CompressedFileResult } from '../utils/imageCompress';

interface Props {
  isOpen: boolean;
  initialItem: PortfolioItem | null;
  defaultCategory: CategoryKey;
  realProjects: PortfolioItem[];
  health: HealthStatus | null;
  onClose: () => void;
  onSaved: (saved: PortfolioItem) => void;
  onNotify: (msg: string, type?: 'success' | 'error') => void;
}

export const ItemModal: React.FC<Props> = ({
  isOpen,
  initialItem,
  defaultCategory,
  realProjects,
  health,
  onClose,
  onSaved,
  onNotify,
}) => {
  // 'ai_quick' = 1-form + Voice AI mode (default for new items); 'manual' = full form
  const [inputMode, setInputMode] = useState<'ai_quick' | 'manual'>('ai_quick');

  // 1-Form AI + Voice state
  const [quickStory, setQuickStory] = useState('');
  const [isListening, setIsListening] = useState(false);
  const [aiMapping, setAiMapping] = useState(false);
  const [aiMappedReady, setAiMappedReady] = useState(false);
  const recognitionRef = useRef<any>(null);

  // Portfolio item fields
  const [category, setCategory] = useState<CategoryKey>(defaultCategory);
  const [rawTitle, setRawTitle] = useState('');
  const [title, setTitle] = useState('');
  const [subtitle, setSubtitle] = useState('');
  const [organization, setOrganization] = useState('');
  const [role, setRole] = useState('');
  const [dateStart, setDateStart] = useState('');
  const [dateEnd, setDateEnd] = useState('');
  const [rawDescription, setRawDescription] = useState('');
  const [proDescription, setProDescription] = useState('');
  const [impactMetrics, setImpactMetrics] = useState('');
  const [techStackText, setTechStackText] = useState('');
  const [tagsText, setTagsText] = useState('');
  const [projectUrl, setProjectUrl] = useState('');
  const [repoUrl, setRepoUrl] = useState('');
  const [relatedProjectId, setRelatedProjectId] = useState<number | ''>('');

  const [evidences, setEvidences] = useState(initialItem?.evidences || []);
  const [pendingFiles, setPendingFiles] = useState<CompressedFileResult[]>([]);
  const [uploading, setUploading] = useState(false);
  const [evidenceCaption, setEvidenceCaption] = useState('');
  const [saving, setSaving] = useState(false);
  const [rebranding, setRebranding] = useState(false);

  const stopVoice = () => {
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch {
        // ignore
      }
      recognitionRef.current = null;
    }
    setIsListening(false);
  };

  useEffect(() => {
    if (!isOpen) {
      stopVoice();
      return;
    }
    if (initialItem) {
      setInputMode('manual');
      setAiMappedReady(false);
      setQuickStory('');
      setCategory(initialItem.category);
      setRawTitle(initialItem.raw_title || '');
      setTitle(initialItem.title || '');
      setSubtitle(initialItem.subtitle || '');
      setOrganization(initialItem.organization || '');
      setRole(initialItem.role || '');
      setDateStart(initialItem.date_start || '');
      setDateEnd(initialItem.date_end || '');
      setRawDescription(initialItem.raw_description || '');
      setProDescription(initialItem.professional_description || '');
      setImpactMetrics(initialItem.impact_metrics || '');
      setTechStackText((initialItem.tech_stack || []).join(', '));
      setTagsText((initialItem.tags || []).join(', '));
      setProjectUrl(initialItem.project_url || '');
      setRepoUrl(initialItem.repo_url || '');
      setRelatedProjectId(initialItem.related_project_id || '');
      setEvidences(initialItem.evidences || []);
      setPendingFiles([]);
    } else {
      setInputMode('ai_quick');
      setAiMappedReady(false);
      setQuickStory('');
      setCategory(defaultCategory);
      setRawTitle('');
      setTitle('');
      setSubtitle('');
      setOrganization('');
      setRole('');
      setDateStart('');
      setDateEnd('');
      setRawDescription('');
      setProDescription('');
      setImpactMetrics('');
      setTechStackText('');
      setTagsText('');
      setProjectUrl('');
      setRepoUrl('');
      setRelatedProjectId('');
      setEvidences([]);
      setPendingFiles([]);
    }
  }, [isOpen, initialItem, defaultCategory]);

  if (!isOpen) return null;

  const parseList = (text: string) =>
    text
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);

  // Native Web Speech API (Voice-to-Text in Bahasa Indonesia)
  const toggleVoiceInput = () => {
    if (isListening) {
      stopVoice();
      return;
    }
    const SpeechRec = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRec) {
      onNotify('Browser Anda belum mendukung input suara. Gunakan Chrome / Edge.', 'error');
      return;
    }
    const recognition = new SpeechRec();
    recognition.lang = 'id-ID';
    recognition.continuous = true;
    recognition.interimResults = true;

    let finalTranscript = quickStory ? `${quickStory.trim()} ` : '';
    recognition.onresult = (event: any) => {
      let interim = '';
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const transcript = event.results[i][0].transcript;
        if (event.results[i].isFinal) {
          finalTranscript += `${transcript} `;
        } else {
          interim += transcript;
        }
      }
      setQuickStory((finalTranscript + interim).trimStart());
    };

    recognition.onerror = (e: any) => {
      if (e.error !== 'no-speech') {
        onNotify(`Gagal merekam suara (${e.error}). Pastikan izin mikrofon aktif.`, 'error');
      }
      setIsListening(false);
    };

    recognition.onend = () => {
      setIsListening(false);
    };

    recognitionRef.current = recognition;
    recognition.start();
    setIsListening(true);
    onNotify('Mendengarkan suara Anda... silakan bercerita!');
  };

  // 1-Click AI Smart Intake: Auto-Map Category + Expand All Fields
  const handleSmartIntake = async () => {
    stopVoice();
    if (quickStory.trim().length < 5) {
      onNotify('Ceritakan dulu karya/aktivitas Anda (ketik atau pakai suara).', 'error');
      return;
    }
    setAiMapping(true);
    try {
      const res = await api.smartIntakeWithAI({
        raw_input: quickStory.trim(),
        provider: 'auto',
        language: 'id',
      });
      setCategory(res.category as CategoryKey);
      setRawTitle(quickStory.trim().slice(0, 120));
      setRawDescription(quickStory.trim());
      setTitle(res.title);
      setSubtitle(res.subtitle);
      setOrganization(res.organization);
      setRole(res.role);
      setProDescription(res.professional_description);
      setImpactMetrics(res.impact_metrics);
      setTechStackText((res.tech_stack || []).join(', '));
      setTagsText((res.tags || []).join(', '));
      setAiMappedReady(true);
      onNotify(`Dipetakan ke "${CATEGORY_META[res.category as CategoryKey]?.label || res.category}" & dikembangkan otomatis!`);
    } catch (err: any) {
      onNotify(err.message || 'Gagal memetakan dengan AI', 'error');
    } finally {
      setAiMapping(false);
    }
  };

  const handleAIRebrand = async () => {
    const srcTitle = rawTitle.trim() || title.trim();
    const srcDesc = rawDescription.trim() || proDescription.trim();
    if (!srcTitle || !srcDesc) {
      onNotify('Isi judul dan cerita singkat dulu.', 'error');
      return;
    }
    setRebranding(true);
    try {
      const preferredProvider = health?.custom_model?.available ? 'custom' : 'auto';
      const res = await api.rebrandWithAI({
        item_id: initialItem?.id,
        raw_title: srcTitle,
        raw_description: srcDesc,
        category,
        tech_stack: parseList(techStackText),
        impact_metrics: impactMetrics.trim() || undefined,
        provider: preferredProvider,
        language: 'id',
      });
      if (!rawTitle && title) setRawTitle(title);
      setTitle(res.professional_title);
      setSubtitle(res.subtitle);
      setProDescription(res.professional_description);
      if (res.suggested_metrics && !impactMetrics.trim()) setImpactMetrics(res.suggested_metrics);
      if (res.suggested_tags?.length) setTagsText(res.suggested_tags.join(', '));
      onNotify('Bahasa berhasil dirapikan menjadi versi profesional!');
    } catch (err: any) {
      onNotify(err.message || 'Gagal merapikan teks', 'error');
    } finally {
      setRebranding(false);
    }
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    stopVoice();

    // If user is in AI Quick mode and pressed Simpan directly without tapping "Petakan", auto-run AI first!
    let finalPayload: Partial<PortfolioItem> | null = null;
    setSaving(true);
    try {
      if (inputMode === 'ai_quick' && !aiMappedReady) {
        if (quickStory.trim().length < 5) {
          onNotify('Ceritakan dulu karya Anda di kotak teks atau pakai suara.', 'error');
          setSaving(false);
          return;
        }
        const res = await api.smartIntakeWithAI({
          raw_input: quickStory.trim(),
          provider: 'auto',
          language: 'id',
        });
        finalPayload = {
          category: res.category as CategoryKey,
          title: res.title,
          raw_title: quickStory.trim().slice(0, 120),
          subtitle: res.subtitle || null,
          organization: res.organization || null,
          role: res.role || null,
          raw_description: quickStory.trim(),
          professional_description: res.professional_description,
          impact_metrics: res.impact_metrics || null,
          tech_stack: res.tech_stack || [],
          tags: res.tags || [],
        };
      } else {
        if (!title.trim()) {
          onNotify('Judul wajib diisi.', 'error');
          setSaving(false);
          return;
        }
        finalPayload = {
          category,
          title: title.trim(),
          raw_title: rawTitle.trim() || null,
          subtitle: subtitle.trim() || null,
          organization: organization.trim() || null,
          role: role.trim() || null,
          date_start: dateStart.trim() || null,
          date_end: dateEnd.trim() || null,
          raw_description: rawDescription.trim() || null,
          professional_description: proDescription.trim() || null,
          impact_metrics: impactMetrics.trim() || null,
          tech_stack: parseList(techStackText),
          tags: parseList(tagsText),
          project_url: projectUrl.trim() || null,
          repo_url: repoUrl.trim() || null,
          related_project_id: category === 'pro_activity' && relatedProjectId ? Number(relatedProjectId) : null,
        };
      }

      const saved = initialItem
        ? await api.updateItem(initialItem.id, finalPayload)
        : await api.createItem(finalPayload);

      if (pendingFiles.length > 0) {
        await api.uploadEvidencesBatch(
          saved.id,
          pendingFiles.map((p) => p.file),
          evidenceCaption.trim() || undefined
        );
      }

      onSaved(saved);
      onNotify(
        pendingFiles.length > 0
          ? `Karya & ${pendingFiles.length} foto terkompresi berhasil disimpan!`
          : initialItem
          ? 'Perubahan disimpan!'
          : 'Karya baru dipetakan & disimpan!'
      );
      onClose();
    } catch (err: any) {
      onNotify(err.message || 'Gagal menyimpan', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleUploadEvidence = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const fileList = Array.from(e.target.files || []);
    if (fileList.length === 0) return;
    setUploading(true);
    try {
      const compressed = await Promise.all(fileList.map((f) => compressImageIfNeeded(f)));
      const totalOrig = compressed.reduce((acc, c) => acc + c.originalSize, 0);
      const totalComp = compressed.reduce((acc, c) => acc + c.compressedSize, 0);

      if (initialItem) {
        const uploaded = await api.uploadEvidencesBatch(
          initialItem.id,
          compressed.map((c) => c.file),
          evidenceCaption.trim() || undefined
        );
        setEvidences((prev) => [...prev, ...uploaded]);
        setEvidenceCaption('');
        onNotify(`${uploaded.length} file diunggah (${formatBytes(totalOrig)} → ${formatBytes(totalComp)})!`);
      } else {
        setPendingFiles((prev) => [...prev, ...compressed]);
        onNotify(`${compressed.length} foto siap disimpan (${formatBytes(totalOrig)} → ${formatBytes(totalComp)})!`);
      }
    } catch (err: any) {
      onNotify(err.message || 'Gagal memproses file', 'error');
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  const removePendingFile = (idx: number) => {
    setPendingFiles((prev) => {
      const target = prev[idx];
      if (target?.previewUrl) URL.revokeObjectURL(target.previewUrl);
      return prev.filter((_, i) => i !== idx);
    });
  };

  const handleDeleteEvidence = async (evId: number) => {
    await api.deleteEvidence(evId);
    setEvidences((prev) => prev.filter((e) => e.id !== evId));
  };

  const renderPhotoUploadBox = () => (
    <div className="rounded-2xl border border-slate-200 bg-slate-50/70 p-3.5 space-y-2.5">
      <div className="flex items-center justify-between gap-2">
        <div>
          <span className="text-xs font-semibold text-slate-800 block">
            Foto / Sertifikat / Bukti (Bisa Banyak)
          </span>
          <span className="text-[11px] text-slate-500">
            Otomatis dikompres agar ringan & cepat.
          </span>
        </div>
        <label className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-white hover:bg-slate-100 border border-slate-300 px-3 py-2 text-xs font-semibold text-slate-700 cursor-pointer shrink-0 transition">
          {uploading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Upload className="w-3.5 h-3.5" />}
          Pilih Foto
          <input
            type="file"
            multiple
            accept="image/*,.pdf,.doc,.docx"
            className="hidden"
            onChange={handleUploadEvidence}
            disabled={uploading}
          />
        </label>
      </div>

      {pendingFiles.length > 0 && (
        <div className="grid grid-cols-3 sm:grid-cols-4 gap-2">
          {pendingFiles.map((pf, idx) => (
            <div key={idx} className="relative rounded-xl border border-indigo-200 bg-white p-1.5">
              {pf.previewUrl ? (
                <img src={pf.previewUrl} alt={pf.file.name} className="w-full h-20 object-cover rounded-lg" />
              ) : (
                <div className="h-20 flex items-center justify-center rounded-lg bg-slate-50 text-indigo-600">
                  <FileText className="w-6 h-6" />
                </div>
              )}
              <div className="text-[10px] text-emerald-700 font-medium text-center mt-1 truncate">
                {formatBytes(pf.compressedSize)}
              </div>
              <button
                type="button"
                onClick={() => removePendingFile(idx)}
                className="absolute top-2 right-2 p-1 rounded-lg bg-white/90 text-rose-600 shadow-sm hover:bg-rose-50"
              >
                <Trash2 className="w-3 h-3" />
              </button>
            </div>
          ))}
        </div>
      )}

      {evidences.length > 0 && (
        <div className="grid grid-cols-3 sm:grid-cols-4 gap-2">
          {evidences.map((ev) => (
            <div key={ev.id} className="relative rounded-xl border border-slate-200 bg-white p-1.5">
              {ev.file_type === 'image' ? (
                <img src={ev.file_url} alt={ev.original_name} className="w-full h-20 object-cover rounded-lg" />
              ) : (
                <a href={ev.file_url} target="_blank" rel="noreferrer" className="h-20 flex items-center justify-center rounded-lg bg-slate-50 text-indigo-600">
                  <FileText className="w-6 h-6" />
                </a>
              )}
              <div className="text-[10px] text-slate-400 text-center mt-1 truncate">
                {formatBytes(ev.file_size || 0)}
              </div>
              <button
                type="button"
                onClick={() => handleDeleteEvidence(ev.id)}
                className="absolute top-2 right-2 p-1 rounded-lg bg-white/90 text-rose-600 shadow-sm hover:bg-rose-50"
              >
                <Trash2 className="w-3 h-3" />
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-sm flex items-end sm:items-center justify-center sm:p-4">
      <div className="w-full max-w-2xl bg-white rounded-t-3xl sm:rounded-3xl border border-slate-200 shadow-2xl overflow-hidden max-h-[92vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-slate-100">
          <div className="flex items-center gap-3">
            <h2 className="text-base font-bold text-slate-900">
              {initialItem ? 'Edit Karya & Bukti' : 'Catat Karya Baru'}
            </h2>
            {!initialItem && (
              <div className="inline-flex rounded-xl bg-slate-100 p-0.5">
                <button
                  type="button"
                  onClick={() => setInputMode('ai_quick')}
                  className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-[11px] font-semibold transition ${
                    inputMode === 'ai_quick' ? 'bg-white text-indigo-700 shadow-sm' : 'text-slate-500'
                  }`}
                >
                  <Sparkles className="w-3 h-3" /> AI + Suara
                </button>
                <button
                  type="button"
                  onClick={() => setInputMode('manual')}
                  className={`rounded-lg px-2.5 py-1 text-[11px] font-semibold transition ${
                    inputMode === 'manual' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-500'
                  }`}
                >
                  Manual
                </button>
              </div>
            )}
          </div>
          <button onClick={onClose} className="p-1.5 rounded-xl text-slate-400 hover:bg-slate-100 hover:text-slate-700">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Body */}
        <form onSubmit={handleSave} className="p-5 space-y-4 overflow-y-auto flex-1">
          {inputMode === 'ai_quick' ? (
            /* ==================== 1-FORM AI + VOICE MODE ==================== */
            <div className="space-y-4">
              <div className="rounded-2xl border border-indigo-200/80 bg-indigo-50/40 p-4 space-y-3">
                <div className="flex items-center justify-between gap-2">
                  <div>
                    <span className="text-xs font-bold text-slate-900 block">
                      Cukup Cerita di 1 Kotak Ini (Ketik atau Rekam Suara)
                    </span>
                    <span className="text-[11px] text-slate-500">
                      AI otomatis memilih kategori, merapikan judul, menyusun deskripsi profesional & metriknya.
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={toggleVoiceInput}
                    className={`inline-flex items-center gap-1.5 rounded-2xl px-3.5 py-2.5 text-xs font-semibold shrink-0 shadow-sm transition ${
                      isListening
                        ? 'bg-rose-600 text-white animate-pulse'
                        : 'bg-white border border-indigo-200 text-indigo-700 hover:bg-indigo-50'
                    }`}
                  >
                    {isListening ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
                    {isListening ? 'Berhenti' : 'Pakai Suara'}
                  </button>
                </div>

                <textarea
                  rows={5}
                  value={quickStory}
                  onChange={(e) => {
                    setQuickStory(e.target.value);
                    if (aiMappedReady) setAiMappedReady(false);
                  }}
                  placeholder='Contoh: "Kemarin saya jadi relawan mengajar coding untuk 80 siswa SD di Bandung pakai Python dan Scratch" atau "Tugas akhir bikin aplikasi kasir UMKM dipakai 15 toko"...'
                  className="w-full rounded-2xl border border-slate-200 bg-white p-3.5 text-sm text-slate-900 placeholder-slate-400 focus:border-indigo-500 focus:outline-none leading-relaxed"
                />

                <div className="flex items-center justify-between gap-2">
                  <span className="text-[11px] text-slate-400">
                    {isListening ? '🎙️ Sedang mendengarkan (Bahasa Indonesia)...' : 'Tips: sebutkan angka hasil atau teknologi yang dipakai.'}
                  </span>
                  <button
                    type="button"
                    onClick={handleSmartIntake}
                    disabled={aiMapping || quickStory.trim().length < 5}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-40 px-4 py-2 text-xs font-semibold text-white shadow-sm transition"
                  >
                    {aiMapping ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Wand2 className="w-3.5 h-3.5" />}
                    Petakan & Kembangkan
                  </button>
                </div>
              </div>

              {/* Clean AI Preview Result */}
              {aiMappedReady && (
                <div className="rounded-2xl border border-emerald-200 bg-emerald-50/40 p-4 space-y-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                      <span className="text-xs font-bold text-slate-900">Hasil Pemetaan AI</span>
                      <span className={`text-[10px] font-semibold px-2 py-0.5 rounded-full border ${CATEGORY_META[category].badgeClass}`}>
                        {CATEGORY_META[category].label}
                      </span>
                    </div>
                    <button
                      type="button"
                      onClick={() => setInputMode('manual')}
                      className="text-[11px] font-semibold text-indigo-600 hover:underline"
                    >
                      Ubah Detail →
                    </button>
                  </div>
                  <h3 className="text-sm font-bold text-slate-900">{title}</h3>
                  {role && <p className="text-[11px] text-slate-500">{role}{organization ? ` · ${organization}` : ''}</p>}
                  <p className="text-xs text-slate-700 whitespace-pre-line leading-relaxed">{proDescription}</p>
                  {impactMetrics && (
                    <p className="text-[11px] font-medium text-emerald-800 bg-white/80 rounded-xl px-2.5 py-1.5 border border-emerald-200/70">
                      Dampak: {impactMetrics}
                    </p>
                  )}
                </div>
              )}

              {/* Multi-Photo Upload right inside 1-form mode */}
              {renderPhotoUploadBox()}
            </div>
          ) : (
            /* ==================== MANUAL / FULL EDIT MODE ==================== */
            <div className="space-y-4">
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                {(
                  ['achievement', 'campus_pro', 'real_project', 'pro_activity', 'social_impact', 'other_activity'] as CategoryKey[]
                ).map((cat) => (
                  <button
                    type="button"
                    key={cat}
                    onClick={() => setCategory(cat)}
                    className={`rounded-xl border px-2.5 py-2 text-xs font-semibold transition ${
                      category === cat
                        ? 'border-indigo-600 bg-indigo-50 text-indigo-700'
                        : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                    }`}
                  >
                    {CATEGORY_META[cat].shortLabel}
                  </button>
                ))}
              </div>

              {category === 'pro_activity' && (
                <div className="rounded-2xl bg-sky-50 border border-sky-200 p-3">
                  <label className="flex items-center gap-1.5 text-xs font-semibold text-sky-800 mb-1.5">
                    <Link2 className="w-3.5 h-3.5" />
                    Hubungkan ke Real Project / Startup (Opsional)
                  </label>
                  <select
                    value={relatedProjectId}
                    onChange={(e) => setRelatedProjectId(e.target.value ? Number(e.target.value) : '')}
                    className="w-full rounded-xl border border-sky-200 bg-white px-3 py-2 text-xs text-slate-800"
                  >
                    <option value="">-- Tidak terhubung --</option>
                    {realProjects.map((rp) => (
                      <option key={rp.id} value={rp.id}>
                        {rp.title}
                      </option>
                    ))}
                  </select>
                </div>
              )}

              <div className="rounded-2xl bg-violet-50/70 border border-violet-200/80 p-3 flex items-center justify-between gap-2">
                <span className="text-xs font-semibold text-violet-900">Rapikan bahasa jadi versi profesional?</span>
                <button
                  type="button"
                  onClick={handleAIRebrand}
                  disabled={rebranding}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-violet-600 hover:bg-violet-700 disabled:opacity-50 px-3 py-1.5 text-xs font-semibold text-white shrink-0"
                >
                  {rebranding ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
                  Rapikan
                </button>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                <div className="sm:col-span-2">
                  <label className="block text-xs font-medium text-slate-700 mb-1">Judul Karya *</label>
                  <input
                    required
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    placeholder="Contoh: Aplikasi Kasir UMKM Offline-First"
                    className="w-full rounded-xl border border-slate-200 bg-slate-50/60 focus:bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Organisasi / Kampus / Startup</label>
                  <input
                    value={organization}
                    onChange={(e) => setOrganization(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 bg-slate-50/60 focus:bg-white px-3 py-2 text-xs text-slate-900"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Peran Anda</label>
                  <input
                    value={role}
                    onChange={(e) => setRole(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 bg-slate-50/60 focus:bg-white px-3 py-2 text-xs text-slate-900"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-xs font-medium text-slate-700 mb-1">Cerita / Deskripsi</label>
                  <textarea
                    rows={4}
                    value={proDescription || rawDescription}
                    onChange={(e) => setProDescription(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 bg-slate-50/60 focus:bg-white px-3.5 py-2.5 text-xs text-slate-900"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-xs font-medium text-slate-700 mb-1">Hasil / Dampak Nyata</label>
                  <input
                    value={impactMetrics}
                    onChange={(e) => setImpactMetrics(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 bg-slate-50/60 focus:bg-white px-3 py-2 text-xs text-slate-900"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Skill / Teknologi (koma)</label>
                  <input
                    value={techStackText}
                    onChange={(e) => setTechStackText(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 bg-slate-50/60 focus:bg-white px-3 py-2 text-xs text-slate-900"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Link Demo / Karya</label>
                  <input
                    value={projectUrl}
                    onChange={(e) => setProjectUrl(e.target.value)}
                    placeholder="https://..."
                    className="w-full rounded-xl border border-slate-200 bg-slate-50/60 focus:bg-white px-3 py-2 text-xs text-slate-900"
                  />
                </div>
              </div>

              {renderPhotoUploadBox()}
            </div>
          )}

          <div className="flex items-center justify-end gap-2 pt-2 border-t border-slate-100">
            <button
              type="button"
              onClick={onClose}
              className="rounded-xl px-4 py-2 text-xs font-semibold text-slate-500 hover:bg-slate-100"
            >
              Batal
            </button>
            <button
              type="submit"
              disabled={saving}
              className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 px-5 py-2.5 text-xs font-semibold text-white shadow-sm"
            >
              {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
              {inputMode === 'ai_quick' && !aiMappedReady ? 'Petakan & Simpan' : 'Simpan'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
