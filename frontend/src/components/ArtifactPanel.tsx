import React, { useState } from 'react';
import { 
  X, 
  CheckCircle2, 
  FileText, 
  Copy, 
  Check, 
  ExternalLink, 
  Layers, 
  Clock, 
  Database,
  Eye
} from 'lucide-react';
import { cn } from '../utils';
import { Message, SourceInfo } from '../types';

interface ArtifactPanelProps {
  isOpen: boolean;
  onClose: () => void;
  activeMessage: Message | null;
}

export function ArtifactPanel({ isOpen, onClose, activeMessage }: ArtifactPanelProps) {
  const [copied, setCopied] = useState(false);
  const [previewDoc, setPreviewDoc] = useState<{ url: string; title: string; page: number } | null>(null);

  const sources = activeMessage?.sources || [];
  const config = activeMessage?.config || 'D';
  const processingTime = activeMessage?.processing_time_ms || 0;

  const handleCopySources = () => {
    if (!sources.length) return;
    const text = sources.map((s, i) => (
      `[${i + 1}] ${s.document || 'Văn bản quy chế'}\n` +
      `${s.article ? `Điều: ${s.article}` : ''} ${s.clause ? `Khoản: ${s.clause}` : ''}\n` +
      `Độ phù hợp: ${(s.relevance_score * 100).toFixed(1)}%\n` +
      (s.text ? `Nội dung: ${s.text}\n` : '')
    )).join('\n---\n');

    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <aside
      className={cn(
        "fixed inset-y-0 right-0 w-96 bg-panel border-l border-border-subtle shadow-2xl transition-transform duration-300 ease-[cubic-bezier(0.16,1,0.3,1)] z-20 flex flex-col shrink-0 select-none",
        isOpen ? "translate-x-0" : "translate-x-full"
      )}
    >
      {/* Header */}
      <div className="h-14 border-b border-border-subtle flex items-center px-4 justify-between bg-black/5 dark:bg-white/5 shrink-0">
        <div className="flex items-center gap-2">
          <Layers className="w-4 h-4 text-accent-primary" />
          <span className="text-xs font-bold uppercase tracking-wider text-content-secondary">
            Cơ chế RAG & Nguồn trích dẫn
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
          <span className="text-[10px] bg-green-500/10 text-green-700 dark:text-green-400 border border-green-500/20 px-2 py-0.5 rounded-full font-semibold flex items-center gap-1">
            <CheckCircle2 className="w-3 h-3" />
            ChromaDB Vector Store Verified
          </span>
        </div>

        {/* Quick Stats Grid */}
        <div className="grid grid-cols-3 gap-2">
          <div className="bg-canvas border border-border-subtle rounded-xl p-2.5 text-center">
            <p className="text-[9px] uppercase font-bold text-content-tertiary">Cấu hình</p>
            <p className="text-sm font-bold text-accent-primary mt-0.5">Config {config}</p>
          </div>
          <div className="bg-canvas border border-border-subtle rounded-xl p-2.5 text-center">
            <p className="text-[9px] uppercase font-bold text-content-tertiary">Số Chunks</p>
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
                const relevance = Math.round((src.relevance_score || 0) * 100);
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
                        relevance >= 65 ? "bg-green-500/10 text-green-700 dark:text-green-400" : "bg-amber-500/10 text-amber-700 dark:text-amber-400"
                      )}>
                        {relevance}% match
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
                              url: `http://127.0.0.1:8000${src.pdf_url}${src.page ? `#page=${src.page}` : ''}`,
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
                            href={`http://127.0.0.1:8000${src.pdf_url}${src.page ? `#page=${src.page}` : ''}`}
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

      {/* Embedded In-App PDF Preview Modal */}
      {previewDoc && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-xs flex items-center justify-center p-3 sm:p-6 animate-in fade-in duration-200">
          <div className="bg-panel w-full max-w-5xl h-[88vh] rounded-2xl border border-border-subtle shadow-2xl flex flex-col overflow-hidden">
            {/* Modal Header */}
            <div className="p-3.5 border-b border-border-subtle flex items-center justify-between bg-canvas shrink-0">
              <div className="flex items-center gap-2.5 min-w-0 pr-4">
                <div className="w-7 h-7 rounded-lg bg-accent-primary/10 text-accent-primary flex items-center justify-center shrink-0">
                  <FileText className="w-4 h-4" />
                </div>
                <div className="truncate">
                  <p className="text-xs font-bold text-content-primary truncate">{previewDoc.title}</p>
                  <p className="text-[10px] text-content-tertiary">Trình duyệt văn bản quy chế TDTU</p>
                </div>
                <span className="text-[11px] bg-accent-primary/15 text-accent-primary px-2.5 py-0.5 rounded-full font-mono font-bold shrink-0">
                  Đang mở Trang {previewDoc.page}
                </span>
              </div>

              <div className="flex items-center gap-2 shrink-0">
                <a
                  href={previewDoc.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-xs font-semibold text-accent-primary hover:text-accent-hover flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-accent-primary/10 hover:bg-accent-primary/20 transition-colors"
                >
                  <span>Mở toàn màn hình</span>
                  <ExternalLink className="w-3.5 h-3.5" />
                </a>
                <button
                  type="button"
                  onClick={() => setPreviewDoc(null)}
                  className="p-1.5 rounded-lg text-content-tertiary hover:text-content-primary hover:bg-black/5 dark:hover:bg-white/5 transition-colors cursor-pointer"
                  title="Đóng xem trước"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>
            </div>

            {/* Modal PDF Viewer Body */}
            <div className="flex-1 bg-neutral-900 relative">
              <iframe
                src={previewDoc.url}
                className="w-full h-full border-0"
                title={`Văn bản gốc: ${previewDoc.title}`}
              />
            </div>
          </div>
        </div>
      )}
    </aside>
  );
}
