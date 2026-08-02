import Chatbot from "@/components/Chatbot";

export default function Home() {
  return (
    <main className="flex min-h-screen w-full justify-center bg-zinc-50 px-4 py-12 font-sans">
      <div className="flex w-full max-w-3xl flex-col gap-8">
        <header className="text-center">
          <p className="mb-2 text-sm font-medium uppercase tracking-[0.2em] text-zinc-500">
            Research Assistant
          </p>
          <h1 className="text-4xl font-semibold tracking-tight text-zinc-950">
            Ask questions about your papers
          </h1>
          <p className="mx-auto mt-3 max-w-xl text-zinc-600">
            Retrieve relevant passages and build answers with source-backed
            citations.
          </p>
        </header>

        <Chatbot />
      </div>
      </main>
  );
}
