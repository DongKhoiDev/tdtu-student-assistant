import React, { useRef, useEffect } from 'react';
import { ArrowUp, Sparkles } from 'lucide-react';
import { cn } from '../utils';

interface ChatInputProps {
  input: string;
  setInput: (value: string) => void;
  onSend: () => void;
  isGenerating: boolean;
  activeConfigLabel: string;
}

export function ChatInput({ 
  input, 
  setInput, 
  onSend, 
  isGenerating,
  activeConfigLabel 
}: ChatInputProps) {
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 180)}px`;
    }
  }, [input]);

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      onSend();
    }
  };

  return (
    <div className="relative w-full">
      <div className="bg-panel shadow-md border border-border-subtle rounded-2xl p-2.5 flex flex-col gap-2 transition-all focus-within:shadow-lg focus-within:border-accent-primary/40">
        <textarea
          ref={textareaRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Hỏi trợ lý quy chế TDTU (học bổng, cảnh báo học vụ, bảo lưu, chứng chỉ...)"
          className="w-full p-2 text-sm bg-transparent border-none outline-none resize-none placeholder:text-content-tertiary text-content-primary leading-relaxed"
          rows={1}
        />
        
        <div className="flex items-center justify-between px-2 pt-1 border-t border-border-subtle/40">
          <div className="flex items-center gap-2 text-[11px] text-content-tertiary">
            <Sparkles className="w-3.5 h-3.5 text-accent-primary" />
            <span className="hidden sm:inline">Chế độ đang dùng:</span>
            <span className="font-semibold text-content-secondary bg-canvas px-2 py-0.5 rounded border border-border-subtle text-[10px]">
              {activeConfigLabel}
            </span>
          </div>
          
          <button
            onClick={onSend}
            disabled={!input.trim() || isGenerating}
            className={cn(
              "p-2 rounded-xl transition-all duration-200 flex items-center justify-center cursor-pointer",
              input.trim() && !isGenerating
                ? "bg-accent-primary hover:bg-accent-hover text-white shadow-sm"
                : "bg-black/5 dark:bg-white/5 text-content-tertiary cursor-not-allowed"
            )}
            title="Gửi câu hỏi (Enter)"
          >
            <ArrowUp className="w-4 h-4" />
          </button>
        </div>
      </div>
      <p className="text-[10px] text-center text-content-tertiary mt-2">
        Thông tin trích dẫn từ văn bản quy chế chính thức của Trường Đại học Tôn Đức Thắng.
      </p>
    </div>
  );
}
