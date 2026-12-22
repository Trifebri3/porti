import React, { useState } from 'react';
import {
  ExternalLink,
  Github,
  Linkedin,
  Mail,
  MapPin,
  Printer,
  Sparkles,
  FileText,
  Award,
  X,
  Link2,
  Send,
} from 'lucide-react';
import type { CategoryKey, PortfolioItem } from '../types';
import { CATEGORY_META } from '../types';

interface Props {
  items: PortfolioItem[];
  settings: Record<string, any>;
  onOpenLinkedInStudio: (item: PortfolioItem) => void;
}

export const PortfolioView: React.FC<Props> = ({ items, settings, onOpenLinkedInStudio }) => {
  const [lightboxImg, setLightboxImg] = useState<{ url: string; caption?: string | null } | null>(null);
  const [showRawCampus, setShowRawCampus] = useState<Record<number, boolean>>({});

  const pillars: CategoryKey[] = [
    'real_project',
    'campus_pro',
    'achievement',
    'pro_activity',
    'social_impact',
    'other_activity',
  ];

  return (
    <div className="space-y-7 max-w-4xl mx-auto">
      {/* Clean White Editorial Profile Card */}
      <div className="bg-white rounded-3xl border border-slate-200/80 shadow-sm p-6 sm:p-8">
        <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
          <div className="space-y-2.5">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 border border-emerald-200 px-3 py-1 text-[11px] font-semibold text-emerald-700">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
              Portofolio Profesional
            </span>
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-900">
              {settings.profile_name || 'Nama Anda'}
            </h1>
            <p className="text-sm sm:text-base text-indigo-600 font-semibold">
              {settings.profile_headline || 'Full-Stack Engineer & Builder'}
            </p>
            <p className="text-sm text-slate-600 max-w-2xl leading-relaxed">
              {settings.profile_bio ||
                'Membangun produk digital dan solusi berdampak nyata dari kampus hingga skala startup.'}
            </p>
            <div className="flex flex-wrap items-center gap-4 pt-2 text-xs text-slate-500">
              {settings.profile_location && (
                <span className="inline-flex items-center gap-1">
                  <MapPin className="w-3.5 h-3.5" /> {settings.profile_location}
                </span>
              )}
              {settings.profile_email && (
                <a href={`mailto:${settings.profile_email}`} className="inline-flex items-center gap-1 hover:text-indigo-600">
                  <Mail className="w-3.5 h-3.5" /> {settings.profile_email}
                </a>
              )}
              {settings.profile_linkedin_url && (
                <a href={settings.profile_linkedin_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-sky-600 hover:underline">
                  <Linkedin className="w-3.5 h-3.5" /> LinkedIn
                </a>
              )}
              {settings.profile_github_url && (
                <a href={settings.profile_github_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-slate-700 hover:text-slate-900">
                  <Github className="w-3.5 h-3.5" /> GitHub
                </a>
              )}
            </div>
          </div>

          <button
            onClick={() => window.print()}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 hover:bg-slate-100 px-3.5 py-2 text-xs font-semibold text-slate-700 shrink-0 print:hidden"
          >
            <Printer className="w-3.5 h-3.5" />
            Simpan PDF
          </button>
        </div>
      </div>

      {/* 4 Clean Pillar Sections */}
      {pillars.map((cat) => {
        const meta = CATEGORY_META[cat];
        const list = items.filter((i) => i.category === cat);
        if (list.length === 0) return null;

        return (
          <section key={cat} className="space-y-3.5">
            <div className="flex items-center justify-between px-1">
              <h2 className="text-lg font-bold text-slate-900">{meta.label}</h2>
              <span className="text-xs text-slate-400">{list.length} karya</span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {list.map((item) => {
                const relatedProj = item.related_project_id
                  ? items.find((p) => p.id === item.related_project_id)
                  : null;
                const showingRaw = !!showRawCampus[item.id];

                return (
                  <article
                    key={item.id}
                    className="bg-white rounded-2xl border border-slate-200/80 shadow-sm p-5 flex flex-col justify-between gap-4"
                  >
                    <div className="space-y-2.5">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          {(item.date_start || item.date_end) && (
                            <span className="text-[11px] text-slate-400 block mb-0.5">
                              {item.date_start} {item.date_end ? `– ${item.date_end}` : ''}
                            </span>
                          )}
                          <h3 className="text-base font-bold text-slate-900 leading-snug">
                            {showingRaw && item.raw_title ? item.raw_title : item.title}
                          </h3>
                          {item.organization && (
                            <p className="text-xs text-slate-500 mt-0.5">
                              {item.role ? `${item.role} · ` : ''}
                              {item.organization}
                            </p>
                          )}
                        </div>
                        {cat === 'campus_pro' && item.raw_description && (
                          <button
                            onClick={() => setShowRawCampus((p) => ({ ...p, [item.id]: !p[item.id] }))}
                            className="inline-flex items-center gap-1 rounded-lg bg-violet-50 text-violet-700 px-2 py-1 text-[10px] font-semibold shrink-0"
                          >
                            <Sparkles className="w-3 h-3" />
                            {showingRaw ? 'Versi Pro' : 'Asli'}
                          </button>
                        )}
                      </div>

                      <p className="text-xs text-slate-600 whitespace-pre-line leading-relaxed">
                        {showingRaw
                          ? item.raw_description
                          : item.professional_description || item.raw_description || 'Belum ada deskripsi.'}
                      </p>

                      {item.impact_metrics && (
                        <div className="rounded-xl bg-emerald-50 px-3 py-2 text-xs text-emerald-800 flex items-start gap-2">
                          <Award className="w-4 h-4 shrink-0 mt-0.5 text-emerald-600" />
                          <span>{item.impact_metrics}</span>
                        </div>
                      )}

                      {relatedProj && (
                        <div className="inline-flex items-center gap-1.5 text-xs text-sky-700 bg-sky-50 rounded-lg px-2.5 py-1">
                          <Link2 className="w-3.5 h-3.5" />
                          Terkait: <strong>{relatedProj.title}</strong>
                        </div>
                      )}

                      {item.evidences.length > 0 && (
                        <div className="flex flex-wrap gap-2 pt-1">
                          {item.evidences.map((ev) =>
                            ev.file_type === 'image' ? (
                              <button
                                key={ev.id}
                                onClick={() => setLightboxImg({ url: ev.file_url, caption: ev.caption || ev.original_name })}
                                className="w-20 h-16 rounded-xl overflow-hidden border border-slate-200 hover:border-indigo-400"
                              >
                                <img src={ev.file_url} alt={ev.original_name} className="w-full h-full object-cover" />
                              </button>
                            ) : (
                              <a
                                key={ev.id}
                                href={ev.file_url}
                                target="_blank"
                                rel="noreferrer"
                                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-[11px] text-slate-700"
                              >
                                <FileText className="w-3.5 h-3.5 text-indigo-600" />
                                <span className="max-w-[110px] truncate">{ev.original_name}</span>
                              </a>
                            )
                          )}
                        </div>
                      )}
                    </div>

                    <div className="pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap gap-1.5">
                        {(item.tech_stack || []).map((t) => (
                          <span key={t} className="rounded-lg bg-slate-100 px-2 py-0.5 text-[10px] font-medium text-slate-600">
                            {t}
                          </span>
                        ))}
                      </div>
                      <div className="flex items-center gap-2.5 print:hidden">
                        {item.project_url && (
                          <a href={item.project_url} target="_blank" rel="noreferrer" className="text-xs font-medium text-indigo-600 inline-flex items-center gap-1">
                            <ExternalLink className="w-3.5 h-3.5" /> Demo
                          </a>
                        )}
                        {item.repo_url && (
                          <a href={item.repo_url} target="_blank" rel="noreferrer" className="text-xs font-medium text-slate-500 inline-flex items-center gap-1">
                            <Github className="w-3.5 h-3.5" /> Kode
                          </a>
                        )}
                        <button
                          onClick={() => onOpenLinkedInStudio(item)}
                          className="text-xs font-semibold text-sky-600 inline-flex items-center gap-1"
                        >
                          <Send className="w-3 h-3" /> Bagikan
                        </button>
                      </div>
                    </div>
                  </article>
                );
              })}
            </div>
          </section>
        );
      })}

      {lightboxImg && (
        <div
          onClick={() => setLightboxImg(null)}
          className="fixed inset-0 z-50 bg-slate-900/80 backdrop-blur-sm flex items-center justify-center p-4"
        >
          <div className="relative max-w-3xl" onClick={(e) => e.stopPropagation()}>
            <button
              onClick={() => setLightboxImg(null)}
              className="absolute -top-10 right-0 text-white flex items-center gap-1 text-xs"
            >
              <X className="w-5 h-5" /> Tutup
            </button>
            <img src={lightboxImg.url} alt="Bukti" className="max-h-[82vh] rounded-2xl bg-white" />
            {lightboxImg.caption && (
              <p className="text-center text-xs text-white mt-2">{lightboxImg.caption}</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
