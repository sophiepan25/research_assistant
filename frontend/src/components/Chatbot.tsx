"use client";

import { useState } from "react";

import ConversationHistory, {
  Citation,
  ConversationMessage,
} from "./ConversationHistory";
import QuestionInput from "./QuestionInput";

type AnswerResponse = {
  answer_text: string;
  citations: Citation[];
  unverified_claims: { claim: string; chunk_id: string }[];
};

type ApiError = {
  code: string;
  message: string;
  retryable: boolean;
  provider_status?: string;
};

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export default function Chatbot() {
  const [messages, setMessages] = useState<ConversationMessage[]>([]);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);

  async function handleQuestionSubmit(question: string) {
    const userMessage: ConversationMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: question,
    };

    setMessages((currentMessages) => [...currentMessages, userMessage]);
    setError(null);
    setIsSubmitting(true);

    try {
      const response = await fetch(`${API_BASE_URL}/questions`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question,
          top_k: 5,
        }),
      });

      const responseBody = await response.json();

      if (!response.ok) {
        const detail = responseBody.detail;
        setError(
          typeof detail === "object" && detail !== null
            ? detail
            : {
                code: "request_failed",
                message: detail ?? "The request failed.",
                retryable: response.status >= 500,
              },
        );
        return;
      }

      const answer = responseBody as AnswerResponse;
      const assistantMessage: ConversationMessage = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: answer.answer_text,
        citations: answer.citations,
      };

      setMessages((currentMessages) => [
        ...currentMessages,
        assistantMessage,
      ]);
    } catch {
      setError({
        code: "backend_unreachable",
        message: "Could not connect to the backend. Is FastAPI running?",
        retryable: true,
      });
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <section className="flex w-full flex-col gap-6">
      <ConversationHistory messages={messages} />
      {error && (
        <div
          role="alert"
          className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800"
        >
          <p className="font-medium">{error.message}</p>
          <p className="mt-1 text-xs">
            Error code: {error.code}
            {error.provider_status && ` · Provider status: ${error.provider_status}`}
          </p>
          {error.retryable && (
            <p className="mt-1 text-xs">This may resolve if you try again shortly.</p>
          )}
        </div>
      )}
      <QuestionInput
        onSubmit={handleQuestionSubmit}
        isSubmitting={isSubmitting}
      />
    </section>
  );
}
