import React from 'react';
import { 
  PenSquare, 
  MessageSquare, 
  Moon, 
  Sun, 
  PanelLeftClose, 
  GraduationCap, 
  BookOpen, 
  Cpu, 
  Trash2 
} from 'lucide-react';
import { cn } from '../utils';
import { ChatSession } from '../types';
import { BackendSetting, getApiBaseUrl } from '../api';

interface SidebarProps {
  isOpen: boolean;
  toggleSidebar: () => void;
  isDark: boolean;
  toggleTheme: () => void;
  sessions: ChatSession[];
  currentSessionId: string | null;
  onSelectSession: (id: string) => void;
  onNewChat: () => void;
  onDeleteSession: (id: string, e: React.MouseEvent) => void;
  serverOnline: boolean;
  totalChunks: number;
  modelLabel?: string;
  backend: BackendSetting;
  onChangeBackend: (next: BackendSetting) => void;
}

export function Sidebar({ 
  isOpen, 
  toggleSidebar, 
  isDark, 
  toggleTheme,
  sessions,
  currentSessionId,
  onSelectSession,
  onNewChat,
  onDeleteSession,
  serverOnline,
  totalChunks,
  modelLabel = 'Qwen2.5-7B',
  backend,
  onChangeBackend,
}: SidebarProps) {
  const isCloud = backend.mode === 'cloud';
  const [draftUrl, setDraftUrl] = React.useState(backend.cloudUrl);
  const [urlError, setUrlError] = React.useState('');
  React.useEffect(() => setDraftUrl(backend.cloudUrl), [backend.cloudUrl]);

  const applyCloudUrl = () => {
    const url = draftUrl.trim();
    if (!/^https?:\/\/\S+$/.test(url)) {
      setUrlError('Nhập địa chỉ bắt đầu bằng https://');
      return;
    }
    setUrlError('');
    onChangeBackend({ mode: 'cloud', cloudUrl: url });
  };

  return (
    <aside
      className={cn(
        "flex flex-col bg-sidebar border-r border-border-subtle h-screen transition-all duration-300 ease-in-out shrink-0 relative select-none",
        isOpen ? "w-64" : "w-0 overflow-hidden border-r-0"
      )}
    >
      <div className="p-4 flex-1 flex flex-col h-full overflow-hidden w-64">
        {/* Header / Brand */}
        <div className="flex items-center justify-between gap-2 mb-6 mt-1">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 bg-accent-primary rounded-lg flex items-center justify-center text-white shadow-sm font-bold">
              <GraduationCap className="w-5 h-5" />
            </div>
            <div>
              <span className="font-semibold text-sm tracking-tight text-content-primary block leading-tight">
                TDTU Assistant
              </span>
              <span className="text-[10px] text-content-tertiary block leading-tight">
                Quy chế & Học vụ
              </span>
            </div>
          </div>
          
          <div className="flex items-center gap-1">
            <button
              onClick={toggleTheme}
              className="p-1.5 rounded-lg text-content-tertiary hover:text-content-primary hover:bg-black/5 dark:hover:bg-white/5 transition-colors cursor-pointer"
              title={isDark ? "Chuyển sang chế độ sáng" : "Chuyển sang chế độ tối"}
              aria-label={isDark ? "Chuyển sang chế độ sáng" : "Chuyển sang chế độ tối"}
            >
              {isDark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>
            <button
              onClick={toggleSidebar}
              className="p-1.5 rounded-lg text-content-tertiary hover:text-content-primary hover:bg-black/5 dark:hover:bg-white/5 transition-colors cursor-pointer"
              title="Thu gọn menu"
              aria-label="Thu gọn menu"
            >
              <PanelLeftClose className="w-4 h-4" />
            </button>
          </div>
        </div>
        
        {/* New Chat Button */}
        <button 
          onClick={onNewChat}
          className="w-full border border-border-subtle rounded-xl py-2 px-4 text-xs font-medium bg-panel flex items-center justify-center gap-2 mb-4 hover:border-accent-primary/60 hover:bg-black/5 dark:hover:bg-white/5 transition-all shadow-sm group text-content-primary cursor-pointer"
        >
          <PenSquare className="w-3.5 h-3.5 text-accent-primary group-hover:scale-110 transition-transform" />
          <span>Đoạn chat mới</span>
        </button>

        {/* System Stats Mini Card */}
        <div 
          className="bg-canvas border border-border-subtle rounded-xl p-2.5 mb-4 text-[11px] space-y-1.5"
          title={`Backend: ${getApiBaseUrl()}`}
        >
          <div className="grid grid-cols-2 gap-1 p-0.5 bg-black/5 dark:bg-white/5 rounded-lg" role="group" aria-label="Chọn nơi chạy backend">
            {(['local', 'cloud'] as const).map((mode) => (
              <button
                key={mode}
                onClick={() => (mode === 'local' ? onChangeBackend({ ...backend, mode: 'local' }) : backend.cloudUrl ? onChangeBackend({ ...backend, mode: 'cloud' }) : setUrlError('Dán địa chỉ Colab rồi bấm Dùng'))}
                aria-pressed={backend.mode === mode}
                className={cn(
                  "py-1 rounded-md text-[11px] font-medium transition-colors cursor-pointer",
                  backend.mode === mode ? "bg-panel text-content-primary shadow-xs" : "text-content-tertiary hover:text-content-primary"
                )}
              >
                {mode === 'local' ? 'Máy này' : 'Colab'}
              </button>
            ))}
          </div>
          {(isCloud || urlError) && (
          <div className="flex gap-1">
            <input
              value={draftUrl}
              onChange={(e) => { setDraftUrl(e.target.value); setUrlError(''); }}
              onKeyDown={(e) => e.key === 'Enter' && applyCloudUrl()}
              placeholder="https://….trycloudflare.com"
              aria-label="Địa chỉ backend trên Colab"
              className="flex-1 min-w-0 bg-panel border border-border-subtle rounded-md px-1.5 py-1 text-[10px] font-mono text-content-primary outline-none focus:border-accent-primary/60"
            />
            <button onClick={applyCloudUrl} className="px-2 rounded-md border border-border-subtle text-[10px] text-content-secondary hover:text-content-primary cursor-pointer">
              Dùng
            </button>
          </div>
          )}
          {urlError && <p className="text-[10px] text-rose-500">{urlError}</p>}
          <div className="flex items-center justify-between text-content-secondary">
            <span className="flex items-center gap-1.5 font-medium">
              <span className={cn(
                "w-2 h-2 rounded-full",
                serverOnline ? "bg-emerald-500 animate-pulse shadow-xs" : "bg-rose-500"
              )} />
              {isCloud ? 'Colab GPU' : 'Máy này'}
            </span>
            <span className={cn(
              "font-mono text-[10px]",
              serverOnline ? "text-emerald-600 dark:text-emerald-400 font-semibold" : "text-rose-500"
            )}>
              {serverOnline ? 'Đang kết nối' : 'Mất kết nối'}
            </span>
          </div>
          <div className="flex items-center justify-between text-content-tertiary text-[10px]">
            <span className="flex items-center gap-1">
              <BookOpen className="w-3 h-3 text-accent-primary" />
              {totalChunks} đoạn quy chế
            </span>
            <span className="flex items-center gap-1">
              <Cpu className="w-3 h-3 text-accent-primary" />
              {modelLabel}
            </span>
          </div>
        </div>

        {/* Chat History Sessions */}
        <div className="flex-1 overflow-y-auto min-h-0 space-y-3 pr-1">
          <div>
            <h3 className="text-[10px] font-bold text-content-tertiary uppercase tracking-wider mb-1.5 px-2">
              Lịch sử hội thoại
            </h3>
            
            {sessions.length === 0 ? (
              <p className="text-xs text-content-tertiary px-2 py-3 italic">
                Chưa có lịch sử câu hỏi nào
              </p>
            ) : (
              <div className="space-y-1">
                {sessions.map((sess) => {
                  const isActive = sess.id === currentSessionId;
                  return (
                    <div
                      key={sess.id}
                      onClick={() => onSelectSession(sess.id)}
                      className={cn(
                        "group text-xs px-2.5 py-2 rounded-lg font-medium cursor-pointer flex items-center justify-between transition-colors border",
                        isActive 
                          ? "bg-panel text-content-primary border-border-subtle shadow-sm" 
                          : "text-content-secondary border-transparent hover:bg-panel/40 hover:text-content-primary"
                      )}
                    >
                      <div className="flex items-center gap-2 truncate">
                        <MessageSquare className="w-3 h-3 shrink-0 opacity-60" />
                        <span className="truncate">{sess.title}</span>
                      </div>

                      <button
                        onClick={(e) => onDeleteSession(sess.id, e)}
                        className="opacity-0 group-hover:opacity-100 p-1 hover:text-red-500 rounded transition-opacity"
                        title="Xoá đoạn chat"
                      >
                        <Trash2 className="w-3 h-3" />
                      </button>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        {/* Bottom Profile / Graduation Note */}
        <div className="pt-3 border-t border-border-subtle mt-2 flex items-center gap-3">
          <div className="w-7 h-7 rounded-full bg-accent-primary/20 text-accent-primary flex items-center justify-center font-bold text-xs shrink-0">
            SV
          </div>
          <div className="flex-1 overflow-hidden">
            <p className="text-xs font-semibold truncate text-content-primary">Sinh viên TDTU</p>
            <p className="text-[10px] text-content-tertiary truncate">Đồ án tốt nghiệp 2026</p>
          </div>
        </div>
      </div>
    </aside>
  );
}
