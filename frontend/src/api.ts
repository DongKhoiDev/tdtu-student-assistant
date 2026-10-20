import { Message, SourceInfo, Understood } from './types';

export const API_BASE_URL = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000')
  .trim()
  .replace(/localhost/g, '127.0.0.1');


export interface AskParams {
  question: string;
  use_rag: boolean;
  use_finetuned: boolean;
  top_k?: number;
  temperature?: number;
  history?: { role: string; content: string }[];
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
  const response = await fetch(`${API_BASE_URL}/api/ask`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      question: params.question,
      use_rag: params.use_rag,
      use_finetuned: params.use_finetuned,
      top_k: params.top_k ?? 4,
      temperature: params.temperature ?? 0.3,
      history: params.history ?? [],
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
  onError?: (error: string) => void;
}

export async function askQuestionStream(
  params: AskParams,
  callbacks: StreamCallbacks,
  signal?: AbortSignal
): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/ask/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      question: params.question,
      use_rag: params.use_rag,
      use_finetuned: params.use_finetuned,
      top_k: params.top_k ?? 4,
      temperature: params.temperature ?? 0.3,
      history: params.history ?? [],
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

export async function checkHealth(): Promise<HealthResponse | null> {
  try {
    const response = await fetch(`${API_BASE_URL}/api/health`, {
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
