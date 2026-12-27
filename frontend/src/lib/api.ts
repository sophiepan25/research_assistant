import type { Citation } from "../components/ConversationHistory";

const base = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export type ApiError = {
  code: string;
  message: string;
  retryable: boolean;
  provider_status?: string;
};

export function requestError(error: unknown): ApiError {
  if (error instanceof RequestFailure) return error.detail;
  return {
    code: "backend_unreachable",
    message: "Could not connect to the backend. Is FastAPI running?",
    retryable: true,
  };
}

class RequestFailure extends Error {
  constructor(readonly detail: ApiError) {
    super(detail.message);
  }
}

async function post<T>(path: string, options: RequestInit): Promise<T> {
  const response = await fetch(base + path, { ...options, method: "POST" });
  const body = await response.json();
  if (!response.ok) {
    const detail = body.detail;
    throw new RequestFailure(
      typeof detail?.message === "string" ? detail : {
        code: "request_failed",
        message: typeof detail === "string" ? detail : "The request failed.",
        retryable: response.status >= 500,
      },
    );
  }
  return body;
}

export function uploadPaper(file: File) {
  const data = new FormData();
  data.append("file", file);
  return post<{ paper_id: string }>("/papers", { body: data });
}

export function askQuestion(question: string) {
  return post<{
    answer_text: string;
    citations: Citation[];
    unverified_claims: { claim: string; chunk_id: string }[];
  }>("/questions", {
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, top_k: 5 }),
  });
}
