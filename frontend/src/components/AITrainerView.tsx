import React, { useEffect, useState } from 'react';
import {
  Play,
  Plus,
  Trash2,
  Download,
  Sparkles,
  CheckCircle2,
  Loader2,
  Import,
} from 'lucide-react';
import type { CategoryKey, HealthStatus, TrainedModelRun, TrainingSample } from '../types';
import { CATEGORY_META } from '../types';
import { api } from '../api';

interface Props {
  health: HealthStatus | null;
  onRefreshHealth: () => Promise<void>;
  onNotify: (msg: string, type?: 'success' | 'error') => void;
}

export const AITrainerView: React.FC<Props> = ({ health, onRefreshHealth, onNotify }) => {
  const [samples, setSamples] = useState<TrainingSample[]>([]);
  const [runs, setRuns] = useState<TrainedModelRun[]>([]);
  const [training, setTraining] = useState(false);
  const [importing, setImporting] = useState(false);

  const [taskType, setTaskType] = useState<'linkedin_post' | 'rebrand'>('linkedin_post');
  const [category, setCategory] = useState<CategoryKey>('real_project');
  const [inputText, setInputText] = useState('');
  const [outputText, setOutputText] = useState('');

  const [testText, setTestText] = useState('');
  const [testResult, setTestResult] = useState<any>(null);
  const [testing, setTesting] = useState(false);

  const loadTrainerData = async () => {
    const [s, r] = await Promise.all([api.listTrainingSamples(), api.listTrainingRuns()]);
    setSamples(s);
    setRuns(r);
  };

  useEffect(() => {
    loadTrainerData();
  }, []);

  const handleImportPortfolio = async () => {
    setImporting(true);
    try {
      const res = await api.importPortfolioToDataset();
      await loadTrainerData();
      await onRefreshHealth();
      onNotify(`${res.imported} sampel diimpor dari portofolio.`);
    } finally {
      setImporting(false);
    }
  };

  const handleTrain = async () => {
    setTraining(true);
    try {
      const run = await api.trainCustomModel('PortoPulse-Personal-AI', true);
      await loadTrainerData();
      await onRefreshHealth();
      onNotify(`Model ${run.version} selesai dilatih (${run.duration_ms}ms)!`);
    } catch (err: any) {
      onNotify(err.message || 'Training gagal', 'error');
    } finally {
      setTraining(false);
    }
  };

  const handleAddSample = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputText.trim() || !outputText.trim()) return;
    await api.createTrainingSample({
      task_type: taskType,
      category,
      tone: 'storytelling',
      language: 'id',
      input_text: inputText.trim(),
      output_text: outputText.trim(),
      tags: [],
    });
    setInputText('');
    setOutputText('');
    await loadTrainerData();
    onNotify('Contoh tulisan ditambahkan ke dataset!');
  };

  const handleTest = async () => {
    if (!testText.trim()) return;
    setTesting(true);
    try {
      const res = await api.predictWithCustomModel({
        text: testText.trim(),
        task_type: 'linkedin_post',
        language: 'id',
      });
      setTestResult(res);
    } catch (err: any) {
      onNotify(err.message || 'Latih model dulu.', 'error');
    } finally {
      setTesting(false);
    }
  };

  const cm = health?.custom_model;

  return (
    <div className="space-y-4">
      {/* Status & Actions */}
      <div className="bg-white rounded-2xl border border-slate-200 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xs font-bold text-slate-900">Model AI Pribadi</span>
            {cm?.available && (
              <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-full">
                <CheckCircle2 className="w-3 h-3" /> {cm.version} Aktif
              </span>
            )}
          </div>
          <p className="text-[11px] text-slate-500 mt-0.5">
            {samples.length} sampel latih · {runs.length} riwayat training
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={handleImportPortfolio}
            disabled={importing}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-700"
          >
            {importing ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Import className="w-3.5 h-3.5" />}
            Impor Portofolio
          </button>
          <button
            type="button"
            onClick={handleTrain}
            disabled={training}
            className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 px-3.5 py-1.5 text-xs font-semibold text-white"
          >
            {training ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
            Latih Sekarang
          </button>
        </div>
      </div>

      {/* Add Sample */}
      <form onSubmit={handleAddSample} className="bg-white rounded-2xl border border-slate-200 p-4 space-y-2.5">
        <span className="text-xs font-bold text-slate-900 block">Tambah Contoh Gaya Tulisan Anda</span>
        <div className="grid grid-cols-2 gap-2">
          <select
            value={taskType}
            onChange={(e) => setTaskType(e.target.value as any)}
            className="rounded-xl border border-slate-200 px-2.5 py-1.5 text-xs text-slate-800"
          >
            <option value="linkedin_post">LinkedIn Post</option>
            <option value="rebrand">Rebrand Pro</option>
          </select>
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value as CategoryKey)}
            className="rounded-xl border border-slate-200 px-2.5 py-1.5 text-xs text-slate-800"
          >
            <option value="achievement">Pencapaian</option>
            <option value="campus_pro">Kampus → Pro</option>
            <option value="real_project">Real & Startup</option>
            <option value="pro_activity">Aktivitas Pro</option>
            <option value="social_impact">Social Impact</option>
            <option value="other_activity">Aktivitas Lainnya</option>
          </select>
        </div>
        <input
          required
          value={inputText}
          onChange={(e) => setInputText(e.target.value)}
          placeholder="Input: ringkasan karya..."
          className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs text-slate-900"
        />
        <textarea
          required
          rows={3}
          value={outputText}
          onChange={(e) => setOutputText(e.target.value)}
          placeholder="Output: contoh tulisan gaya Anda..."
          className="w-full rounded-xl border border-slate-200 p-3 text-xs text-slate-900"
        />
        <div className="flex justify-end">
          <button type="submit" className="inline-flex items-center gap-1 rounded-xl bg-slate-900 hover:bg-slate-800 px-3.5 py-1.5 text-xs font-semibold text-white">
            <Plus className="w-3.5 h-3.5" /> Tambah Sampel
          </button>
        </div>
      </form>

      {/* Quick Test + Export */}
      <div className="bg-white rounded-2xl border border-slate-200 p-4 space-y-2.5">
        <span className="text-xs font-bold text-slate-900 block">Uji Model & Export Fine-Tuning</span>
        <div className="flex gap-2">
          <input
            value={testText}
            onChange={(e) => setTestText(e.target.value)}
            placeholder="Ketik ide project untuk diuji..."
            className="flex-1 rounded-xl border border-slate-200 px-3 py-1.5 text-xs text-slate-900"
          />
          <button
            type="button"
            onClick={handleTest}
            disabled={testing || !testText.trim()}
            className="inline-flex items-center gap-1 rounded-xl bg-indigo-50 text-indigo-700 hover:bg-indigo-100 px-3 py-1.5 text-xs font-semibold"
          >
            {testing ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
            Uji
          </button>
        </div>
        {testResult?.result?.content && (
          <div className="rounded-xl bg-slate-50 border border-slate-200 p-3 text-xs text-slate-700 whitespace-pre-line">
            {testResult.result.content}
          </div>
        )}
        <div className="flex flex-wrap gap-2 pt-1">
          <a href="/api/trainer/export/jsonl" className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-[11px] text-slate-600 hover:bg-slate-50">
            <Download className="w-3 h-3" /> Dataset .jsonl
          </a>
          <a href="/api/trainer/export/lora-script" className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-[11px] text-slate-600 hover:bg-slate-50">
            <Download className="w-3 h-3" /> Script LoRA
          </a>
          <a href="/api/trainer/export/modelfile" className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-[11px] text-slate-600 hover:bg-slate-50">
            <Download className="w-3 h-3" /> Ollama Modelfile
          </a>
        </div>
      </div>

      {/* Compact Sample List */}
      <div className="space-y-1.5 max-h-48 overflow-y-auto">
        {samples.map((s) => (
          <div key={s.id} className="bg-white rounded-xl border border-slate-200 px-3 py-2 flex items-center justify-between gap-2 text-xs">
            <div className="min-w-0">
              <span className={`text-[10px] font-semibold px-1.5 py-0.5 rounded border mr-2 ${CATEGORY_META[s.category].badgeClass}`}>
                {CATEGORY_META[s.category].shortLabel}
              </span>
              <span className="text-slate-700 truncate">{s.input_text}</span>
            </div>
            <button
              type="button"
              onClick={async () => {
                await api.deleteTrainingSample(s.id);
                loadTrainerData();
              }}
              className="text-slate-400 hover:text-rose-600 shrink-0"
            >
              <Trash2 className="w-3.5 h-3.5" />
            </button>
          </div>
        ))}
      </div>
    </div>
  );
};
