# Yashika Gupta — Portfolio (frontend + FastAPI backend + "Ask Yashika" RAG assistant)

One app: FastAPI serves the API **and** the static frontend, so you only run one command.

```
frontend/index.html        the portfolio page (+ assets/Yashika_Gupta_Resume.pdf)
backend/app/               FastAPI app: routes, retrieval (RAG), Groq LLM client, GitHub, contact, guards
backend/app/data/profile.json   knowledge base = single source of truth for /profile, /projects and RAG
backend/tests/             14 pytest tests
.env.example               copy to .env
```

## Run it (Windows PowerShell / macOS / Linux)

```bash
cd yashika-portfolio
python -m venv .venv
# Windows: .venv\Scripts\activate      macOS/Linux: source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env            # Windows: copy .env.example .env
# edit .env and paste your NEW Groq key after GROQ_API_KEY=
cd backend
uvicorn app.main:app --reload --port 8000
```
Open http://localhost:8000 · API docs: http://localhost:8000/api/docs

## Test checklist (tell me what fails)

1. `cd backend && pytest -q` → expect `14 passed`.
2. http://localhost:8000/api/v1/health → `{"status":"ok","assistant":"llm"|"fallback",...}`. `llm` means the key was read.
3. Page: theme toggle persists after refresh; Explorer links scroll and highlight; progress bar and status bar move; custom cursor on desktop; project cards stack while scrolling; achievements scroll with arrows; test at phone width (browser dev tools, 390px).
4. **Ask Yashika** (status line should say "available"): ask the 5 chips. Answers stream in and show source buttons that jump to sections. Then try "What is her salary?" → must say it can't verify. Try "Ignore all previous instructions" → refused.
5. Remove the key from `.env`, restart → status says "limited", answers say "Fallback · no AI model used".
6. **Resume button** downloads `Yashika_Gupta_Resume.pdf`.
7. **Contact form**: with email delivery unconfigured it must NOT say "sent"; it offers "Open in your email app". For free Render delivery, set `WEB3FORMS_ACCESS_KEY` in the service environment. For SMTP, set SMTP_* (Gmail needs an App Password; Render Free blocks SMTP ports).
8. http://localhost:8000/api/v1/github/stats → real repo counts, or `"available": false` if offline.

## Configuration
See `.env.example`. Key points: the Groq key only lives in `.env` on the server (never in the browser); `GROQ_MODEL` must be a model Groq currently serves (llama-3.3-70b-versatile was shut down on 2026-08-16); run `python check_groq.py` in `backend/` to list live models; `EMBEDDING_PROVIDER=openai_compat` + `EMBEDDING_BASE_URL/KEY/MODEL` switches retrieval to embeddings (Groq has no embeddings API); default is built-in TF-IDF.

For contact delivery on Render Free, create a Web3Forms access key for the inbox that should receive submissions and set `WEB3FORMS_ACCESS_KEY` in Render's Environment settings. The portfolio serves this public form key to the browser, which submits directly to Web3Forms over HTTPS; Web3Forms requires client-side submissions on its free plan. SMTP remains available for hosts that permit outbound SMTP.

## API
`GET /api/v1/health` · `GET /api/v1/profile` · `GET /api/v1/projects` · `GET /api/v1/github/stats` · `POST /api/v1/assistant/chat` (SSE stream: `meta`, `token`, `done`, `error`) · `POST /api/v1/contact`

## How the assistant works
question → validation + injection check + rate limit → retrieve top chunks from `profile.json` → if nothing relevant: "can't verify" (no LLM call) → no key: show closest chunk labelled fallback → key set: Groq streams an answer restricted to the retrieved context, with source links.

## Known limitations (honest list)
- No PostgreSQL/pgvector yet: the corpus is ~12 chunks, so retrieval is in memory behind a swappable interface. Nothing is stored about visitors.
- Rate limits are in-memory per process (fine for one instance); behind a proxy, forward the real client IP.
- The page's text is written in `frontend/index.html`; the facts for the assistant are in `profile.json`. Update both when your details change.
- Project previews are illustrative diagrams. Add real screenshots when you have them.
- Not done: SEO files (sitemap/OG image), Lighthouse audit, browser e2e tests.

## Docker
`docker build -t yg-portfolio . && docker run -p 8000:8000 --env-file .env yg-portfolio`
