import React, { useRef, useEffect } from 'react';
import { ArrowUp, Square } from 'lucide-react';
import { cn } from '../utils';
import { ModelPicker } from './ModelPicker';
import { ConfigOption, ConfigType } from '../types';

interface ChatInputProps {
  input: string;
  setInput: (value: string) => void;
  onSend: () => void;
  onStop?: () => void;
  isGenerating: boolean;
  configOptions: ConfigOption[];
  config: ConfigType;
  setConfig: (id: ConfigType) => void;
  topK: number;
  setTopK: (k: number) => void;
}

export function ChatInput({
  input,
  setInput,
  onSend,
  onStop,
  isGenerating,
  configOptions,
  config,
  setConfig,
  topK,
  setTopK,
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

        <div className="flex items-center justify-end gap-1 px-1">
          <ModelPicker options={configOptions} value={config} onChange={setConfig} topK={topK} setTopK={setTopK} />
          {isGenerating && onStop ? (
            <button
              type="button"
              onClick={onStop}
              className="p-2 rounded-xl transition-all duration-200 flex items-center justify-center cursor-pointer bg-rose-600 hover:bg-rose-700 text-white shadow-sm"
              title="Dừng sinh câu trả lời"
              aria-label="Dừng sinh câu trả lời"
            >
              <Square className="w-3.5 h-3.5 fill-current" />
            </button>
          ) : (
            <button
              type="button"
              onClick={onSend}
              disabled={!input.trim() || isGenerating}
              className={cn(
                "p-2 rounded-xl transition-all duration-200 flex items-center justify-center cursor-pointer",
                input.trim() && !isGenerating
                  ? "bg-accent-primary hover:bg-accent-hover text-white shadow-sm"
                  : "bg-black/5 dark:bg-white/5 text-content-tertiary cursor-not-allowed"
              )}
              title="Gửi câu hỏi (Enter)"
              aria-label="Gửi câu hỏi"
            >
              <ArrowUp className="w-4 h-4" />
            </button>
          )}
        </div>
      </div>
      <p className="text-[10px] text-center text-content-tertiary mt-2">
        Câu trả lời có thể sai. Hãy đối chiếu với văn bản quy chế được trích dẫn.
      </p>
    </div>
  );
}
