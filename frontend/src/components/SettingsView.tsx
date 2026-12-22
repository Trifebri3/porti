import React, { useState, useEffect } from 'react';
import {
  Save,
  User,
  ChevronDown,
  ChevronUp,
  Sliders,
  Linkedin,
  ExternalLink,
  Loader2,
  Brain,
  Cpu,
  Sparkles,
} from 'lucide-react';
import type { HealthStatus } from '../types';
import { api } from '../api';
import { AITrainerView } from './AITrainerView';

interface Props {
  settings: Record<string, any>;
  health: HealthStatus | null;
  onRefresh: () => Promise<void>;
  onNotify: (msg: string, type?: 'success' | 'error') => void;
}

export const SettingsView: React.FC<Props> = ({ settings, health, onRefresh, onNotify }) => {
  const [form, setForm] = useState<Record<string, any>>(settings);
  const [saving, setSaving] = useState(false);

  // Technical menus are HIDDEN by default so the UI stays clean & user-focused
  const [showTechnical, setShowTechnical] = useState(false);
  const [techTab, setTechTab] = useState<'ai_keys' | 'linkedin' | 'trainer'>('ai_keys');

  useEffect(() => {
    setForm(settings);
  }, [settings]);

  const setField = (k: string, v: string) => setForm((prev) => ({ ...prev, [k]: v }));

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.saveSettings(form);
      await onRefresh();
      onNotify('Pengaturan disimpan!');
    } catch (err: any) {
      onNotify(err.message || 'Gagal menyimpan', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleConnectLinkedIn = async () => {
    try {
      await api.saveSettings(form);
      const { url } = await api.getLinkedInAuthUrl();
      window.location.href = url;
    } catch (err: any) {
      onNotify(err.message || 'Lengkapi Client ID & Secret LinkedIn dulu.', 'error');
    }
  };

  return (
    <div className="max-w-3xl mx-auto space-y-5">
      {/* Main User-Friendly Profile Card */}
      <form onSubmit={handleSave} className="bg-white rounded-2xl border border-slate-200/80 shadow-sm p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h1 className="text-base font-bold text-slate-900 flex items-center gap-2">
            <User className="w-4 h-4 text-indigo-600" />
            Profil Portofolio Anda
          </h1>
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 px-4 py-2 text-xs font-semibold text-white shadow-sm"
          >
            {saving ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Save className="w-3.5 h-3.5" />}
            Simpan
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Nama Lengkap</label>
            <input
              value={form.profile_name || ''}
              onChange={(e) => setField('profile_name', e.target.value)}
              className="w-full rounded-xl border border-slate-200 bg-slate-50/70 focus:bg-white px-3 py-2 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Lokasi</label>
            <input
              value={form.profile_location || ''}
              onChange={(e) => setField('profile_location', e.target.value)}
              className="w-full rounded-xl border border-slate-200 bg-slate-50/70 focus:bg-white px-3 py-2 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none"
            />
          </div>
          <div className="sm:col-span-2">
            <label className="block text-xs font-medium text-slate-600 mb-1">Headline Singkat</label>
            <input
              value={form.profile_headline || ''}
              onChange={(e) => setField('profile_headline', e.target.value)}
              className="w-full rounded-xl border border-slate-200 bg-slate-50/70 focus:bg-white px-3 py-2 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none"
            />
          </div>
          <div className="sm:col-span-2">
            <label className="block text-xs font-medium text-slate-600 mb-1">Tentang Anda</label>
            <textarea
              rows={2}
              value={form.profile_bio || ''}
              onChange={(e) => setField('profile_bio', e.target.value)}
              className="w-full rounded-xl border border-slate-200 bg-slate-50/70 focus:bg-white px-3 py-2 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Email</label>
            <input
              value={form.profile_email || ''}
              onChange={(e) => setField('profile_email', e.target.value)}
              placeholder="nama@email.com"
              className="w-full rounded-xl border border-slate-200 bg-slate-50/70 focus:bg-white px-3 py-2 text-xs text-slate-900"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Link LinkedIn</label>
            <input
              value={form.profile_linkedin_url || ''}
              onChange={(e) => setField('profile_linkedin_url', e.target.value)}
              placeholder="https://linkedin.com/in/..."
              className="w-full rounded-xl border border-slate-200 bg-slate-50/70 focus:bg-white px-3 py-2 text-xs text-slate-900"
            />
          </div>
          <div className="sm:col-span-2">
            <label className="block text-xs font-medium text-slate-600 mb-1">Link GitHub / Website</label>
            <input
              value={form.profile_github_url || ''}
              onChange={(e) => setField('profile_github_url', e.target.value)}
              placeholder="https://github.com/..."
              className="w-full rounded-xl border border-slate-200 bg-slate-50/70 focus:bg-white px-3 py-2 text-xs text-slate-900"
            />
          </div>
        </div>
      </form>

      {/* Hidden Technical Drawer (Collapsed by default!) */}
      <div className="bg-white rounded-2xl border border-slate-200/80 shadow-sm overflow-hidden">
        <button
          type="button"
          onClick={() => setShowTechnical((v) => !v)}
          className="w-full px-6 py-4 flex items-center justify-between text-left hover:bg-slate-50 transition"
        >
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-slate-100 text-slate-600">
              <Sliders className="w-4 h-4" />
            </div>
            <div>
              <span className="text-sm font-semibold text-slate-900 block">
                Pengaturan Lanjutan (AI, API & Latih Model)
              </span>
              <span className="text-[11px] text-slate-500">
                Disembunyikan agar tampilan tetap simpel. Ketuk untuk mengatur Gemini, Ollama, LinkedIn API, atau melatih AI sendiri.
              </span>
            </div>
          </div>
          {showTechnical ? (
            <ChevronUp className="w-4 h-4 text-slate-400 shrink-0" />
          ) : (
            <ChevronDown className="w-4 h-4 text-slate-400 shrink-0" />
          )}
        </button>

        {showTechnical && (
          <div className="border-t border-slate-100 p-5 space-y-5 bg-slate-50/40">
            {/* Sub-tabs inside Technical Drawer */}
            <div className="inline-flex rounded-2xl bg-slate-200/70 p-1">
              <button
                type="button"
                onClick={() => setTechTab('ai_keys')}
                className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
                  techTab === 'ai_keys' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600'
                }`}
              >
                <Sparkles className="w-3.5 h-3.5" /> Gemini & Ollama
              </button>
              <button
                type="button"
                onClick={() => setTechTab('linkedin')}
                className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
                  techTab === 'linkedin' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600'
                }`}
              >
                <Linkedin className="w-3.5 h-3.5" /> LinkedIn API
              </button>
              <button
                type="button"
                onClick={() => setTechTab('trainer')}
                className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
                  techTab === 'trainer' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600'
                }`}
              >
                <Brain className="w-3.5 h-3.5" /> Latih AI Sendiri
              </button>
            </div>

            {techTab === 'ai_keys' && (
              <form onSubmit={handleSave} className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="bg-white rounded-2xl border border-slate-200 p-4 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-slate-900 flex items-center gap-1.5">
                      <Cpu className="w-4 h-4 text-cyan-600" /> Ollama Lokal
                    </span>
                    <span className={`text-[11px] font-medium ${health?.ollama.available ? 'text-emerald-600' : 'text-slate-400'}`}>
                      {health?.ollama.available ? 'Aktif' : 'Offline'}
                    </span>
                  </div>
                  <input
                    value={form.ollama_base_url || 'http://localhost:11434'}
                    onChange={(e) => setField('ollama_base_url', e.target.value)}
                    placeholder="http://localhost:11434"
                    className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs text-slate-800"
                  />
                  <input
                    value={form.ollama_model || 'llama3.2'}
                    onChange={(e) => setField('ollama_model', e.target.value)}
                    placeholder="llama3.2"
                    className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs text-slate-800"
                  />
                </div>

                <div className="bg-white rounded-2xl border border-slate-200 p-4 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-slate-900 flex items-center gap-1.5">
                      <Sparkles className="w-4 h-4 text-violet-600" /> Google Gemini API
                    </span>
                    <span className={`text-[11px] font-medium ${health?.gemini.available ? 'text-emerald-600' : 'text-slate-400'}`}>
                      {health?.gemini.available ? 'Siap' : 'Opsional'}
                    </span>
                  </div>
                  <input
                    type="password"
                    value={form.gemini_api_key || ''}
                    onChange={(e) => setField('gemini_api_key', e.target.value)}
                    placeholder="GEMINI_API_KEY (AIzaSy...)"
                    className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs text-slate-800"
                  />
                  <select
                    value={form.gemini_model || 'gemini-3.5-flash-lite'}
                    onChange={(e) => setField('gemini_model', e.target.value)}
                    className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs text-slate-800"
                  >
                    <option value="gemini-3.5-flash-lite">gemini-3.5-flash-lite (Disarankan)</option>
                    <option value="gemini-2.5-flash">gemini-2.5-flash</option>
                    <option value="gemini-2.5-pro">gemini-2.5-pro</option>
                  </select>
                </div>

                <div className="md:col-span-2 flex justify-end">
                  <button
                    type="submit"
                    disabled={saving}
                    className="rounded-xl bg-indigo-600 hover:bg-indigo-700 px-4 py-2 text-xs font-semibold text-white"
                  >
                    Simpan Pengaturan AI
                  </button>
                </div>
              </form>
            )}

            {techTab === 'linkedin' && (
              <form onSubmit={handleSave} className="bg-white rounded-2xl border border-slate-200 p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs font-bold text-slate-900">Koneksi LinkedIn Auto-Post</span>
                  <button
                    type="button"
                    onClick={handleConnectLinkedIn}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-sky-600 hover:bg-sky-700 px-3.5 py-1.5 text-xs font-semibold text-white"
                  >
                    Hubungkan LinkedIn OAuth <ExternalLink className="w-3 h-3" />
                  </button>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <input
                    value={form.linkedin_client_id || ''}
                    onChange={(e) => setField('linkedin_client_id', e.target.value)}
                    placeholder="LinkedIn Client ID"
                    className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs text-slate-800"
                  />
                  <input
                    type="password"
                    value={form.linkedin_client_secret || ''}
                    onChange={(e) => setField('linkedin_client_secret', e.target.value)}
                    placeholder="LinkedIn Client Secret"
                    className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs text-slate-800"
                  />
                  <input
                    type="password"
                    value={form.linkedin_access_token || ''}
                    onChange={(e) => setField('linkedin_access_token', e.target.value)}
                    placeholder="Access Token (otomatis/manual)"
                    className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs text-slate-800"
                  />
                  <input
                    value={form.linkedin_person_urn || ''}
                    onChange={(e) => setField('linkedin_person_urn', e.target.value)}
                    placeholder="urn:li:person:..."
                    className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs text-slate-800"
                  />
                </div>
                <div className="flex justify-end">
                  <button
                    type="submit"
                    disabled={saving}
                    className="rounded-xl bg-indigo-600 hover:bg-indigo-700 px-4 py-2 text-xs font-semibold text-white"
                  >
                    Simpan Koneksi LinkedIn
                  </button>
                </div>
              </form>
            )}

            {techTab === 'trainer' && (
              <AITrainerView health={health} onRefreshHealth={onRefresh} onNotify={onNotify} />
            )}
          </div>
        )}
      </div>
    </div>
  );
};
