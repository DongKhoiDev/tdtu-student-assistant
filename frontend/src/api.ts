import { Message, SourceInfo, Understood } from './types';

// Hai nơi chạy backend: máy cục bộ hoặc Colab (qua đường hầm cloudflared). Lựa chọn lưu trong localStorage.
export type BackendMode = 'local' | 'cloud';

export const LOCAL_API_URL = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000')
  .trim()
  .replace(/localhost/g, '127.0.0.1');

const STORAGE_KEY = 'tdtu_backend';

export interface BackendSetting {
  mode: BackendMode;
  cloudUrl: string;
}

function normalizeUrl(url: string): string {
  return url.trim().replace(/\/+$/, '');
}

export function getBackendSetting(): BackendSetting {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || 'null');
    if (saved && (saved.mode === 'local' || saved.mode === 'cloud')) {
      return { mode: saved.mode, cloudUrl: normalizeUrl(saved.cloudUrl || '') };
    }
  } catch {
    // localStorage bị chặn hoặc dữ liệu hỏng: dùng mặc định
  }
  return { mode: 'local', cloudUrl: '' };
}

export function setBackendSetting(setting: BackendSetting): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify({ ...setting, cloudUrl: normalizeUrl(setting.cloudUrl) }));
  } catch {
    // không lưu được thì chỉ áp dụng cho phiên hiện tại
  }
  currentSetting = { ...setting, cloudUrl: normalizeUrl(setting.cloudUrl) };
}

let currentSetting: BackendSetting = getBackendSetting();

/** Địa chỉ backend đang dùng; đọc mỗi lần gọi để đổi backend không cần tải lại trang. */
export function getApiBaseUrl(): string {
  return currentSetting.mode === 'cloud' && currentSetting.cloudUrl ? currentSetting.cloudUrl : LOCAL_API_URL;
}


export interface AskParams {
  question: string;
  use_rag: boolean;
  use_finetuned: boolean;
  top_k?: number;
  temperature?: number;
  history?: { role: string; content: string }[];
  options?: Record<string, boolean>;
}

export interface AskResponse {
  answer: string;
  sources: SourceInfo[];
  config: string;
  processing_time_ms: number;
}

export interface HealthResponse {
  status: string;
  vector_store_loaded: boolean;
  total_chunks: number;
  llm_loaded: boolean;
  embedding_loaded: boolean;
}

export async function askQuestion(params: AskParams): Promise<AskResponse> {
  const response = await fetch(`${getApiBaseUrl()}/api/ask`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      question: params.question,
      use_rag: params.use_rag,
      use_finetuned: params.use_finetuned,
      top_k: params.top_k ?? 5,
      temperature: params.temperature ?? 0.3,
      history: params.history ?? [],
      options: params.options,
    }),
  });

  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(`API error (${response.status}): ${errorText}`);
  }

  return response.json();
}

export interface StreamCallbacks {
  onMeta?: (meta: { sources: SourceInfo[]; config: string; understood?: Understood | null }) => void;
  onDelta?: (delta: string) => void;
  /** Rule Guard phát hiện LLM sai kết luận -> thay toàn bộ nội dung đã stream. */
  onReplace?: (content: string) => void;
  onDone?: (done: { processing_time_ms: number }) => void;
  onStep?: (step: { id: string; status: 'start' | 'done'; label: string; detail?: string; ms?: number }) => void;
  onError?: (error: string) => void;
}

export async function askQuestionStream(
  params: AskParams,
  callbacks: StreamCallbacks,
  signal?: AbortSignal
): Promise<void> {
  const response = await fetch(`${getApiBaseUrl()}/api/ask/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      question: params.question,
      use_rag: params.use_rag,
      use_finetuned: params.use_finetuned,
      top_k: params.top_k ?? 5,
      temperature: params.temperature ?? 0.3,
      history: params.history ?? [],
      options: params.options,
    }),
    signal,
  });

  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(`API error (${response.status}): ${errorText}`);
  }

  const reader = response.body?.getReader();
  if (!reader) {
    throw new Error('ReadableStream not supported by browser');
  }

  const decoder = new TextDecoder('utf-8');
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop() || '';

    for (const line of lines) {
      const trimmed = line.trim();
      if (!trimmed || !trimmed.startsWith('data: ')) continue;
      try {
        const event = JSON.parse(trimmed.slice(6));
        if (event.type === 'meta') {
          callbacks.onMeta?.({ sources: event.sources || [], config: event.config || '?', understood: event.understood ?? null });
        } else if (event.type === 'delta') {
          callbacks.onDelta?.(event.content || '');
        } else if (event.type === 'replace') {
          callbacks.onReplace?.(event.content || '');
        } else if (event.type === 'step') {
          callbacks.onStep?.(event);
        } else if (event.type === 'done') {
          callbacks.onDone?.({ processing_time_ms: event.processing_time_ms || 0 });
        } else if (event.type === 'error') {
          callbacks.onError?.(event.error || 'Lỗi xử lý');
        }
      } catch (e) {
        console.warn('Failed to parse SSE event:', trimmed, e);
      }
    }
  }
}

export async function checkHealth(baseUrl: string = getApiBaseUrl()): Promise<HealthResponse | null> {
  try {
    const response = await fetch(`${baseUrl}/api/health`, {
      signal: AbortSignal.timeout(10000),
    });
    if (response.ok) {
      return response.json();
    }
    return null;
  } catch {
    return null;
  }
}
