import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import PdfUpload from "../src/components/PdfUpload";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function select(file: File) {
  fireEvent.change(screen.getByLabelText("Upload PDF"), { target: { files: [file] } });
}

test("sends multipart data and waits for indexing", async () => {
  const fetch = vi.fn().mockResolvedValue(Response.json({ paper_id: "paper_1" }));
  vi.stubGlobal("fetch", fetch);
  render(<PdfUpload />);
  const file = new File(["paper"], "study.PDF");
  select(file);
  expect(screen.getByText(/Indexing study/)).toBeTruthy();
  expect(screen.getByLabelText("Upload PDF")).toHaveProperty("disabled", true);
  const [url, options] = fetch.mock.calls[0];
  expect(url).toMatch(/\/papers$/);
  expect(options.method).toBe("POST");
  expect(options.body.get("file")).toBe(file);
  await screen.findByText("study.PDF is ready to search.");
});

test("rejects invalid selections and allows retry after server errors", async () => {
  const fetch = vi.fn().mockResolvedValue(Response.json({ detail: "Locked" }, { status: 400 }));
  vi.stubGlobal("fetch", fetch);
  render(<PdfUpload />);
  select(new File(["text"], "file.txt"));
  select(new File([], "empty.pdf"));
  expect(fetch).not.toHaveBeenCalled();
  select(new File(["pdf"], "file.pdf"));
  await screen.findByText("Locked");
  expect(screen.getByLabelText("Upload PDF")).toHaveProperty("disabled", false);
});
