import React, { useState } from 'react';
import {
  Search,
  Plus,
  Download,
  Send,
  Edit3,
  Trash2,
  Paperclip,
  Sparkles,
  Check,
} from 'lucide-react';
import type { CategoryKey, PortfolioItem } from '../types';
import { CATEGORY_META } from '../types';

interface Props {
  items: PortfolioItem[];
  onQuickCreate: (payload: Partial<PortfolioItem>) => Promise<void>;
  onInlineUpdate: (id: number, payload: Partial<PortfolioItem>) => Promise<void>;
  onEditItem: (item: PortfolioItem) => void;
  onDeleteItem: (id: number) => Promise<void>;
  onOpenLinkedInStudio: (item: PortfolioItem) => void;
}

export const SpreadsheetView: React.FC<Props> = ({
  items,
  onQuickCreate,
  onInlineUpdate,
  onEditItem,
  onDeleteItem,
  onOpenLinkedInStudio,
}) => {
  const [filterCat, setFilterCat] = useState<string>('all');
  const [search, setSearch] = useState('');
  const [editingCell, setEditingCell] = useState<{ id: number; field: string; value: string } | null>(null);

  const [newCat, setNewCat] = useState<CategoryKey>('real_project');
  const [newTitle, setNewTitle] = useState('');
  const [newOrg, setNewOrg] = useState('');
  const [newRole, setNewRole] = useState('');
  const [newMetrics, setNewMetrics] = useState('');
  const [adding, setAdding] = useState(false);

  const filtered = items.filter((item) => {
    if (filterCat !== 'all' && item.category !== filterCat) return false;
    if (search.trim()) {
      const q = search.toLowerCase();
      return (
        item.title.toLowerCase().includes(q) ||
        (item.organization || '').toLowerCase().includes(q) ||
        (item.role || '').toLowerCase().includes(q) ||
        (item.impact_metrics || '').toLowerCase().includes(q)
      );
    }
    return true;
  });

  const handleQuickAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim()) return;
    setAdding(true);
    try {
      await onQuickCreate({
        category: newCat,
        title: newTitle.trim(),
        raw_title: newCat === 'campus_pro' ? newTitle.trim() : undefined,
        organization: newOrg.trim() || undefined,
        role: newRole.trim() || undefined,
        impact_metrics: newMetrics.trim() || undefined,
        status: 'completed',
        pos_x: 60 + (items.length % 4) * 310,
        pos_y: 60 + Math.floor(items.length / 4) * 240,
      });
      setNewTitle('');
      setNewOrg('');
      setNewRole('');
      setNewMetrics('');
    } finally {
      setAdding(false);
    }
  };

  const commitCell = async () => {
    if (!editingCell) return;
    const { id, field, value } = editingCell;
    setEditingCell(null);
    await onInlineUpdate(id, { [field]: value });
  };

  const exportCSV = () => {
    const headers = ['ID', 'Pilar', 'Judul', 'Organisasi', 'Peran', 'Dampak', 'LinkedIn'];
    const rows = filtered.map((i) => [
      i.id,
      CATEGORY_META[i.category].label,
      `"${(i.title || '').replace(/"/g, '""')}"`,
      `"${(i.organization || '').replace(/"/g, '""')}"`,
      `"${(i.role || '').replace(/"/g, '""')}"`,
      `"${(i.impact_metrics || '').replace(/"/g, '""')}"`,
      i.linkedin_status,
    ]);
    const csv = [headers.join(','), ...rows.map((r) => r.join(','))].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `portopulse-${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const renderEditableCell = (
    item: PortfolioItem,
    field: 'title' | 'organization' | 'role' | 'impact_metrics',
    placeholder: string
  ) => {
    const isEditing = editingCell?.id === item.id && editingCell?.field === field;
    const currentVal = (item[field] as string) || '';
    if (isEditing) {
      return (
        <div className="flex items-center gap-1">
          <input
            autoFocus
            value={editingCell.value}
            onChange={(e) => setEditingCell({ ...editingCell, value: e.target.value })}
            onBlur={commitCell}
            onKeyDown={(e) => {
              if (e.key === 'Enter') commitCell();
              if (e.key === 'Escape') setEditingCell(null);
            }}
            className="w-full rounded-lg bg-white border border-indigo-500 px-2 py-1 text-xs text-slate-900 focus:outline-none"
          />
          <button onMouseDown={commitCell} className="text-emerald-600">
            <Check className="w-3.5 h-3.5" />
          </button>
        </div>
      );
    }
    return (
      <div
        onClick={() => setEditingCell({ id: item.id, field, value: currentVal })}
        title="Ketuk untuk edit langsung"
        className="cursor-text rounded-lg px-1.5 py-1 -mx-1.5 hover:bg-slate-100 transition min-h-[26px] flex items-center"
      >
        {currentVal ? (
          <span className={field === 'title' ? 'font-semibold text-slate-900' : 'text-slate-600'}>{currentVal}</span>
        ) : (
          <span className="text-slate-300 italic">{placeholder}</span>
        )}
      </div>
    );
  };

  return (
    <div className="space-y-3">
      {/* Clean Filter & Search Bar */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 bg-white rounded-2xl border border-slate-200/80 shadow-sm p-3.5">
        <div className="flex flex-wrap items-center gap-1.5">
          {[
            { key: 'all', label: `Semua (${items.length})` },
            { key: 'achievement', label: 'Pencapaian' },
            { key: 'campus_pro', label: 'Kampus → Pro' },
            { key: 'real_project', label: 'Real & Startup' },
            { key: 'pro_activity', label: 'Aktivitas Pro' },
            { key: 'social_impact', label: 'Social Impact' },
            { key: 'other_activity', label: 'Lainnya' },
          ].map((tab) => (
            <button
              key={tab.key}
              onClick={() => setFilterCat(tab.key)}
              className={`rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
                filterCat === tab.key
                  ? 'bg-indigo-600 text-white'
                  : 'bg-slate-100 text-slate-600 hover:bg-slate-200/70'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-2">
          <div className="relative flex-1 md:w-56">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Cari karya..."
              className="w-full rounded-xl border border-slate-200 bg-slate-50 focus:bg-white pl-9 pr-3 py-1.5 text-xs text-slate-900 placeholder-slate-400 focus:border-indigo-500 focus:outline-none"
            />
          </div>
          <button
            onClick={exportCSV}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700 transition shrink-0"
          >
            <Download className="w-3.5 h-3.5" />
            CSV
          </button>
        </div>
      </div>

      {/* Clean White Spreadsheet Table */}
      <div className="bg-white rounded-2xl border border-slate-200/80 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50/80 text-slate-500 text-[11px] font-semibold">
                <th className="py-3 px-3 w-10 text-center">#</th>
                <th className="py-3 px-3 min-w-[130px]">Kategori</th>
                <th className="py-3 px-3 min-w-[220px]">Judul</th>
                <th className="py-3 px-3 min-w-[150px]">Organisasi / Startup</th>
                <th className="py-3 px-3 min-w-[130px]">Peran</th>
                <th className="py-3 px-3 min-w-[190px]">Hasil / Dampak</th>
                <th className="py-3 px-3 min-w-[75px]">Bukti</th>
                <th className="py-3 px-3 text-right min-w-[135px]">Aksi</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {/* Quick Add Row */}
              <tr className="bg-indigo-50/40">
                <td className="py-2.5 px-3 text-center text-indigo-600 font-bold">+</td>
                <td className="py-2.5 px-3">
                  <select
                    value={newCat}
                    onChange={(e) => setNewCat(e.target.value as CategoryKey)}
                    className="w-full rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-xs text-slate-800 focus:border-indigo-500 focus:outline-none"
                  >
                    <option value="achievement">Pencapaian</option>
                    <option value="campus_pro">Kampus → Pro</option>
                    <option value="real_project">Real & Startup</option>
                    <option value="pro_activity">Aktivitas Pro</option>
                    <option value="social_impact">Social Impact</option>
                    <option value="other_activity">Aktivitas Lainnya</option>
                  </select>
                </td>
                <td className="py-2.5 px-3">
                  <input
                    value={newTitle}
                    onChange={(e) => setNewTitle(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && handleQuickAdd(e)}
                    placeholder="Tulis judul lalu Enter..."
                    className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-900 placeholder-slate-400 focus:border-indigo-500 focus:outline-none"
                  />
                </td>
                <td className="py-2.5 px-3">
                  <input
                    value={newOrg}
                    onChange={(e) => setNewOrg(e.target.value)}
                    placeholder="Tempat / Startup"
                    className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-900 placeholder-slate-400 focus:border-indigo-500 focus:outline-none"
                  />
                </td>
                <td className="py-2.5 px-3">
                  <input
                    value={newRole}
                    onChange={(e) => setNewRole(e.target.value)}
                    placeholder="Peran"
                    className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-900 placeholder-slate-400 focus:border-indigo-500 focus:outline-none"
                  />
                </td>
                <td className="py-2.5 px-3">
                  <input
                    value={newMetrics}
                    onChange={(e) => setNewMetrics(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && handleQuickAdd(e)}
                    placeholder="Hasil nyata..."
                    className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-900 placeholder-slate-400 focus:border-indigo-500 focus:outline-none"
                  />
                </td>
                <td className="py-2.5 px-3 text-slate-400">—</td>
                <td className="py-2.5 px-3 text-right">
                  <button
                    onClick={handleQuickAdd}
                    disabled={adding || !newTitle.trim()}
                    className="inline-flex items-center gap-1 rounded-lg bg-indigo-600 hover:bg-indigo-700 disabled:opacity-40 px-3 py-1.5 text-xs font-semibold text-white transition"
                  >
                    <Plus className="w-3.5 h-3.5" /> Tambah
                  </button>
                </td>
              </tr>

              {filtered.map((item, idx) => {
                const meta = CATEGORY_META[item.category];
                return (
                  <tr key={item.id} className="hover:bg-slate-50/70 transition">
                    <td className="py-2.5 px-3 text-center text-slate-400">{idx + 1}</td>
                    <td className="py-2.5 px-3">
                      <span className={`inline-block rounded-full border px-2.5 py-0.5 text-[10px] font-semibold ${meta.badgeClass}`}>
                        {meta.shortLabel}
                      </span>
                    </td>
                    <td className="py-2.5 px-3">{renderEditableCell(item, 'title', 'Tambah judul...')}</td>
                    <td className="py-2.5 px-3">{renderEditableCell(item, 'organization', 'Organisasi...')}</td>
                    <td className="py-2.5 px-3">{renderEditableCell(item, 'role', 'Peran...')}</td>
                    <td className="py-2.5 px-3">{renderEditableCell(item, 'impact_metrics', 'Dampak...')}</td>
                    <td className="py-2.5 px-3">
                      <button
                        onClick={() => onEditItem(item)}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] text-slate-600 hover:border-indigo-300"
                      >
                        <Paperclip className="w-3 h-3 text-indigo-600" />
                        {item.evidences.length}
                      </button>
                    </td>
                    <td className="py-2.5 px-3">
                      <div className="flex items-center justify-end gap-1">
                        <button
                          onClick={() => onEditItem(item)}
                          title="Edit & Bukti"
                          className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500 hover:text-slate-900"
                        >
                          {item.category === 'campus_pro' ? (
                            <Sparkles className="w-3.5 h-3.5 text-violet-600" />
                          ) : (
                            <Edit3 className="w-3.5 h-3.5" />
                          )}
                        </button>
                        <button
                          onClick={() => onOpenLinkedInStudio(item)}
                          title="Posting ke LinkedIn"
                          className="p-1.5 rounded-lg bg-sky-50 hover:bg-sky-100 text-sky-600"
                        >
                          <Send className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={() => onDeleteItem(item.id)}
                          title="Hapus"
                          className="p-1.5 rounded-lg hover:bg-rose-50 text-slate-400 hover:text-rose-600"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
