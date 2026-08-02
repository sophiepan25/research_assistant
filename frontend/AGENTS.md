<!-- BEGIN:nextjs-agent-rules -->
# This is NOT the Next.js you know

This version has breaking changes — APIs, conventions, and file structure may all differ from your training data. Read the relevant guide in `node_modules/next/dist/docs/` before writing any code. Heed deprecation notices.
<!-- END:nextjs-agent-rules -->

# Frontend development instructions

## Architecture

- Use Next.js App Router with TypeScript.
- Keep reusable UI components in `src/components/`.
- Keep frontend API client functions in `src/lib/api.ts`.
- Keep page-level composition in `src/app/`.
- The FastAPI backend is the source of truth for retrieval, generation, and citations.

## Backend API

- The backend runs at `http://localhost:8000` during development.
- Use `fetch()` to call the backend over HTTP.
- The primary question endpoint is `POST /questions`.
- The response includes `answer_text`, `citations`, and `unverified_claims`.
- Do not import Python modules or backend code into the frontend.

## Security

- Never put `GEMINI_API_KEY` or Qdrant credentials in frontend code.
- Do not expose backend secrets through `NEXT_PUBLIC_*` environment variables.
- Treat answer text and citation text as data returned by the backend.

## Styling and components

- Prefer small, reusable React components.
- Keep styling consistent with the existing project setup.
- Do not add a UI library or styling framework without checking first.
- Include loading, empty, and error states for API-backed UI.

## Development commands

```bash
npm run dev
npm run lint
npm run build
```

Run these commands from the `frontend/` directory. Keep backend changes outside this directory unless they are explicitly requested.
