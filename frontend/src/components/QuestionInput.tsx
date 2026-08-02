"use client";

import { FormEvent, useState } from "react";

type QuestionInputProps = {
  onSubmit: (question: string) => void | Promise<void>;
  isSubmitting?: boolean;
};

export default function QuestionInput({
  onSubmit,
  isSubmitting = false,
}: QuestionInputProps) {
  const [question, setQuestion] = useState("");

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const trimmedQuestion = question.trim();
    if (!trimmedQuestion || isSubmitting) {
      return;
    }

    onSubmit(trimmedQuestion);
    setQuestion("");
  }

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-3">
      <label htmlFor="question" className="text-sm font-medium text-zinc-700">
        Ask a question
      </label>
      <textarea
        id="question"
        name="question"
        value={question}
        onChange={(event) => setQuestion(event.target.value)}
        placeholder="What would you like to know about your papers?"
        rows={4}
        onKeyDown={(event) => {
          if (
            event.key === "Enter" &&
            !event.shiftKey &&
            !event.nativeEvent.isComposing
          ) {
            event.preventDefault();
            event.currentTarget.form?.requestSubmit();
          }
        }}
        className="w-full resize-none rounded-xl border border-zinc-300 bg-white p-3 text-zinc-900 outline-none transition focus:border-zinc-500 focus:ring-2 focus:ring-zinc-200"
        disabled={isSubmitting}
      />
      <button
        type="submit"
        disabled={!question.trim() || isSubmitting}
        className="self-end rounded-full bg-zinc-900 px-5 py-2.5 text-sm font-medium text-white transition hover:bg-zinc-700 disabled:cursor-not-allowed disabled:bg-zinc-300"
      >
        {isSubmitting ? "Thinking..." : "Ask question"}
      </button>
    </form>
  );
}
