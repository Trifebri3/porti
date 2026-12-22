import React, { useRef, useState } from 'react';
import {
  ZoomIn,
  ZoomOut,
  LayoutGrid,
  Plus,
  Send,
  Paperclip,
  Edit3,
  Link2,
} from 'lucide-react';
import type { CategoryKey, PortfolioItem } from '../types';
import { CATEGORY_META } from '../types';

interface Props {
  items: PortfolioItem[];
  onSavePosition: (id: number, x: number, y: number) => Promise<void>;
  onEditItem: (item: PortfolioItem) => void;
  onOpenLinkedInStudio: (item: PortfolioItem) => void;
  onAddNew: (category: CategoryKey) => void;
}

const CARD_W = 285;
const CARD_H = 180;

export const CanvasView: React.FC<Props> = ({
  items,
  onSavePosition,
  onEditItem,
  onOpenLinkedInStudio,
  onAddNew,
}) => {
  const [zoom, setZoom] = useState(1);
  const [localPos, setLocalPos] = useState<Record<number, { x: number; y: number }>>({});
  const draggingRef = useRef<{
    id: number;
    startClientX: number;
    startClientY: number;
    origX: number;
    origY: number;
  } | null>(null);

  const getPos = (item: PortfolioItem) => localPos[item.id] ?? { x: item.pos_x ?? 60, y: item.pos_y ?? 60 };

  const handlePointerDown = (e: React.PointerEvent, item: PortfolioItem) => {
    if ((e.target as HTMLElement).closest('button')) return;
    const pos = getPos(item);
    draggingRef.current = {
      id: item.id,
      startClientX: e.clientX,
      startClientY: e.clientY,
      origX: pos.x,
      origY: pos.y,
    };
    (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
  };

  const handlePointerMove = (e: React.PointerEvent) => {
    const drag = draggingRef.current;
    if (!drag) return;
    const dx = (e.clientX - drag.startClientX) / zoom;
    const dy = (e.clientY - drag.startClientY) / zoom;
    const nx = Math.max(16, Math.round(drag.origX + dx));
    const ny = Math.max(16, Math.round(drag.origY + dy));
    setLocalPos((prev) => ({ ...prev, [drag.id]: { x: nx, y: ny } }));
  };

  const handlePointerUp = async () => {
    const drag = draggingRef.current;
    if (!drag) return;
    draggingRef.current = null;
    const finalPos = localPos[drag.id];
    if (finalPos && (finalPos.x !== drag.origX || finalPos.y !== drag.origY)) {
      await onSavePosition(drag.id, finalPos.x, finalPos.y);
    }
  };

  const autoArrangeByPillars = async () => {
    const order: CategoryKey[] = [
      'achievement',
      'campus_pro',
      'real_project',
      'pro_activity',
      'social_impact',
      'other_activity',
    ];
    const updates: Record<number, { x: number; y: number }> = {};
    const promises: Promise<void>[] = [];

    order.forEach((cat, colIdx) => {
      const catItems = items.filter((i) => i.category === cat);
      catItems.forEach((item, rowIdx) => {
        const x = 40 + colIdx * 320;
        const y = 50 + rowIdx * 220;
        updates[item.id] = { x, y };
        promises.push(onSavePosition(item.id, x, y));
      });
    });

    setLocalPos((prev) => ({ ...prev, ...updates }));
    await Promise.all(promises);
  };

  const connections = items
    .filter((i) => i.related_project_id)
    .map((act) => {
      const target = items.find((p) => p.id === act.related_project_id);
      if (!target) return null;
      const p1 = getPos(act);
      const p2 = getPos(target);
      return {
        id: `${act.id}-${target.id}`,
        x1: p1.x + CARD_W / 2,
        y1: p1.y + CARD_H / 2,
        x2: p2.x + CARD_W / 2,
        y2: p2.y + CARD_H / 2,
      };
    })
    .filter(Boolean) as { id: string; x1: number; y1: number; x2: number; y2: number }[];

  return (
    <div className="space-y-3">
      {/* Clean White Canvas Controls */}
      <div className="flex flex-wrap items-center justify-between gap-2 bg-white rounded-2xl border border-slate-200/80 shadow-sm px-4 py-2.5">
        <span className="text-xs text-slate-500">Geser kartu untuk menyusun peta karya Anda.</span>
        <div className="flex items-center gap-1.5">
          <button
            onClick={() => setZoom((z) => Math.max(0.6, +(z - 0.1).toFixed(1)))}
            className="p-1.5 rounded-xl border border-slate-200 hover:bg-slate-50 text-slate-600"
          >
            <ZoomOut className="w-4 h-4" />
          </button>
          <span className="text-xs font-medium text-slate-500 w-10 text-center">{Math.round(zoom * 100)}%</span>
          <button
            onClick={() => setZoom((z) => Math.min(1.3, +(z + 0.1).toFixed(1)))}
            className="p-1.5 rounded-xl border border-slate-200 hover:bg-slate-50 text-slate-600"
          >
            <ZoomIn className="w-4 h-4" />
          </button>
          <button
            onClick={autoArrangeByPillars}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-700"
          >
            <LayoutGrid className="w-3.5 h-3.5 text-indigo-600" />
            Rapikan
          </button>
          <button
            onClick={() => onAddNew('real_project')}
            className="inline-flex items-center gap-1 rounded-xl bg-indigo-600 hover:bg-indigo-700 px-3 py-1.5 text-xs font-semibold text-white"
          >
            <Plus className="w-3.5 h-3.5" /> Kartu
          </button>
        </div>
      </div>

      {/* Light Dotted Interactive Canvas */}
      <div className="relative h-[65vh] min-h-[480px] w-full overflow-auto rounded-2xl border border-slate-200/90 canvas-grid-bg shadow-inner">
        <div
          className="relative"
          style={{
            width: 1500,
            height: 1000,
            transform: `scale(${zoom})`,
            transformOrigin: '0 0',
          }}
        >
          <svg className="absolute inset-0 w-full h-full pointer-events-none">
            {connections.map((c) => {
              const midX = (c.x1 + c.x2) / 2;
              const d = `M ${c.x1} ${c.y1} C ${midX} ${c.y1}, ${midX} ${c.y2}, ${c.x2} ${c.y2}`;
              return (
                <g key={c.id}>
                  <path d={d} fill="none" stroke="#6366f1" strokeOpacity="0.45" strokeWidth="2" strokeDasharray="6 6" />
                  <circle cx={c.x1} cy={c.y1} r="4" fill="#0ea5e9" />
                  <circle cx={c.x2} cy={c.y2} r="4" fill="#10b981" />
                </g>
              );
            })}
          </svg>

          {items.map((item) => {
            const meta = CATEGORY_META[item.category];
            const pos = getPos(item);
            const firstImage = item.evidences.find((e) => e.file_type === 'image');
            const relatedProj = item.related_project_id
              ? items.find((p) => p.id === item.related_project_id)
              : null;

            return (
              <div
                key={item.id}
                onPointerDown={(e) => handlePointerDown(e, item)}
                onPointerMove={handlePointerMove}
                onPointerUp={handlePointerUp}
                style={{ left: pos.x, top: pos.y, width: CARD_W }}
                className="absolute select-none cursor-grab active:cursor-grabbing rounded-2xl border border-slate-200/90 bg-white shadow-md shadow-slate-200/70 hover:shadow-lg p-4 transition-shadow"
              >
                <div className="flex items-center justify-between gap-2 mb-2">
                  <span className={`text-[10px] font-semibold px-2 py-0.5 rounded-full border ${meta.badgeClass}`}>
                    {meta.shortLabel}
                  </span>
                  <div className="flex items-center gap-1">
                    {item.evidences.length > 0 && (
                      <span className="inline-flex items-center gap-0.5 text-[10px] text-slate-500 bg-slate-100 px-1.5 py-0.5 rounded">
                        <Paperclip className="w-2.5 h-2.5" /> {item.evidences.length}
                      </span>
                    )}
                    <button
                      onClick={() => onEditItem(item)}
                      className="p-1 rounded-lg hover:bg-slate-100 text-slate-500 hover:text-slate-900"
                    >
                      <Edit3 className="w-3.5 h-3.5" />
                    </button>
                    <button
                      onClick={() => onOpenLinkedInStudio(item)}
                      className="p-1 rounded-lg bg-sky-50 hover:bg-sky-100 text-sky-600"
                    >
                      <Send className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>

                {firstImage && (
                  <img
                    src={firstImage.file_url}
                    alt={item.title}
                    className="w-full h-24 object-cover rounded-xl mb-2.5 border border-slate-100 pointer-events-none"
                  />
                )}

                <h3 className="font-semibold text-sm text-slate-900 leading-snug line-clamp-2">{item.title}</h3>
                {item.organization && (
                  <p className="text-[11px] text-slate-500 mt-1 truncate">{item.organization}</p>
                )}
                {item.impact_metrics && (
                  <p className="text-[11px] text-emerald-700 mt-2 line-clamp-2 bg-emerald-50 rounded-xl px-2.5 py-1.5">
                    {item.impact_metrics}
                  </p>
                )}
                {relatedProj && (
                  <div className="mt-2 flex items-center gap-1 text-[10px] text-sky-600 truncate">
                    <Link2 className="w-3 h-3 shrink-0" />
                    <span className="truncate">{relatedProj.title}</span>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
