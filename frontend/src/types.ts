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
}

export interface ChatSession {
  id: string;
  title: string;
  date: string;
  messages: Message[];
}

export type ConfigType = 'D' | 'B' | 'C' | 'A';

export interface ConfigOption {
  id: ConfigType;
  label: string;
  useRag: boolean;
  useFinetuned: boolean;
  badge: string;
  desc: string;
}
