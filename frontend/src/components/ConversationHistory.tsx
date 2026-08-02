export type ConversationMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
};

export type Citation = {
  claim: string;
  chunk_id: string;
  page_number: number;
  quote: string;
};

type ConversationHistoryProps = {
  messages: ConversationMessage[];
};

export default function ConversationHistory({
  messages,
}: ConversationHistoryProps) {
  if (messages.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-zinc-300 p-8 text-center text-sm text-zinc-500">
        Your questions and answers will appear here.
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-4">
      {messages.map((message) => (
        <article
          key={message.id}
          className={`rounded-xl p-4 ${
            message.role === "user"
              ? "ml-8 bg-zinc-900 text-white"
              : "mr-8 border border-zinc-200 bg-white text-zinc-800"
          }`}
        >
          <p className="mb-1 text-xs font-semibold uppercase tracking-wide opacity-60">
            {message.role === "user" ? "You" : "Research Assistant"}
          </p>
          <p className="whitespace-pre-wrap text-sm leading-6">
            {message.content}
          </p>
          {message.citations && message.citations.length > 0 && (
            <div className="mt-4 border-t border-current/10 pt-3">
              <p className="mb-2 text-xs font-semibold uppercase tracking-wide opacity-60">
                Sources
              </p>
              <ul className="flex flex-col gap-2 text-xs leading-5 opacity-80">
                {message.citations.map((citation) => (
                  <li key={citation.chunk_id}>
                    <span className="font-medium">
                      Page {citation.page_number} · {citation.chunk_id}
                    </span>
                    <span className="block">&ldquo;{citation.quote}&rdquo;</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </article>
      ))}
    </div>
  );
}
