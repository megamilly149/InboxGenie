import type { EmailCategory } from "@/lib/api";
import { API_BASE } from "@/lib/utils";

export type CategorizationEvalSample = {
  sample_id: string;
  external_id: string;
  email_subject?: string | null;
  email_text: string;
  prompt_version: string;
};

export type CategorizationEvalQuestionsResponse = {
  samples: CategorizationEvalSample[];
  categories: EmailCategory[];
};

export type CategorizationModelStats = {
  model_name: string;
  accuracy: number | null;
  correct: number;
  incorrect: number;
  needs_review: number;
  pending: number;
  total_evaluable: number;
};

export type CategorizationEvalStatsResponse = {
  min_votes: number;
  total_samples: number;
  models: CategorizationModelStats[];
  pending_samples: {
    sample_id: string;
    external_id: string;
    total_votes: number;
    email_subject?: string | null;
    email_preview?: string | null;
  }[];
  needs_review_samples: {
    sample_id: string;
    external_id: string;
    total_votes: number;
    email_subject?: string | null;
    email_preview?: string | null;
  }[];
};

export type SuggestEvalCandidate = {
  run_id: string;
  answer: string;
  chunks: Array<Record<string, unknown>>;
  latency_ms?: number | null;
};

export type SuggestEvalPair = {
  pair_id: string;
  question_id: string;
  persona_email: string;
  question: string;
  answer_type: "multi-doc" | "single-doc" | "no-answer";
  metadata: Record<string, unknown>;
  left: SuggestEvalCandidate;
  right: SuggestEvalCandidate;
};

export type SuggestEvalQuestionsResponse = {
  pairs: SuggestEvalPair[];
};

export type SuggestEvalVariantStats = {
  variant_config_id: string;
  factor_changed:
    | "model"
    | "prompt"
    | "threshold"
    | "max_results"
    | "temperature";
  wins: number;
  losses: number;
  ties: number;
  both_bad: number;
  total_responses: number;
  win_rate: number | null;
  config: Record<string, unknown>;
};

export type SuggestEvalCoverageRow = {
  variant_config_id: string;
  persona_email: string;
  answer_type: "multi-doc" | "single-doc" | "no-answer";
  response_count: number;
};

export type SuggestEvalComment = {
  response_id: string;
  choice: "left" | "right" | "tie" | "both_bad";
  comment?: string | null;
  created_at?: string | null;
  question: string;
  persona_email: string;
  answer_type: "multi-doc" | "single-doc" | "no-answer";
  factor_changed: string;
};

export type SuggestEvalStatsResponse = {
  variants: SuggestEvalVariantStats[];
  coverage: SuggestEvalCoverageRow[];
  comments: SuggestEvalComment[];
};

async function withAuthFetch(
  url: string,
  token: string | null,
  init?: RequestInit,
) {
  const headers: Record<string, string> = {
    ...(init?.headers as Record<string, string> ?? {}),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  return fetch(url, {
    ...init,
    headers,
  });
}

export async function fetchCategorizationQuestions(
  token: string | null,
  limit = 20,
): Promise<CategorizationEvalQuestionsResponse> {
  const res = await withAuthFetch(
    `${API_BASE}/evals/categorization/questions?limit=${limit}`,
    token,
    { cache: "no-store" },
  );
  if (!res.ok) throw new Error(`Failed to load questions: ${res.status}`);
  return res.json();
}

export async function submitCategorizationAnswer(
  token: string | null,
  sampleId: string,
  category: EmailCategory,
): Promise<void> {
  const res = await withAuthFetch(
    `${API_BASE}/evals/categorization/answer`,
    token,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ sample_id: sampleId, category }),
    },
  );
  if (!res.ok) {
    throw new Error(`Failed to submit answer: ${res.status}`);
  }
}

export async function fetchCategorizationStats(
  token: string | null,
  minVotes = 1,
): Promise<CategorizationEvalStatsResponse> {
  const res = await withAuthFetch(
    `${API_BASE}/evals/categorization/stats?min_votes=${minVotes}`,
    token,
    { cache: "no-store" },
  );
  if (!res.ok) throw new Error(`Failed to load stats: ${res.status}`);
  return res.json();
}

export async function downloadCategorizationExport(
  token: string | null,
  format: "jsonl" | "json" | "csv" = "jsonl",
): Promise<Blob> {
  const res = await withAuthFetch(
    `${API_BASE}/evals/categorization/export?format=${format}`,
    token,
    { cache: "no-store" },
  );
  if (!res.ok) throw new Error(`Failed to export data: ${res.status}`);
  return res.blob();
}

export async function fetchSuggestPairs(
  token: string | null,
  limit = 10,
): Promise<SuggestEvalQuestionsResponse> {
  const res = await withAuthFetch(
    `${API_BASE}/evals/suggest/questions?limit=${limit}`,
    token,
    { cache: "no-store" },
  );
  if (!res.ok) throw new Error(`Failed to load suggest pairs: ${res.status}`);
  return res.json();
}

export async function submitSuggestAnswer(
  token: string | null,
  payload: {
    pair_id: string;
    choice: "left" | "right" | "tie" | "both_bad";
    left_run_id: string;
    right_run_id: string;
    comment?: string;
  },
): Promise<void> {
  const res = await withAuthFetch(`${API_BASE}/evals/suggest/answer`, token, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`Failed to submit response: ${res.status}`);
}

export async function fetchSuggestStats(
  token: string | null,
  params: {
    persona_email?: string;
    answer_type?: "multi-doc" | "single-doc" | "no-answer";
  } = {},
): Promise<SuggestEvalStatsResponse> {
  const query = new URLSearchParams();
  if (params.persona_email) query.set("persona_email", params.persona_email);
  if (params.answer_type) query.set("answer_type", params.answer_type);
  const res = await withAuthFetch(
    `${API_BASE}/evals/suggest/stats${query.toString() ? `?${query.toString()}` : ""}`,
    token,
    { cache: "no-store" },
  );
  if (!res.ok) throw new Error(`Failed to load stats: ${res.status}`);
  return res.json();
}

export async function downloadSuggestExport(
  token: string | null,
  format: "json" | "jsonl" | "csv" = "jsonl",
): Promise<Blob> {
  const res = await withAuthFetch(
    `${API_BASE}/evals/suggest/export?format=${format}`,
    token,
    { cache: "no-store" },
  );
  if (!res.ok) throw new Error(`Failed to export suggest data: ${res.status}`);
  return res.blob();
}
