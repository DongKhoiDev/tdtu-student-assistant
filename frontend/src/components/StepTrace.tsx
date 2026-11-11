import React, { useEffect, useState } from 'react';
import { ChevronRight, CircleCheck, Loader2 } from 'lucide-react';
import { cn } from '../utils';
import { ProcessStep } from '../types';

function formatMs(ms?: number): string {
  if (ms === undefined) return '';
  return ms < 1000 ? `${ms} ms` : `${(ms / 1000).toFixed(1).replace('.', ',')} s`;
}

function formatElapsed(sec: number): string {
  const m = Math.floor(sec / 60);
  return m ? `${m} phút ${sec % 60} giây` : `${sec} giây`;
}

/** Vết xử lý của pipeline (sự kiện `step` từ /api/ask/stream), trình bày như danh sách công việc:
 * đang chạy thì hiện đủ các bước và đồng hồ; xong thì thu về một dòng, bấm để mở lại. */
export function StepTrace({ steps, running }: { steps: ProcessStep[]; running: boolean }) {
  const [open, setOpen] = useState(false);
  const [startedAt] = useState(() => Date.now());
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    if (!running) return;
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, [running]);

  if (!steps.length) return null;
  const totalMs = steps.reduce((sum, s) => sum + (s.ms ?? 0), 0);
  const current = [...steps].reverse().find((s) => s.status === 'running');

  if (!running && !open) {
    return (
      <button
        onClick={() => setOpen(true)}
        className="mb-3 flex items-center gap-1.5 text-xs text-content-tertiary hover:text-content-primary cursor-pointer"
      >
        <CircleCheck className="w-3.5 h-3.5" />
        Đã xử lý qua {steps.length} bước · {formatMs(totalMs)}
        <ChevronRight className="w-3.5 h-3.5" />
      </button>
    );
  }

  return (
    <div className="mb-3 text-[13px]">
      <ol className="rounded-xl bg-black/[0.03] dark:bg-white/[0.04] px-3.5 py-2.5 space-y-1.5">
        {steps.map((s) => (
          <li key={s.id} className="flex items-start gap-2.5">
            {s.status === 'running'
              ? <Loader2 className="w-4 h-4 mt-px shrink-0 animate-spin text-content-primary" />
              : <CircleCheck className="w-4 h-4 mt-px shrink-0 text-content-tertiary" />}
            <div className="flex-1 min-w-0 leading-snug">
              <span className={s.status === 'running' ? 'text-content-primary' : 'text-content-secondary'}>{s.label}</span>
              {s.detail && <span className="block text-[11px] text-content-tertiary">{s.detail}</span>}
            </div>
            {s.ms !== undefined && <span className="text-[11px] text-content-tertiary shrink-0">{formatMs(s.ms)}</span>}
          </li>
        ))}
      </ol>
      {running ? (
        <p className="mt-2 flex items-center gap-2 text-xs text-content-tertiary">
          <span className="w-1.5 h-1.5 rounded-full bg-accent-primary animate-pulse" />
          <span className="text-content-secondary">{current ? current.label : 'Đang xử lý'}</span>
          {formatElapsed(Math.max(0, Math.round((now - startedAt) / 1000)))}
        </p>
      ) : (
        <button
          onClick={() => setOpen(false)}
          className={cn('mt-1.5 text-xs text-content-tertiary hover:text-content-primary cursor-pointer')}
        >
          Thu gọn
        </button>
      )}
    </div>
  );
}
