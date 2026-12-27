# Research Assistant Frontend

This directory contains the Next.js frontend for the Research Assistant. It is a separate Node.js application that communicates with the FastAPI backend over HTTP.

## Stack

- Next.js 16
- React 19
- TypeScript
- Tailwind CSS
- ESLint

## Run locally

From this directory:

```bash
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

The FastAPI backend should be running separately at `http://localhost:8000`:

```bash
cd ..
venv/bin/uvicorn backend.main:app --reload
```

The frontend uses `http://localhost:8000` by default. To use another backend URL, create `.env.local` in this directory:

```text
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

Only public, non-secret configuration belongs in this file. Never put `GEMINI_API_KEY`, Qdrant credentials, or other backend secrets in frontend environment variables.

## Structure

```text
frontend/
├── src/app/
│   ├── page.tsx       # page title and chatbot layout
│   ├── layout.tsx     # global HTML layout and metadata
│   └── globals.css    # global styles and Tailwind import
├── src/lib/api.ts     # FastAPI client
├── src/components/
│   ├── PdfUpload.tsx  # file selection and indexing status
│   ├── Chatbot.tsx    # conversation state and API requests
│   ├── QuestionInput.tsx # textarea, Enter submit, Shift+Enter newline
│   └── ConversationHistory.tsx # questions, answers, and citations
├── public/            # static assets
├── package.json       # scripts and dependencies
├── tsconfig.json      # TypeScript configuration
├── next.config.ts     # Next.js configuration and Strict Mode
└── eslint.config.mjs  # linting rules
```

## Available commands

```bash
npm run dev       # start development server
npm test          # run component tests
npm run lint      # run ESLint
npm run build     # create a production build
npm run start     # serve the production build
```

## Current behavior

The chatbot sends questions to `POST /questions` on the FastAPI backend. It displays generated answers, citations, and structured backend/Gemini error messages. Press `Enter` to submit a question and `Shift+Enter` to insert a newline.

Selecting **Upload PDF** sends a text-based PDF of up to 20 MiB to `POST /papers`. The status changes when indexing finishes. All questions search the shared library.
