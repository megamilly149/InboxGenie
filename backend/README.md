# InboxGenie Backend API

FastAPI service powering InboxGenie’s conversational features, retrieval-augmented answers, and document ingestion pipeline.

---

## Getting Started

### 1. Install dependencies
```bash
cd backend
uv sync
```

### 2. Configure environment
Copy the sample env file and fill in your credentials:
```bash
cp .env.example .env
```

| Variable | Purpose |
| --- | --- |
| `OPENROUTER_API_KEY` | Required for chat/summarize/categorize/draft endpoints (via OpenRouter). |
| `OPENAI_API_KEY` | Used for embeddings in the RAG pipeline. |
| `CLERK_SECRET_KEY`, `CLERK_ISSUER` | Backend validation of Clerk JWTs. |
| `DIRECT_URL` or `DATABASE_URL` | Postgres connection (Supabase recommended). |
| `SUPABASE_URL`, `SUPABASE_SERVICE_KEY` | Optional; allows REST access for ingestion utilities. |
| `CEREBRAS_API_KEY` | Used by ingestion metadata extractors (Title/Q&A). |
| `GROQ_API_KEY` | Optional parallel metadata extraction. |

### 3. Bootstrap the database
Create the core tables/functions (email documents, vector index, helper function):
```bash
uv run python scripts/setup_database.py
```

Create the `users` table (linked to Clerk) and seed allowed admin emails:
```bash
uv run python scripts/setup_auth_tables.py
```

Optional: ingest the sample dataset in `../data` (sets fast mode + skips already processed emails):
```bash
uv run python scripts/ingest_sample_data.py --fast
```

### 4. Run the API
```bash
uv run uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```
Swagger docs live at `http://localhost:8000/docs`.

---

## Architecture Overview
- **Entry point**: `main.py` wires FastAPI, loads `.env`, registers routes, and logs startup status.
- **Routing**: `api/routes.py` exposes all public endpoints; dependencies live in `api/dependencies.py`.
- **Authentication**:
  - `core/auth.py` verifies Clerk JWTs and exposes `require_auth` / `require_admin_auth`.
  - `core/user_service.py` keeps `users` in sync with Clerk identities and promotes seeded admins.
- **AI Orchestration**:
  - `services/openrouter_service.py` encapsulates model selection (six OpenRouter models, default `openai/gpt-oss-120b`).
  - `services/ai_service.py` handles chat, summarize, categorize, and draft flows using prompt builders under `prompts/`.
- **Retrieval-Augmented Generation**:
  - `rag/ingestion.py`: chunking + metadata extraction using Cerebras (and Groq if available) before storing in Supabase.
  - `rag/retrieval.py`: OpenAI embeddings + Supabase similarity search + OpenRouter-composed answers.
  - Configuration knobs (chunk size, threshold, defaults) live in `core/rag_config.py`.
- **Database client**: `database/supabase_client.py` wraps CRUD into the `email_documents` table & `match_email_documents` function.
- **Settings endpoint**: `GET /settings/options` provides model/threshold/max-results metadata to the frontend settings page.

---

## Key Endpoints
| Endpoint | Description |
| --- | --- |
| `POST /chat` | Conversational responses with history. |
| `POST /summarize` | Summaries of supplied text. |
| `POST /categorize` | Category + confidence for email bodies. |
| `POST /draft` | Drafted email content given prompt/tone. |
| `POST /ingest/json` | Upload JSON-formatted email data. |
| `POST /ingest/file` | Upload PDF/DOCX/TXT/MD for ingestion. |
| `POST /suggest` | RAG answer (uses stored email chunks + OpenRouter). |
| `GET /settings/options` | Authenticated; exposes dropdown options for model/threshold/max_results. |
| `GET /health` | Reports OpenRouter availability & default model. |
| `/auth/*` | Debug helpers (`/auth/test`, `/auth/admin-test`, `/auth/debug`) used by the frontend auth test page. |

Each endpoint returns Pydantic-defined schemas from `api/models.py`.

---

## Available Scripts
| Script | Purpose |
| --- | --- |
| `scripts/setup_database.py` | Creates `email_documents`, indexes, and the `match_email_documents` function. |
| `scripts/setup_auth_tables.py` | Creates the `users` table and seeds `admin_emails`. |
| `scripts/ingest_sample_data.py` | Optional helper to load sample personas/files into the vector store. |
| `scripts/setup_eval_tables.py` | Provisions categorization evaluation tables and consensus view. |
| `scripts/run_categorization_models.py` | Runs every configured model against a set of emails and can seed eval tables. |

All other eval-related or debugging scripts have been removed for clarity.

Run scripts via `uv run python scripts/<name>.py`.

---

## Evaluations Workflow

1. Create the evaluation tables (one-time):

   ```bash
   uv run python scripts/setup_eval_tables.py
   ```

2. Generate model predictions for your curated email set:

   ```bash
   uv run python scripts/run_categorization_models.py \
     --input backend/evals/emails_to_categorize.json \
     --seed-db
   ```

   The script writes a JSONL summary to `backend/evals/results/` and, when
   `--seed-db` is provided, upserts the samples plus every model prediction
   into the evaluation tables.

3. Share the app routes:
   - `/evals/categorize` — evaluator workflow (saves responses immediately).
   - `/evals/dashboard` — admin-only accuracy dashboard + exports.

Use the dashboard export buttons whenever you need raw JSON/JSONL dumps.

---

## Testing
```bash
uv run pytest
```
Test suite includes FastAPI endpoint checks and RAG retrieval workflows (`tests/test_rag.py`, `tests/test_rag_comprehensive.py`).

---

## Additional Notes
- AI inference is centralized through OpenRouter; embeddings stay on OpenAI.
- Ingestion metadata extraction still relies on Cerebras/Groq because those pipelines pre-date the OpenRouter migration.
- Admin access is currently driven by the seeded email list in `setup_auth_tables.py` and the constant in `core/auth.py`. Adjust as needed.
