import React, { useState, useEffect, useRef } from 'react';
import { 
  PanelLeftOpen, 
  RotateCw, 
  FileText, 
  Copy, 
  Check, 
  ExternalLink, 
  Layers, 
  Settings2, 
  ChevronDown,
  ScanSearch,
  AlertTriangle
} from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import 'katex/dist/katex.min.css';
import { Sidebar } from './components/Sidebar';
import { StepTrace } from './components/StepTrace';
import { ChatInput } from './components/ChatInput';
import { ArtifactPanel } from './components/ArtifactPanel';
import { Message, ChatSession, ConfigType, ConfigOption, Understood } from './types';
import { askQuestion, askQuestionStream, checkHealth, getBackendSetting, setBackendSetting, BackendSetting } from './api';
import { cn } from './utils';

// Cùng công tắc với các mức L0/L5/L7 trong src/evaluation/run_eval.py (không phụ thuộc configs/config.yaml)
const BASE_OPTIONS = { hybrid: true, rerank: true, rule_engine: true, guard: true, grader: false, reflection: false, topic_rules: false };
const PROPOSED_OPTIONS = { ...BASE_OPTIONS, grader: true, topic_rules: true, reflection: true };
const OFF_OPTIONS = { hybrid: false, rerank: false, rule_engine: false, guard: false, grader: false, reflection: false, topic_rules: false };

const CONFIG_OPTIONS: ConfigOption[] = [
  { id: 'L7-ft', label: 'Hệ thống đề xuất · tinh chỉnh', useRag: true, useFinetuned: true, options: PROPOSED_OPTIONS, badge: 'L7-ft', desc: 'Truy xuất lai, xếp hạng lại, mô-đun luật, đánh giá truy xuất, tự kiểm chứng; mô hình tinh chỉnh RAFT' },
  { id: 'L7', label: 'Hệ thống đề xuất · mô hình nền', useRag: true, useFinetuned: false, options: PROPOSED_OPTIONS, badge: 'L7', desc: 'Cùng các bước như trên, dùng Qwen2.5-7B gốc' },
  { id: 'L5-ft', label: 'Bản rút gọn · tinh chỉnh', useRag: true, useFinetuned: true, options: BASE_OPTIONS, badge: 'L5-ft', desc: 'Bỏ đánh giá truy xuất và tự kiểm chứng: ít lượt gọi mô hình, chạy nhanh hơn' },
  { id: 'L0', label: 'Chỉ mô hình ngôn ngữ', useRag: false, useFinetuned: false, options: OFF_OPTIONS, badge: 'L0', desc: 'Qwen2.5-7B trả lời không truy xuất, dùng để đối chứng' },
];

const configBadge = (id?: string) => CONFIG_OPTIONS.find((c) => c.id === id)?.badge ?? id ?? '';

const newId = () => (typeof crypto !== 'undefined' && 'randomUUID' in crypto ? crypto.randomUUID() : `${Date.now()}-${Math.random().toString(36).slice(2)}`);

const SAMPLE_PROMPTS = [
  { 
    title: "Xét Học bổng Khuyến khích học tập", 
    desc: "Điều kiện điểm học tập và rèn luyện để đạt học bổng Khá, Giỏi, Xuất sắc.",
    prompt: "Điều kiện để nhận học bổng khuyến khích học tập loại Khá, Giỏi, Xuất sắc là gì?" 
  },
  { 
    title: "Cảnh báo học vụ & Buộc thôi học", 
    desc: "Quy định số lần cảnh báo học vụ và điều kiện bị buộc thôi học.",
    prompt: "Điều kiện bị cảnh báo học vụ và khi nào thì sinh viên bị buộc thôi học tại TDTU?" 
  },
  { 
    title: "Bảo lưu kết quả học tập", 
    desc: "Thời gian tối đa được phép nghỉ học tạm thời và các thủ tục cần thiết.",
    prompt: "Sinh viên có thể xin bảo lưu học tập trong bao lâu và cần những thủ tục gì?" 
  },
  { 
    title: "Hạ một bậc tốt nghiệp", 
    desc: "Các trường hợp sinh viên bị hạ bậc xếp loại tốt nghiệp khi ra trường.",
    prompt: "Quy định về việc hạ một bậc xếp loại tốt nghiệp của sinh viên TDTU như thế nào?" 
  }
];

// Nhãn nội bộ mô-đun luật chèn vào ngữ cảnh (src/rules/rule_guard.py). Backend chỉ bỏ dạng có ngoặc vuông;
// mô hình đôi khi chép lại không ngoặc hoặc in đậm, nên ẩn thêm ở tầng hiển thị (không đổi câu trả lời gốc).
const INTERNAL_LABEL = String.raw`\*{0,2}\[?[ \t]*THAM SỐ CHƯA CHẮC CHẮN[ \t]*\]?\*{0,2}`;
const LABEL_AS_VALUE = new RegExp(String.raw`${INTERNAL_LABEL}[ \t]*:?\*{0,2}[ \t]*(?=\n|$)`, 'giu');
const LABEL_PREFIX = new RegExp(String.raw`${INTERNAL_LABEL}[ \t]*:?\*{0,2}[ \t]*`, 'giu');

function hideInternalLabels(content: string): string {
  if (!content) return '';
  return content.replace(LABEL_AS_VALUE, 'chưa rõ').replace(LABEL_PREFIX, '');
}

function formatMathDelimiters(content: string): string {
  if (!content) return '';
  return content
    // Convert \[ ... \] to \n\n$$\n...\n$$\n\n
    .replace(/\\\[([\s\S]*?)\\\]/g, (_, math) => `\n\n$$\n${math.trim()}\n$$\n\n`)
    // Convert \( ... \) to $ ... $
    .replace(/\\\(([\s\S]*?)\\\)/g, (_, math) => `$${math.trim()}$`)
    // Convert standalone bracketed LaTeX expressions like [ \frac... ] or [ \boxed... ] to $$ ... $$
    .replace(/(?:^|\n)\s*\[\s*(\\?(?:frac|sum|boxed|approx|times|[a-zA-Z0-9_]+\s*=)[^\]\n]+)\s*\]\s*(?:\n|$)/g, 
      (_, math) => `\n\n$$\n${math.trim()}\n$$\n\n`
    )
    // Ensure all $$ ... $$ block expressions have clean double newlines before and after,
    // keeping the line's indentation so a formula inside a list item does not break the list
    .replace(/(\n[ \t]*)?\$\$([\s\S]*?)\$\$/g, (_, lead: string | undefined, math: string) => {
      const indent = lead ? lead.slice(1) : '';
      const body = math.trim().split('\n').map((l) => indent + l.trim()).join('\n');
      return `\n\n${indent}$$\n${body}\n${indent}$$\n\n`;
    });
}

function UnderstoodBox({ understood }: { understood: Understood }) {
  const doubts = [...understood.missing, ...understood.ambiguous];
  const Icon = understood.confident ? ScanSearch : AlertTriangle;
  return (
    <div
      className={cn(
        "mb-3 rounded-xl border px-3 py-2 text-xs leading-relaxed",
        understood.confident
          ? "border-border-subtle bg-panel text-content-secondary"
          : "border-warn-border bg-warn-bg text-warn-text"
      )}
    >
      <div className="flex items-start gap-2">
        <Icon className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        <div className="min-w-0">
          <span className="font-semibold">Hệ thống hiểu</span>
          <span className="text-content-tertiary"> · {understood.topic}</span>
          {understood.items.length > 0 && (
            <div className="mt-0.5 flex flex-wrap gap-x-3 gap-y-0.5">
              {understood.items.map((item) => (
                <span key={item.label}>
                  {item.label}: <span className="font-medium text-content-primary">{item.value}</span>
                </span>
              ))}
            </div>
          )}
          {!understood.confident && doubts.length > 0 && (
            <div className="mt-1">
              Chưa chắc chắn: {doubts.join('; ')}. Kết luận bên dưới chỉ là tạm tính, em bổ sung thông tin để có kết quả chính xác.
            </div>
          )}
          {understood.confident && (
            <div className="mt-0.5 text-content-tertiary">Nếu hệ thống hiểu sai, em hỏi lại kèm số liệu cụ thể.</div>
          )}
        </div>
      </div>
    </div>
  );
}

export default function App() {
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);
  const [isDark, setIsDark] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [isGenerating, setIsGenerating] = useState(false);
  const [isArtifactOpen, setIsArtifactOpen] = useState(false);
  const [activeMessage, setActiveMessage] = useState<Message | null>(null);
  const [config, setConfig] = useState<ConfigType>('L7-ft');
  const [topK, setTopK] = useState(5);
  const [temperature, setTemperature] = useState(0.3);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  
  // Health & Server stats
  const [serverOnline, setServerOnline] = useState(false);
  const [backend, setBackend] = useState<BackendSetting>(getBackendSetting);
  const changeBackend = (next: BackendSetting) => {
    setBackendSetting(next);
    setBackend(next);
  };
  const [totalChunks, setTotalChunks] = useState(621);
  
  // Sessions
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [currentSessionId, setCurrentSessionId] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Check backend health periodically
  useEffect(() => {
    const ping = async () => {
      const data = await checkHealth();
      if (data && data.status === 'ok') {
        setServerOnline(true);
        if (data.total_chunks) setTotalChunks(data.total_chunks);
      } else {
        setServerOnline(false);
      }
    };
    setServerOnline(false);
    ping();
    const interval = setInterval(ping, 10000);
    return () => clearInterval(interval);
  }, [backend]);

  // Dark mode effect
  useEffect(() => {
    if (isDark) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [isDark]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isGenerating]);

  // Load active config details
  const activeConfig = CONFIG_OPTIONS.find((c) => c.id === config) || CONFIG_OPTIONS[0];

  const handleSendPrompt = (promptText: string) => {
    setInput(promptText);
    setTimeout(() => {
      executeSend(promptText);
    }, 50);
  };

  const executeSend = async (userQuery: string) => {
    const query = userQuery.trim();
    if (!query || isGenerating) return;

    const userMessage: Message = {
      id: newId(),
      role: 'user',
      content: query,
    };

    const assistantMsgId = newId();
    // Tạo id phiên ở đây: bộ cập nhật state có thể bị React gọi hai lần, tạo id bên trong sẽ ra hai phiên trùng khóa
    const sessionId = currentSessionId ?? newId();
    const initialAssistantMsg: Message = {
      id: assistantMsgId,
      role: 'assistant',
      content: '',
      sources: [],
      config: activeConfig.id,
      processing_time_ms: 0,
      hasArtifact: false,
      steps: [],
    };

    // Lấy lịch sử hội thoại 3 lượt gần nhất (tối đa 6 tin nhắn user/assistant hợp lệ)
    const chatHistory = messages
      .filter((m) => (m.role === 'user' || m.role === 'assistant') && m.content.trim() && !m.content.startsWith('⚠️'))
      .slice(-6)
      .map((m) => ({ role: m.role, content: m.content }));

    const newMessages = [...messages, userMessage, initialAssistantMsg];
    setMessages(newMessages);
    setInput('');
    setIsGenerating(true);

    try {
      await askQuestionStream(
        {
          question: query,
          use_rag: activeConfig.useRag,
          use_finetuned: activeConfig.useFinetuned,
          top_k: topK,
          temperature: temperature,
          history: chatHistory,
          options: activeConfig.options,
        },
        {
          onStep: (step) => {
            setMessages((prev) =>
              prev.map((m) => {
                if (m.id !== assistantMsgId) return m;
                const steps = [...(m.steps ?? [])];
                const i = steps.findIndex((x) => x.id === step.id);
                const next = { id: step.id, label: step.label, detail: step.detail, ms: step.ms, status: step.status === 'start' ? 'running' as const : 'done' as const };
                if (i >= 0) steps[i] = next; else steps.push(next);
                return { ...m, steps };
              })
            );
          },
          onMeta: (meta) => {
            setMessages((prev) =>
              prev.map((m) =>
                m.id === assistantMsgId
                  ? {
                      ...m,
                      sources: meta.sources,
                      understood: meta.understood,
                      hasArtifact: meta.sources && meta.sources.length > 0,
                    }
                  : m
              )
            );
          },
          onDelta: (delta) => {
            setMessages((prev) =>
              prev.map((m) =>
                m.id === assistantMsgId
                  ? { ...m, content: m.content + delta }
                  : m
              )
            );
          },
          onReplace: (content) => {
            setMessages((prev) =>
              prev.map((m) =>
                m.id === assistantMsgId ? { ...m, content } : m
              )
            );
          },
          onDone: (done) => {
            setMessages((prev) => {
              const updated = prev.map((m) =>
                m.id === assistantMsgId
                  ? { ...m, processing_time_ms: done.processing_time_ms }
                  : m
              );
              const finishedMsg = updated.find((m) => m.id === assistantMsgId);
              if (finishedMsg) {
                setActiveMessage(finishedMsg);
                if (finishedMsg.hasArtifact) {
                  setIsArtifactOpen(true);
                }
              }

              // Cập nhật hoặc tạo phiên (gọi hai lần vẫn chỉ ra một phiên)
              setSessions((sPrev) =>
                sPrev.some((s) => s.id === sessionId)
                  ? sPrev.map((s) => (s.id === sessionId ? { ...s, messages: updated } : s))
                  : [{ id: sessionId, title: query.slice(0, 32) + (query.length > 32 ? '...' : ''), date: 'Hôm nay', messages: updated }, ...sPrev]
              );
              setCurrentSessionId(sessionId);
              return updated;
            });
          },
          onError: (error) => {
            setMessages((prev) =>
              prev.map((m) =>
                m.id === assistantMsgId
                  ? { ...m, content: `⚠️ Lỗi xử lý: ${error}` }
                  : m
              )
            );
          },
        }
      );
    } catch (err: any) {
      setMessages((prev) =>
        prev.map((m) =>
          m.id === assistantMsgId
            ? {
                ...m,
                content: `⚠️ **Lỗi kết nối API:** Không thể liên hệ với backend đang chọn (xem mục Backend ở thanh bên). Chi tiết: ${err?.message || err}`,
              }
            : m
        )
      );
    } finally {
      setIsGenerating(false);
    }
  };

  const handleNewChat = () => {
    setMessages([]);
    setCurrentSessionId(null);
    setActiveMessage(null);
    setIsArtifactOpen(false);
  };

  const handleSelectSession = (id: string) => {
    const s = sessions.find((item) => item.id === id);
    if (s) {
      setCurrentSessionId(s.id);
      setMessages(s.messages);
      const lastWithSources = [...s.messages].reverse().find((m) => m.hasArtifact);
      if (lastWithSources) {
        setActiveMessage(lastWithSources);
      }
    }
  };

  const handleDeleteSession = (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    setSessions((prev) => prev.filter((s) => s.id !== id));
    if (currentSessionId === id) {
      handleNewChat();
    }
  };

  const handleCopyContent = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  return (
    <div className="flex h-screen bg-canvas overflow-hidden selection:bg-accent-primary/20 text-content-primary">
      {/* Left Sidebar */}
      <Sidebar 
        isOpen={isSidebarOpen} 
        toggleSidebar={() => setIsSidebarOpen(!isSidebarOpen)} 
        isDark={isDark}
        toggleTheme={() => setIsDark(!isDark)}
        sessions={sessions}
        currentSessionId={currentSessionId}
        onSelectSession={handleSelectSession}
        onNewChat={handleNewChat}
        onDeleteSession={handleDeleteSession}
        serverOnline={serverOnline}
        totalChunks={totalChunks}
        backend={backend}
        onChangeBackend={changeBackend}
      />

      {/* Main Chat View */}
      <main className="flex-1 flex flex-col min-w-0 relative transition-all">
        {/* Sticky Header */}
        <header className="h-14 border-b border-border-subtle flex items-center justify-between px-6 bg-canvas/80 backdrop-blur-sm sticky top-0 z-10 shrink-0">
          <div className="flex items-center gap-3">
            {!isSidebarOpen && (
              <button 
                onClick={() => setIsSidebarOpen(true)}
                className="p-1.5 -ml-2 rounded-lg text-content-tertiary hover:text-content-primary hover:bg-black/5 dark:hover:bg-white/5 transition-colors cursor-pointer"
                title="Mở menu"
              >
                <PanelLeftOpen className="w-5 h-5" />
              </button>
            )}

            {/* Config Selector Dropdown */}
            <div className="relative">
              <button 
                onClick={() => setIsSettingsOpen(!isSettingsOpen)}
                className="flex items-center gap-2 text-xs font-semibold px-3 py-1.5 bg-panel border border-border-subtle rounded-xl hover:border-accent-primary/60 transition-colors shadow-2xs cursor-pointer"
              >
                <span className="w-2 h-2 rounded-full bg-accent-primary" />
                <span>{activeConfig.label}</span>
                <ChevronDown className="w-3.5 h-3.5 opacity-60" />
              </button>

              {isSettingsOpen && (
                <div className="absolute top-10 left-0 w-80 bg-panel border border-border-subtle rounded-2xl shadow-xl p-3 z-30 space-y-3 animate-in fade-in slide-in-from-top-2">
                  <p className="text-[10px] font-bold text-content-tertiary uppercase tracking-wider px-1">
                    Chọn cấu hình (theo nghiên cứu cắt bỏ)
                  </p>
                  <div className="space-y-1.5">
                    {CONFIG_OPTIONS.map((opt) => (
                      <div
                        key={opt.id}
                        onClick={() => {
                          setConfig(opt.id);
                          setIsSettingsOpen(false);
                        }}
                        className={cn(
                          "p-2.5 rounded-xl cursor-pointer transition-all border text-left",
                          config === opt.id 
                            ? "bg-accent-primary/10 border-accent-primary/40 text-content-primary" 
                            : "border-transparent hover:bg-canvas text-content-secondary"
                        )}
                      >
                        <div className="flex items-center justify-between mb-0.5">
                          <span className="text-xs font-bold">{opt.label}</span>
                          <span className="text-[9px] font-mono px-1.5 py-0.2 bg-panel border border-border-subtle rounded text-content-tertiary">
                            {opt.badge}
                          </span>
                        </div>
                        <p className="text-[10px] text-content-tertiary">{opt.desc}</p>
                      </div>
                    ))}
                  </div>

                  <div className="pt-2.5 border-t border-border-subtle/60 space-y-2 px-1">
                    <div className="flex items-center justify-between text-xs text-content-secondary font-medium">
                      <span>Số đoạn truy xuất (top-k):</span>
                      <span className="font-bold text-accent-primary font-mono text-sm bg-accent-primary/10 px-2 py-0.5 rounded-md">
                        {topK}
                      </span>
                    </div>
                    <input 
                      type="range"
                      min={1}
                      max={15}
                      value={topK}
                      onChange={(e) => setTopK(Number(e.target.value))}
                      className="w-full accent-accent-primary cursor-pointer h-1.5 bg-canvas rounded-lg"
                    />
                    <div className="flex justify-between text-[10px] text-content-tertiary">
                      <span>1</span>
                      <span className="font-semibold text-accent-primary">5 (như khi đánh giá)</span>
                      <span>10</span>
                      <span>15</span>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Right Header Actions */}
          <div className="flex items-center gap-2">
            {activeMessage?.sources && activeMessage.sources.length > 0 && (
              <button 
                onClick={() => setIsArtifactOpen(!isArtifactOpen)}
                className={cn(
                  "flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold border transition-all cursor-pointer",
                  isArtifactOpen
                    ? "bg-accent-primary text-white border-accent-primary"
                    : "bg-panel text-content-primary border-border-subtle hover:border-accent-primary/50"
                )}
                title="Bật/tắt bảng trích dẫn"
              >
                <Layers className="w-3.5 h-3.5" />
                <span>Nguồn ({activeMessage.sources.length})</span>
              </button>
            )}

            <button 
              onClick={handleNewChat}
              className="p-2 rounded-xl text-content-tertiary hover:text-content-primary hover:bg-black/5 dark:hover:bg-white/5 transition-colors cursor-pointer"
              title="Làm mới cuộc trò chuyện"
            >
              <RotateCw className="w-4 h-4" />
            </button>
          </div>
        </header>

        {/* Chat Scrolling Area */}
        <div className="flex-1 overflow-y-auto">
          {messages.length === 0 ? (
            /* Welcome / Zero State */
            <div className="h-full flex flex-col items-center justify-start p-8 overflow-hidden">
              <div className="max-w-xl w-full text-center mt-12 animate-in fade-in slide-in-from-bottom-3 duration-500">
                <div className="w-12 h-12 rounded-2xl bg-accent-primary/10 text-accent-primary flex items-center justify-center mx-auto mb-4 font-serif text-xl font-bold shadow-2xs">
                  🎓
                </div>
                <h1 className="font-serif text-3xl sm:text-4xl mb-3 text-content-primary tracking-tight">
                  Xin chào, Sinh viên TDTU.
                </h1>
                <p className="text-content-secondary mb-8 text-sm leading-relaxed max-w-md mx-auto">
                  Tôi là trợ lý AI chuyên trách giải đáp quy chế đào tạo, học bổng, điểm rèn luyện và thủ tục học vụ chính thức.
                </p>
              
                {/* 4 Suggestion Cards */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-left">
                  {SAMPLE_PROMPTS.map((card, i) => (
                    <button 
                      key={i}
                      onClick={() => handleSendPrompt(card.prompt)}
                      className="p-3.5 bg-panel border border-border-subtle rounded-xl hover:border-accent-primary/70 hover:shadow-md cursor-pointer transition-all group"
                    >
                      <p className="text-xs font-semibold mb-1 text-content-primary group-hover:text-accent-primary transition-colors">
                        {card.title}
                      </p>
                      <p className="text-[11px] text-content-tertiary line-clamp-2 leading-normal">
                        {card.desc}
                      </p>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            /* Chat Messages Stream */
            <div className="max-w-3xl mx-auto w-full py-8 px-4 sm:px-6 flex flex-col space-y-7 pb-36">
              {messages.map((msg) => (
                <div 
                  key={msg.id} 
                  className={cn(
                    "flex w-full animate-in slide-in-from-bottom-2 fade-in duration-300", 
                    msg.role === 'user' ? "justify-end" : "justify-start"
                  )}
                >
                  <div className={cn(
                    "rounded-2xl px-5 py-4",
                    msg.role === 'user' 
                      ? "max-w-[85%] bg-panel border border-border-subtle text-content-primary shadow-xs"
                      : "max-w-full w-full bg-transparent text-content-primary"
                  )}>
                    {msg.role === 'assistant' && (
                      <div className="flex items-center justify-between mb-3">
                        <div className="flex items-center gap-2.5">
                          <div className="w-6 h-6 rounded-lg bg-accent-primary flex items-center justify-center text-white font-serif text-xs font-bold shadow-2xs">
                            AI
                          </div>
                          <span className="font-semibold text-xs tracking-tight text-content-primary">
                            TDTU Student Assistant
                          </span>
                          {msg.config && (
                            <span className="text-[9px] font-mono px-1.5 py-0.2 rounded bg-panel border border-border-subtle text-content-tertiary">
                              {configBadge(msg.config)}
                            </span>
                          )}
                        </div>

                        {Boolean(msg.processing_time_ms && msg.processing_time_ms > 0) && (
                          <span className="text-[10px] text-content-tertiary font-mono">
                            {msg.processing_time_ms} ms
                          </span>
                        )}
                      </div>
                    )}
                    
                    {/* Hệ thống hiểu: tham số Rule Engine trích từ câu hỏi */}
                    {msg.role === 'assistant' && msg.understood && (
                      <UnderstoodBox understood={msg.understood} />
                    )}

                    {msg.role === 'assistant' && msg.steps && msg.steps.length > 0 && (
                      <StepTrace
                        steps={msg.steps}
                        running={isGenerating && msg.id === messages[messages.length - 1]?.id}
                      />
                    )}

                    {/* Markdown Body or Streaming State */}
                    {msg.role === 'assistant' && !msg.content && isGenerating ? (
                      <div className="flex items-center gap-2 py-2 text-content-tertiary text-xs">
                        <span className="w-2 h-2 rounded-full bg-accent-primary animate-ping" />
                        <span className="italic">Đang tra cứu quy chế...</span>
                      </div>
                    ) : (
                      <div className={cn(
                        "prose prose-sm md:prose-base dark:prose-invert max-w-none text-content-primary", 
                        "prose-p:leading-relaxed prose-pre:bg-black/5 dark:prose-pre:bg-white/5 prose-pre:text-content-primary prose-a:text-accent-primary"
                      )}>
                        <ReactMarkdown 
                          remarkPlugins={[remarkGfm, remarkMath]}
                          rehypePlugins={[rehypeKatex]}
                        >
                          {formatMathDelimiters(hideInternalLabels(msg.content))}
                        </ReactMarkdown>
                        {isGenerating && msg.role === 'assistant' && msg.id === messages[messages.length - 1]?.id && (
                          <span className="inline-block w-1.5 h-4 ml-0.5 align-middle bg-accent-primary animate-pulse" />
                        )}
                      </div>
                    )}

                    {/* Citation Clickable Banner */}
                    {msg.hasArtifact && msg.sources && msg.sources.length > 0 && (
                      <div 
                        onClick={() => {
                          setActiveMessage(msg);
                          setIsArtifactOpen(true);
                        }}
                        className="mt-4 flex items-center gap-3 w-full max-w-md bg-panel border border-border-subtle hover:border-accent-primary/50 rounded-xl p-3 transition-all shadow-2xs group cursor-pointer"
                      >
                        <div className="w-9 h-9 rounded-lg bg-accent-primary/10 flex items-center justify-center text-accent-primary group-hover:bg-accent-primary group-hover:text-white transition-colors shrink-0">
                          <FileText className="w-4 h-4" />
                        </div>
                        <div className="flex-1 text-left overflow-hidden">
                          <div className="text-xs font-semibold text-content-primary truncate">
                            📎 Trích dẫn {msg.sources.length} tài liệu quy chế
                          </div>
                          <div className="text-[10px] text-content-tertiary truncate">
                            {msg.sources[0]?.document || 'Văn bản quy chế TDTU'}
                          </div>
                        </div>
                        <span className="text-[10px] font-semibold text-accent-primary group-hover:translate-x-0.5 transition-transform">
                          Chi tiết →
                        </span>
                      </div>
                    )}

                    {/* Assistant Message Actions */}
                    {msg.role === 'assistant' && (
                      <div className="flex items-center gap-2 mt-3 pt-2 border-t border-border-subtle/50 text-content-tertiary">
                        <button 
                          onClick={() => handleCopyContent(msg.content, msg.id)}
                          className="p-1.5 rounded-lg hover:text-content-primary hover:bg-black/5 dark:hover:bg-white/5 transition-colors cursor-pointer" 
                          title="Sao chép câu trả lời"
                        >
                          {copiedId === msg.id ? <Check className="w-3.5 h-3.5 text-green-600" /> : <Copy className="w-3.5 h-3.5" />}
                        </button>
                      </div>
                    )}
                  </div>
                </div>
              ))}
              <div ref={messagesEndRef} />
            </div>
          )}
        </div>

        {/* Floating Input Area */}
        <div className="absolute bottom-6 left-1/2 -translate-x-1/2 w-full max-w-[640px] px-4 z-10">
          <ChatInput 
            input={input}
            setInput={setInput}
            onSend={() => executeSend(input)}
            isGenerating={isGenerating}
            activeConfigLabel={activeConfig.label}
          />
        </div>
      </main>

      {/* Right Slide-out Artifact / Source Panel */}
      <ArtifactPanel 
        isOpen={isArtifactOpen}
        onClose={() => setIsArtifactOpen(false)}
        activeMessage={activeMessage}
      />
    </div>
  );
}
