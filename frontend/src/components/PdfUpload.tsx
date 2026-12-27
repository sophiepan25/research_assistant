"use client";

import { useState } from "react";
import { requestError, uploadPaper } from "../lib/api";

export default function PdfUpload() {
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");

  async function upload(file: File) {
    setStatus("");
    if (!file.name.toLowerCase().endsWith(".pdf") || !file.size) {
      setError("Choose a non-empty PDF.");
      return;
    }
    if (file.size > 20 * 1024 * 1024) {
      setError("PDF must be 20 MiB or smaller.");
      return;
    }
    setBusy(true);
    setError("");
    setStatus(`Indexing ${file.name}…`);
    try {
      await uploadPaper(file);
      setStatus(`${file.name} is ready to search.`);
    } catch (error) {
      setStatus("");
      setError(requestError(error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="rounded-xl border border-zinc-200 bg-white p-4 text-sm text-zinc-700">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="font-medium text-zinc-900">Add a paper</h2>
          <p className="mt-1 text-xs">PDF with selectable text · Up to 20 MiB</p>
          <p className="text-xs">Text is sent to Gemini for indexing in the shared library.</p>
        </div>
        <label className="cursor-pointer rounded-full border border-zinc-300 px-4 py-2 font-medium hover:bg-zinc-50 focus-within:ring-2 has-disabled:opacity-50">
          Upload PDF
          <input
            type="file"
            accept=".pdf,application/pdf"
            className="sr-only"
            disabled={busy}
            onChange={(event) => {
              const file = event.target.files?.[0];
              event.target.value = "";
              if (file) void upload(file);
            }}
          />
        </label>
      </div>
      <p role="status" className="mt-2 break-all empty:hidden">{status}</p>
      {error && <p role="alert" className="mt-2 text-red-800">{error}</p>}
    </section>
  );
}
