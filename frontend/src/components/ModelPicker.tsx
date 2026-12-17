import React, { useEffect, useRef, useState } from 'react';
import { Check, ChevronDown, Minus, Plus } from 'lucide-react';
import { cn } from '../utils';
import { ConfigOption, ConfigType } from '../types';

interface ModelPickerProps {
  options: ConfigOption[];
  value: ConfigType;
  onChange: (id: ConfigType) => void;
  topK: number;
  setTopK: (k: number) => void;
}

/** Bộ chọn cấu hình gọn trong ô nhập (kiểu bộ chọn mô hình của Claude): nút chữ nhỏ, danh sách mở lên trên. */
export function ModelPicker({ options, value, onChange, topK, setTopK }: ModelPickerProps) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const active = options.find((o) => o.id === value) ?? options[0];

  useEffect(() => {
    if (!open) return;
    const onDown = (e: MouseEvent) => { if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false); };
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') setOpen(false); };
    document.addEventListener('mousedown', onDown);
    document.addEventListener('keydown', onKey);
    return () => { document.removeEventListener('mousedown', onDown); document.removeEventListener('keydown', onKey); };
  }, [open]);

  return (
    <div ref={ref} className="relative">
      <button
        onClick={() => setOpen(!open)}
        aria-haspopup="listbox"
        aria-expanded={open}
        title={`Cấu hình ${active.badge}`}
        className="flex items-center gap-1 px-2 py-1 rounded-lg text-[13px] text-content-secondary hover:text-content-primary hover:bg-black/5 dark:hover:bg-white/5 cursor-pointer"
      >
        {active.label}
        <ChevronDown className="w-3.5 h-3.5 opacity-70" />
      </button>

      {open && (
        <div className="absolute bottom-full right-0 mb-2 w-80 bg-panel border border-border-subtle rounded-xl shadow-lg p-1.5 z-40" role="listbox">
          {options.map((o) => (
            <button
              key={o.id}
              role="option"
              aria-selected={o.id === value}
              onClick={() => { onChange(o.id); setOpen(false); }}
              title={`Cấu hình ${o.badge} trong ablation study`}
              className="w-full flex items-start gap-2 text-left px-2.5 py-2 rounded-lg hover:bg-black/5 dark:hover:bg-white/5 cursor-pointer"
            >
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-1.5">
                  <span className="text-[13px] font-medium text-content-primary truncate">{o.label}</span>
                  <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-black/5 dark:bg-white/10 text-content-secondary shrink-0">
                    {o.badge}
                  </span>
                </div>
                <div className="text-[11px] text-content-tertiary leading-snug mt-0.5">{o.desc}</div>
              </div>
              <Check className={cn('w-4 h-4 mt-0.5 shrink-0 text-accent-primary', o.id === value ? 'opacity-100' : 'opacity-0')} />
            </button>
          ))}
          <div className="border-t border-border-subtle/70 mt-1 pt-1.5 px-2.5 pb-1 flex items-center justify-between text-xs text-content-secondary">
            <span title="Số đoạn ngữ cảnh tối đa (1–8, mặc định 5)">Số đoạn truy xuất (top-k)</span>
            <div className="flex items-center gap-1">
              <button
                aria-label="Giảm"
                disabled={topK <= 1}
                onClick={() => setTopK(Math.max(1, topK - 1))}
                className="p-1 rounded-md hover:bg-black/5 dark:hover:bg-white/5 cursor-pointer disabled:opacity-35 disabled:cursor-not-allowed"
              >
                <Minus className="w-3 h-3" />
              </button>
              <span className="w-5 text-center tabular-nums text-content-primary">{topK}</span>
              <button
                aria-label="Tăng"
                disabled={topK >= 8}
                onClick={() => setTopK(Math.min(8, topK + 1))}
                className="p-1 rounded-md hover:bg-black/5 dark:hover:bg-white/5 cursor-pointer disabled:opacity-35 disabled:cursor-not-allowed"
              >
                <Plus className="w-3 h-3" />
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
