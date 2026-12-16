import React, { useState, useEffect } from 'react';
import { createPortal } from 'react-dom';
import { 
  X, 
  CheckCircle2, 
  FileText, 
  Copy, 
  Check, 
  ExternalLink, 
  Layers, 
  Database,
  Eye,
  Maximize2,
  Minimize2
} from 'lucide-react';
import { cn } from '../utils';
import { Message } from '../types';
import { getApiBaseUrl } from '../api';

interface ArtifactPanelProps {
  isOpen: boolean;
  onClose: () => void;
  activeMessage: Message | null;
}

export function ArtifactPanel({ isOpen, onClose, activeMessage }: ArtifactPanelProps) {
  const [copied, setCopied] = useState(false);
  const [previewDoc, setPreviewDoc] = useState<{ url: string; title: string; page: number } | null>(null);
  const [isMaximized, setIsMaximized] = useState(false);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && previewDoc) {
        setPreviewDoc(null);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [previewDoc]);

  const sources = activeMessage?.sources || [];
  const config = activeMessage?.config || 'L7-ft';
  const processingTime = activeMessage?.processing_time_ms || 0;

  const handleCopySources = () => {
    if (!sources.length) return;
    const text = sources.map((s, i) => (
      `[${i + 1}] ${s.document || 'Văn bản quy chế'}\n` +
      `${s.article ? `Điều: ${s.article}` : ''} ${s.clause ? `Khoản: ${s.clause}` : ''}\n` +
      `Độ phù hợp: ${(s.relevance_score * 100).toFixed(1)}%\n` +
      (s.text ? `Nội dung: ${s.text}\n` : '')
    )).join('\n---\n');

    try {
      navigator.clipboard?.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Clipboard không khả dụng trên HTTP mạng LAN
    }
  };

  return (
    <>
      {/* Backdrop cho màn hình nhỏ (< lg) khi bảng nguồn mở dạng drawer */}
      {isOpen && (
        <div
          className="fixed inset-0 bg-black/25 z-20 lg:hidden"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      <aside
        className={cn(
          "bg-panel border-l border-border-subtle h-screen transition-all duration-300 ease-[cubic-bezier(0.16,1,0.3,1)] flex flex-col shrink-0 select-none overflow-hidden",
          // Mobile/tablet (< lg): drawer trượt từ phải; Desktop (>= lg): đẩy ngang bố cục chat, không che nội dung
          "fixed inset-y-0 right-0 z-30 shadow-2xl w-[min(24rem,92vw)] lg:static lg:z-auto lg:shadow-none",
          isOpen
            ? "translate-x-0 lg:w-96"
            : "translate-x-full pointer-events-none lg:pointer-events-auto lg:translate-x-0 lg:w-0 lg:border-l-0"
        )}
      >
      <div className="w-[min(24rem,92vw)] lg:w-96 h-full flex flex-col">
      {/* Header */}
      <div className="h-14 border-b border-border-subtle flex items-center px-4 justify-between bg-black/5 dark:bg-white/5 shrink-0">
        <div className="flex items-center gap-2">
          <Layers className="w-4 h-4 text-accent-primary" />
          <span className="text-xs font-bold uppercase tracking-wider text-content-secondary">
            Ngữ cảnh truy xuất & Trích dẫn
          </span>
        </div>
        <div className="flex gap-2 items-center">
          <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse" />
          <button 
            onClick={onClose}
            className="p-1 rounded-md hover:bg-black/5 dark:hover:bg-white/5 text-content-tertiary hover:text-content-primary transition-colors cursor-pointer"
            title="Đóng bảng"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      </div>

      <div className="p-4 space-y-5 flex-1 overflow-y-auto">
        {/* Verification Status Banner */}
        <div className="flex items-center justify-between">
          <span className="text-[10px] font-bold text-content-tertiary uppercase tracking-wider">
            Trạng thái xác thực
          </span>
          {sources.length > 0 ? (
            <span className="text-[10px] bg-green-500/10 text-green-700 dark:text-green-400 border border-green-500/20 px-2 py-0.5 rounded-full font-semibold flex items-center gap-1">
              <CheckCircle2 className="w-3 h-3" />
              Đã đối chiếu với kho quy chế
            </span>
          ) : (
            <span className="text-[10px] bg-black/5 dark:bg-white/5 text-content-tertiary border border-border-subtle px-2 py-0.5 rounded-full font-semibold">
              Chưa có nguồn đối chiếu
            </span>
          )}
        </div>

        {/* Quick Stats Grid */}
        <div className="grid grid-cols-3 gap-2">
          <div className="bg-canvas border border-border-subtle rounded-xl p-2.5 text-center">
            <p className="text-[9px] uppercase font-bold text-content-tertiary">Cấu hình</p>
            <p className="text-sm font-bold text-accent-primary mt-0.5">{config}</p>
          </div>
          <div className="bg-canvas border border-border-subtle rounded-xl p-2.5 text-center">
            <p className="text-[9px] uppercase font-bold text-content-tertiary">Số đoạn</p>
            <p className="text-sm font-bold text-content-primary mt-0.5">{sources.length}</p>
          </div>
          <div className="bg-canvas border border-border-subtle rounded-xl p-2.5 text-center">
            <p className="text-[9px] uppercase font-bold text-content-tertiary">Thời gian</p>
            <p className="text-sm font-bold text-content-primary mt-0.5">{processingTime} ms</p>
          </div>
        </div>

        {/* Sources List */}
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h4 className="text-xs font-bold uppercase tracking-wider text-content-primary flex items-center gap-1.5">
              <Database className="w-3.5 h-3.5 text-accent-primary" />
              Các đoạn văn bản đã trích xuất ({sources.length})
            </h4>
          </div>

          {sources.length === 0 ? (
            <div className="text-center py-8 text-content-tertiary text-xs bg-canvas rounded-xl border border-dashed border-border-subtle p-4">
              Không có nguồn trích xuất cho tin nhắn này (Hội thoại xã giao hoặc No-RAG).
            </div>
          ) : (
            <div className="space-y-3">
              {sources.map((src, idx) => {
                const rawScore = Number(src.relevance_score || 0);
                return (
                  <div 
                    key={idx}
                    className="bg-canvas border border-border-subtle rounded-xl p-3 space-y-2 hover:border-accent-primary/40 transition-colors shadow-2xs"
                  >
                    {/* Header info */}
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-center gap-2 overflow-hidden">
                        <span className="w-5 h-5 rounded bg-accent-primary/10 text-accent-primary flex items-center justify-center font-mono text-[10px] font-bold shrink-0">
                          {idx + 1}
                        </span>
                        <p className="text-xs font-semibold text-content-primary truncate">
                          {src.document || 'Văn bản quy chế TDTU'}
                        </p>
                      </div>
                      <span className={cn(
                        "text-[9px] font-mono px-1.5 py-0.5 rounded font-bold shrink-0",
                        rawScore >= 0.65 ? "bg-green-500/10 text-green-700 dark:text-green-400" : "bg-amber-500/10 text-amber-700 dark:text-amber-400"
                      )}>
                        Score: {rawScore.toFixed(2)}
                      </span>
                    </div>

                    {/* Article & Clause badges */}
                    {(src.article || src.clause) && (
                      <div className="flex flex-wrap gap-1.5">
                        {src.article && (
                          <span className="text-[10px] bg-panel border border-border-subtle px-1.5 py-0.5 rounded text-content-secondary font-medium">
                            {src.article}
                          </span>
                        )}
                        {src.clause && (
                          <span className="text-[10px] bg-panel border border-border-subtle px-1.5 py-0.5 rounded text-content-secondary font-medium">
                            {src.clause}
                          </span>
                        )}
                      </div>
                    )}

                    {/* Text snippet */}
                    {src.text && (
                      <p className="text-[11px] text-content-secondary bg-panel p-2.5 rounded-lg border border-border-subtle/60 leading-relaxed font-sans line-clamp-6 select-text">
                        {src.text}
                      </p>
                    )}

                    {/* Document link / Jump to exact page in PDF */}
                    {src.pdf_url && (
                      <div className="pt-2 flex items-center justify-between border-t border-border-subtle/50">
                        <span className="text-[10px] text-content-tertiary flex items-center gap-1 font-mono font-medium">
                          <FileText className="w-3.5 h-3.5 text-accent-primary" />
                          {src.page ? `Trang ${src.page}` : 'Văn bản gốc'}
                        </span>
                        
                        <div className="flex items-center gap-1.5">
                          {/* Quick View Button */}
                          <button
                            type="button"
                            onClick={() => setPreviewDoc({
                              url: `${getApiBaseUrl()}${src.pdf_url}${src.page ? `#page=${src.page}` : ''}`,
                              title: src.document || 'Văn bản quy chế TDTU',
                              page: src.page || 1,
                            })}
                            className="text-[10px] font-semibold text-content-primary hover:text-accent-primary flex items-center gap-1 bg-black/5 dark:bg-white/5 hover:bg-black/10 dark:hover:bg-white/10 px-2 py-1 rounded-md transition-colors cursor-pointer"
                            title="Xem nhanh văn bản ngay trong ứng dụng"
                          >
                            <Eye className="w-3 h-3 text-accent-primary" />
                            <span>Xem trước</span>
                          </button>

                          {/* Open New Tab Button */}
                          <a 
                            href={`${getApiBaseUrl()}${src.pdf_url}${src.page ? `#page=${src.page}` : ''}`}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-[10px] font-semibold text-accent-primary hover:text-accent-hover flex items-center gap-1 bg-accent-primary/10 hover:bg-accent-primary/20 px-2 py-1 rounded-md transition-colors"
                            title={`Mở file gốc tại đúng trang ${src.page || 1} trên tab mới`}
                          >
                            <span>Mở tab mới {src.page ? `(Trang ${src.page})` : ''}</span>
                            <ExternalLink className="w-3 h-3" />
                          </a>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>
      
      {/* Footer Actions */}
      <div className="p-4 border-t border-border-subtle flex gap-2 shrink-0 bg-panel">
        <button 
          onClick={handleCopySources}
          disabled={sources.length === 0}
          className="flex-1 text-[11px] font-bold uppercase tracking-wider border border-border-subtle py-2.5 rounded-xl hover:bg-black/5 dark:hover:bg-white/5 transition-colors text-content-primary flex items-center justify-center gap-1.5 cursor-pointer disabled:opacity-50"
        >
          {copied ? <Check className="w-3.5 h-3.5 text-green-600" /> : <Copy className="w-3.5 h-3.5" />}
          <span>{copied ? 'Đã sao chép' : 'Sao chép nguồn'}</span>
        </button>
        <button 
          onClick={onClose}
          className="px-4 text-[11px] font-bold uppercase tracking-wider bg-accent-primary hover:bg-accent-hover text-white py-2.5 rounded-xl transition-colors cursor-pointer"
        >
          Đóng
        </button>
      </div>
      </div>
    </aside>

    {/* Embedded In-App PDF Preview Modal via React Portal (spans full viewport) */}
    {previewDoc && typeof document !== 'undefined' && createPortal(
      <div 
        className="fixed inset-0 z-50 bg-black/75 backdrop-blur-xs flex items-center justify-center p-2 sm:p-4 md:p-6 animate-in fade-in duration-200"
        onClick={() => setPreviewDoc(null)}
      >
        <div 
          className={cn(
            "bg-panel border border-border-subtle shadow-2xl flex flex-col overflow-hidden transition-all duration-200",
            isMaximized 
              ? "fixed inset-2 sm:inset-3 rounded-xl z-50" 
              : "w-full max-w-6xl h-[92vh] rounded-2xl"
          )}
          onClick={(e) => e.stopPropagation()}
        >
          {/* Modal Header */}
          <div className="px-4 py-3 border-b border-border-subtle flex items-center justify-between bg-canvas shrink-0">
            <div className="flex items-center gap-3 min-w-0 pr-4">
              <div className="w-8 h-8 rounded-lg bg-accent-primary/10 text-accent-primary flex items-center justify-center shrink-0">
                <FileText className="w-4 h-4" />
              </div>
              <div className="truncate">
                <p className="text-xs sm:text-sm font-bold text-content-primary truncate">{previewDoc.title}</p>
                <p className="text-[10px] text-content-tertiary">Trình duyệt văn bản quy chế chính thức TDTU</p>
              </div>
              <span className="text-[11px] sm:text-xs bg-accent-primary/15 text-accent-primary px-3 py-1 rounded-full font-mono font-bold shrink-0 shadow-xs">
                Đang mở Trang {previewDoc.page}
              </span>
            </div>

            <div className="flex items-center gap-2 shrink-0">
              <button
                type="button"
                onClick={() => setIsMaximized(!isMaximized)}
                className="p-1.5 rounded-lg text-content-tertiary hover:text-content-primary hover:bg-black/5 dark:hover:bg-white/5 transition-colors cursor-pointer"
                title={isMaximized ? "Thu nhỏ cửa sổ" : "Mở rộng tối đa"}
              >
                {isMaximized ? <Minimize2 className="w-4 h-4" /> : <Maximize2 className="w-4 h-4" />}
              </button>
              <a
                href={previewDoc.url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-xs font-semibold text-accent-primary hover:text-accent-hover flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-accent-primary/10 hover:bg-accent-primary/20 transition-colors"
                title="Mở tài liệu trong tab mới của trình duyệt"
              >
                <span>Mở tab mới</span>
                <ExternalLink className="w-3.5 h-3.5" />
              </a>
              <button
                type="button"
                onClick={() => setPreviewDoc(null)}
                className="p-1.5 rounded-lg text-content-tertiary hover:text-content-primary hover:bg-black/5 dark:hover:bg-white/5 transition-colors cursor-pointer"
                title="Đóng xem trước (Esc)"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
          </div>

          {/* Modal PDF Viewer Body */}
          <div className="flex-1 bg-neutral-900 relative">
            <iframe
              key={previewDoc.url}
              src={previewDoc.url}
              className="w-full h-full border-0"
              title={`Văn bản gốc: ${previewDoc.title}`}
            />
          </div>
        </div>
      </div>,
      document.body
    )}
  </>
);
}
