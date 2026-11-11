export type Role = 'user' | 'assistant';

export interface SourceInfo {
  document: string;
  article: string;
  clause: string;
  chunk_id: string;
  relevance_score: number;
  text?: string;
  page?: number;
  pdf_url?: string;
}

/** Tham số Rule Engine đã hiểu từ câu hỏi tính toán ("Hệ thống hiểu: ..."). */
export interface Understood {
  topic: string;
  items: { label: string; value: string }[];
  missing: string[];
  ambiguous: string[];
  confident: boolean;
}

export interface Message {
  id: string;
  role: Role;
  content: string;
  understood?: Understood | null;
  sources?: SourceInfo[];
  config?: string;
  processing_time_ms?: number;
  hasArtifact?: boolean;
  steps?: ProcessStep[];
}

/** Một bước của pipeline (sự kiện `step` từ /api/ask/stream). */
export interface ProcessStep {
  id: string;
  label: string;
  status: 'running' | 'done';
  detail?: string;
  ms?: number;
}

export interface ChatSession {
  id: string;
  title: string;
  date: string;
  messages: Message[];
}

/** Mức trong nghiên cứu cắt bỏ (src/evaluation/run_eval.py); hậu tố -ft = mô hình tinh chỉnh RAFT. */
export type ConfigType = 'L7-ft' | 'L7' | 'L5-ft' | 'L0';

export interface ConfigOption {
  id: ConfigType;
  label: string;
  useRag: boolean;
  useFinetuned: boolean;
  options: Record<string, boolean>;
  badge: string;
  desc: string;
}
