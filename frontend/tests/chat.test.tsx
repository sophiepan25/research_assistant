import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import Chatbot from "../src/components/Chatbot";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("trims questions, preserves shift-enter and shows answers with citations", async () => {
  const fetch = vi.fn().mockResolvedValue(Response.json({
    answer_text: "Result",
    citations: [{ chunk_id: "chunk_1", page_number: 3, quote: "Evidence" }],
    unverified_claims: [],
  }));
  vi.stubGlobal("fetch", fetch);
  render(<Chatbot />);
  expect(screen.getByText(/will appear here/)).toBeTruthy();
  const input = screen.getByRole("textbox");
  fireEvent.change(input, { target: { value: "  " } });
  fireEvent.keyDown(input, { key: "Enter" });
  fireEvent.change(input, { target: { value: "  Why? " } });
  fireEvent.keyDown(input, { key: "Enter", shiftKey: true });
  expect(fetch).not.toHaveBeenCalled();
  fireEvent.keyDown(input, { key: "Enter" });
  expect(input).toHaveProperty("disabled", true);
  const [url, options] = fetch.mock.calls[0];
  expect(url).toMatch(/\/questions$/);
  expect(JSON.parse(options.body)).toEqual({ question: "Why?", top_k: 5 });
  await screen.findByText("Result");
  expect(screen.getByText("Why?")).toBeTruthy();
  expect(screen.getByText(/Page 3 · chunk_1/)).toBeTruthy();
  expect(screen.getByText(/Evidence/)).toBeTruthy();
  expect(input).toHaveProperty("value", "");
});

test("shows provider and network errors and re-enables questions", async () => {
  const fetch = vi.fn().mockResolvedValueOnce(Response.json({
    detail: { code: "quota", message: "Limit reached", retryable: true },
  }, { status: 429 })).mockRejectedValueOnce(new TypeError());
  vi.stubGlobal("fetch", fetch);
  render(<Chatbot />);
  for (const message of [/Limit reached/, /Could not connect/]) {
    const input = screen.getByRole("textbox");
    fireEvent.change(input, { target: { value: "Why?" } });
    fireEvent.click(screen.getByRole("button", { name: "Ask question" }));
    await screen.findByText(message);
    expect(input).toHaveProperty("disabled", false);
  }
});
