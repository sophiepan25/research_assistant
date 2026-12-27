"use client";

import { useState } from "react";

import ConversationHistory, {
  ConversationMessage,
} from "./ConversationHistory";
import QuestionInput from "./QuestionInput";
import { askQuestion, requestError, type ApiError } from "../lib/api";
import PdfUpload from "./PdfUpload";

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
      const answer = await askQuestion(question);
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
    } catch (error) {
      setError(requestError(error));
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <section className="flex w-full flex-col gap-6">
      <PdfUpload />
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
