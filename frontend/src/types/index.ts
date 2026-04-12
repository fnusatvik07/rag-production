export interface DocumentMeta {
  id: string;
  filename: string;
  original_name: string;
  upload_time: string;
  file_size: number;
  page_count: number;
  chunk_count: number;
  status: "uploading" | "ingesting" | "ready" | "error";
  doc_id: string;
  error?: string;
}

export interface Source {
  source: string;
  page: number;
  chunk_index: number;
  score: number;
  text: string;
  doc_id: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: Source[];
  timestamp: number;
}

export interface ChatSession {
  id: string;
  title: string;
  messages: ChatMessage[];
  created_at: number;
  updated_at: number;
}

export interface DocumentInsights {
  summary: string;
  key_topics: string[];
  stats: { pages: number; chunks: number };
}
