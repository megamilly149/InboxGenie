# InboxGenie

AI-powered email assistant with chat, summarization, categorization, drafting, and retrieval-augmented generation (RAG).

## What is this?

InboxGenie is a small monorepo pairing a FastAPI backend (LLM + RAG) with a modern Next.js frontend. It lets you converse with email content, generate drafts, summarize threads, categorize messages, and query uploaded documents.

## Repository layout

- `backend/` — FastAPI + LlamaIndex service using Cerebras (primary) and Groq (fallback), Supabase for storage and vectors, Pydantic-validated structured outputs, and RAG ingestion/query endpoints. See the detailed setup and API docs in the [Backend README](backend/README.md).
- `frontend/` — Next.js 15 + TypeScript UI with Tailwind and Radix components. Includes pages for chat, summarize, categorize, draft, upload, and suggest. See install/run instructions in the [Frontend README](frontend/README.md).

## Key features

- Chat with message history (`/chat`)
- Summarize text (`/summarize`)
- Categorize emails with confidence (`/categorize`)
- Draft emails with tone control (`/draft`)
- RAG: ingest JSON/files and query relevant context (`/ingest/*`, `/suggest`)
- Structured output validated by Pydantic
- Health/status endpoint

## Architecture

- LLM orchestration via LlamaIndex
  - Primary: Cerebras `gpt-oss-120b`
  - Fallback: Groq `openai/gpt-oss-120b`
- Supabase as database and vector store
- RAG configuration and prompts modularized in `backend/core` and `backend/prompts`
- Frontend uses Next.js App Router with a typed API client

## Getting started

All setup and run commands live in the subproject READMEs:

- Backend: [backend/README.md](backend/README.md)
- Frontend: [frontend/README.md](frontend/README.md)

