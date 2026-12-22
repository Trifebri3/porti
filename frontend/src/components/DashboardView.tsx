import React from 'react';
import {
  Trophy,
  GraduationCap,
  Rocket,
  Users,
  HeartHandshake,
  Layers,
  Mic,
  Plus,
  Paperclip,
  Send,
  ChevronRight,
  Clock,
} from 'lucide-react';
import type { CategoryKey, DashboardSummary, LinkedInPost, PortfolioItem } from '../types';
import { CATEGORY_META } from '../types';

interface Props {
  userName: string;
  items: PortfolioItem[];
  posts: LinkedInPost[];
  summary: DashboardSummary | null;
  onAddNew: (category: CategoryKey) => void;
  onEditItem: (item: PortfolioItem) => void;
  onOpenLinkedInStudio: (item: PortfolioItem) => void;
  onSwitchTab: (tab: string) => void;
}

const PILLAR_ICONS: Record<CategoryKey, React.ReactNode> = {
  achievement: <Trophy className="w-5 h-5 text-amber-600" />,
  campus_pro: <GraduationCap className="w-5 h-5 text-violet-600" />,
  real_project: <Rocket className="w-5 h-5 text-emerald-600" />,
  pro_activity: <Users className="w-5 h-5 text-sky-600" />,
  social_impact: <HeartHandshake className="w-5 h-5 text-rose-600" />,
  other_activity: <Layers className="w-5 h-5 text-slate-600" />,
};

export const DashboardView: React.FC<Props> = ({
  userName,
  items,
  posts,
  summary,
  onAddNew,
  onEditItem,
  onOpenLinkedInStudio,
  onSwitchTab,
}) => {
  const pillars: CategoryKey[] = [
    'achievement',
    'campus_pro',
    'real_project',
    'pro_activity',
    'social_impact',
    'other_activity',
  ];
  const scheduledPosts = posts.filter((p) => p.status === 'scheduled');
  const firstName = (userName || 'Anda').split(' ')[0];

  return (
    <div className="space-y-6">
      {/* Calm Welcome Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Halo, {firstName} 👋
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">
            {summary
              ? `${summary.total_items} karya tersimpan · ${summary.total_evidences} bukti dokumentasi · ${summary.posts_posted} terbit di LinkedIn`
              : 'Kelola portofolio & posting LinkedIn Anda dengan simpel.'}
          </p>
        </div>
        <button
          onClick={() => onAddNew('real_project')}
          className="inline-flex items-center justify-center gap-2 rounded-2xl bg-indigo-600 hover:bg-indigo-700 active:scale-[0.98] px-4 py-2.5 text-xs font-semibold text-white shadow-sm transition shrink-0"
        >
          <Mic className="w-4 h-4" />
          Catat Cepat (AI / Suara)
        </button>
      </div>

      {/* 6 Clean White Category Cards */}
      <div className="grid grid-cols-2 md:grid-cols-3 gap-3 sm:gap-4">
        {pillars.map((key) => {
          const meta = CATEGORY_META[key];
          const count = summary?.counts?.[key] ?? items.filter((i) => i.category === key).length;
          return (
            <div
              key={key}
              className="bg-white rounded-2xl border border-slate-200/80 shadow-sm hover:shadow-md hover:border-slate-300/80 p-4 sm:p-5 flex flex-col justify-between transition"
            >
              <div>
                <div className="flex items-center justify-between mb-3">
                  <div className={`p-2.5 rounded-xl ${meta.accentBg}`}>
                    {PILLAR_ICONS[key]}
                  </div>
                  <span className="text-2xl font-bold text-slate-900">{count}</span>
                </div>
                <h3 className="font-semibold text-slate-900 text-sm leading-snug">{meta.label}</h3>
                <p className="text-[11px] text-slate-500 mt-1 line-clamp-2">{meta.description}</p>
              </div>
              <button
                onClick={() => onAddNew(key)}
                className="mt-4 pt-3 border-t border-slate-100 inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:text-indigo-700"
              >
                <Plus className="w-3.5 h-3.5" /> Tambah
              </button>
            </div>
          );
        })}
      </div>

      {/* Recent Portfolio List + Simple Schedule Card */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200/80 shadow-sm overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-100 flex items-center justify-between">
            <h2 className="font-semibold text-sm text-slate-900">Karya & Aktivitas Terbaru</h2>
            <button
              onClick={() => onSwitchTab('spreadsheet')}
              className="inline-flex items-center gap-0.5 text-xs font-medium text-indigo-600 hover:text-indigo-700"
            >
              Lihat Semua <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>
          <div className="divide-y divide-slate-100">
            {items.slice(0, 6).map((item) => {
              const meta = CATEGORY_META[item.category];
              return (
                <div
                  key={item.id}
                  onClick={() => onEditItem(item)}
                  className="px-5 py-3.5 hover:bg-slate-50/80 cursor-pointer flex items-center justify-between gap-3 transition"
                >
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2 mb-1">
                      <span className={`text-[10px] font-semibold px-2 py-0.5 rounded-full border ${meta.badgeClass}`}>
                        {meta.shortLabel}
                      </span>
                      {item.evidences.length > 0 && (
                        <span className="inline-flex items-center gap-1 text-[11px] text-slate-400">
                          <Paperclip className="w-3 h-3" /> {item.evidences.length}
                        </span>
                      )}
                      {item.linkedin_status === 'posted' && (
                        <span className="text-[11px] font-medium text-emerald-600">● Terbit</span>
                      )}
                    </div>
                    <h3 className="font-semibold text-sm text-slate-900 truncate">{item.title}</h3>
                    <p className="text-xs text-slate-500 truncate mt-0.5">
                      {item.organization || item.subtitle || 'Ketuk untuk lengkapi detail & bukti'}
                    </p>
                  </div>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onOpenLinkedInStudio(item);
                    }}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-sky-50 text-sky-700 hover:bg-sky-100 px-3 py-1.5 text-xs font-semibold shrink-0 transition"
                  >
                    <Send className="w-3 h-3" />
                    Posting
                  </button>
                </div>
              );
            })}
            {items.length === 0 && (
              <div className="py-12 text-center text-xs text-slate-400">
                Belum ada karya. Tekan tombol <strong>Catat Karya Baru</strong> di atas untuk memulai.
              </div>
            )}
          </div>
        </div>

        {/* Simple Upcoming Posts */}
        <div className="bg-white rounded-2xl border border-slate-200/80 shadow-sm p-5 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-3">
              <h2 className="font-semibold text-sm text-slate-900 flex items-center gap-2">
                <Clock className="w-4 h-4 text-indigo-600" />
                Jadwal LinkedIn
              </h2>
              <button
                onClick={() => onSwitchTab('linkedin')}
                className="text-xs font-medium text-indigo-600 hover:underline"
              >
                Kelola
              </button>
            </div>
            {scheduledPosts.length > 0 ? (
              <div className="space-y-2.5">
                {scheduledPosts.slice(0, 3).map((post) => (
                  <div key={post.id} className="rounded-xl bg-slate-50 border border-slate-100 p-3">
                    <div className="text-[11px] font-semibold text-indigo-600 mb-1">
                      {post.scheduled_at ? new Date(post.scheduled_at).toLocaleString('id-ID') : '-'}
                    </div>
                    <p className="text-xs text-slate-600 line-clamp-2 whitespace-pre-line">{post.content}</p>
                  </div>
                ))}
              </div>
            ) : (
              <div className="rounded-2xl bg-slate-50 border border-dashed border-slate-200 p-6 text-center">
                <p className="text-xs text-slate-500 leading-relaxed">
                  Belum ada postingan terjadwal. Tekan <strong>Posting</strong> pada karya mana saja untuk membuat draf otomatis.
                </p>
              </div>
            )}
          </div>

          <button
            onClick={() => onSwitchTab('portfolio')}
            className="mt-4 w-full rounded-xl border border-slate-200 hover:bg-slate-50 py-2.5 text-xs font-semibold text-slate-700 transition"
          >
            Lihat Tampilan Portofolio Publik →
          </button>
        </div>
      </div>
    </div>
  );
};
