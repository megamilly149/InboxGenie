import { API_BASE } from "@/lib/utils";

export type Role = "system" | "user" | "assistant";
export type ChatMessage = { role: Role; content: string };
export type ChatRequest = { messages: ChatMessage[] };
export type ChatResponse = { reply: string };

export type SummarizeRequest = { text: string };
export type SummarizeResponse = { summary: string };

export type EmailCategory =
  | "primary"
  | "social"
  | "promotions"
  | "updates"
  | "forums"
  | "spam";
export type CategorizeRequest = { text: string };
export type CategorizeResponse = {
  category: EmailCategory;
  confidence: number;
};

export type DraftRequest = {
  prompt: string;
  tone?: "professional" | "casual" | "formal" | "friendly" | "direct";
};
export type DraftResponse = { draft: string };

export type SuggestRequest = { question: string; email: string };
export type SuggestResponse = {
  answer: string;
  chunks: any[];
  similarity_scores: number[];
};

export type IngestJsonRequest = {
  email: string;
  json_data: Record<string, unknown>;
};
export type IngestResponse = {
  success: boolean;
  message: string;
  chunks_processed: number;
};

export type HealthResponse = {
  status: string;
  providers?: Record<string, unknown>;
};

async function postJSON<T>(
  path: string,
  body: unknown,
  init?: RequestInit,
): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    ...init,
  });
  if (!res.ok)
    throw new Error(`${path} failed: ${res.status} ${await res.text()}`);
  return res.json();
}

export const api = {
  health: async (): Promise<HealthResponse> => {
    const res = await fetch(`${API_BASE}/health`, { cache: "no-store" });
    if (!res.ok) throw new Error("Health check failed");
    return res.json();
  },
  chat: (body: ChatRequest) => postJSON<ChatResponse>("/chat", body),
  summarize: (body: SummarizeRequest) =>
    postJSON<SummarizeResponse>("/summarize", body),
  categorize: (body: CategorizeRequest) =>
    postJSON<CategorizeResponse>("/categorize", body),
  draft: (body: DraftRequest) => postJSON<DraftResponse>("/draft", body),
  suggest: (body: SuggestRequest) =>
    postJSON<SuggestResponse>("/suggest", body),
  ingestJson: (body: IngestJsonRequest) =>
    postJSON<IngestResponse>("/ingest/json", body),
  ingestFile: async (file: File, email?: string): Promise<IngestResponse> => {
    const form = new FormData();
    form.append("file", file);
    if (email) form.append("email", email);
    const res = await fetch(`${API_BASE}/ingest/file`, {
      method: "POST",
      body: form,
    });
    if (!res.ok)
      throw new Error(`Upload failed: ${res.status} ${await res.text()}`);
    return res.json();
  },
};
