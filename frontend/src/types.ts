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

export interface Message {
  id: string;
  role: Role;
  content: string;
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
