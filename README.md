# BriefReady

BriefReady turns an unstructured client request into an evidence-led project brief / software requirements specification (SRS).

## What it does

1. **Intake** — paste a client request and select Website, App, Service, or automatic detection.
2. **Review** — inspect confirmed, unclear, and missing project details, plus extracted signals such as dates, numbers, URLs, and emails.
3. **Clarify** — answer prioritized questions; skip uncertain decisions without inventing answers.
4. **Generate** — create an editable brief with requirement IDs, evidence sources, priorities, acceptance criteria, a deliverables checklist, and open client questions.
5. **Save and restore** — drafts autosave in the current browser. Named projects can be saved locally, reopened, deleted, exported as JSON backup, and restored from backup.
6. **Export** — copy the brief as Markdown or download a Markdown file; use the browser print dialog to save the rendered brief as PDF.

## Architecture

- Frontend: React 19, Vite, Tailwind CSS, Lucide icons.
- Backend: Flask API with Pydantic request/response validation.
- Analysis: deterministic rule-based fallback, optionally enhanced by xAI structured output.
- Storage: browser `localStorage`; no server-side project database or user account system is currently included.

## Requirements

- Python 3.10+
- Node.js 20+
- npm

## Run locally

### 1. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env
# Optional: add your own XAI_API_KEY to backend/.env for AI mode.
python app.py
```

The API starts at `http://127.0.0.1:5000`.

### 2. Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL shown in the terminal (normally `http://localhost:5173`).

### 3. Production build

```bash
cd frontend
npm run build
```

The Flask application serves `frontend/dist` when it exists. For production, use a production WSGI server and HTTPS; do not use Flask's development server.

## Configuration

Copy `backend/.env.example` to `backend/.env`.

| Variable | Purpose | Default |
|---|---|---|
| `XAI_API_KEY` | Enables optional xAI model calls | empty (offline mode) |
| `PORT` | Backend port | `5000` |
| `HOST` | Bind address | `127.0.0.1` |
| `FLASK_DEBUG` | Flask debug mode | `0` |
| `CORS_ORIGINS` | Comma-separated allowed browser origins | localhost Vite origins |
| `MAX_CONTENT_LENGTH` | Maximum request body in bytes | `262144` |
| `RATE_WINDOW_SECONDS` | Rate-limit window | `60` |
| `RATE_LIMIT_PER_WINDOW` | Requests per IP per window | `30` |

Never commit `.env` or share API keys. The project archive intentionally excludes local secrets and virtual environments.

## API

- `GET /api/health` — health and AI/offline mode.
- `GET /api/categories` — question banks by project category.
- `POST /api/analyze` — accepts `{ "request": "...", "category": "auto|website|app|service" }`.
- `POST /api/srs` — accepts request, category, analysis, answers, and request-derived answers; returns an SRS object.

The API validates payload size and shape, limits answer lengths, restricts CORS by configured origins, and applies a lightweight in-process rate limiter.

## Tests

```bash
cd backend
python -m unittest discover -s tests -v
```

## Important limitations

- Saved projects are stored only in the browser that created them. Clearing browser data removes local projects; use Backup regularly to preserve them.
- The rate limiter is process-local and is not a substitute for a shared Redis-backed limiter behind a production deployment.
- There is no authentication, multi-user collaboration, cloud sync, or server-side project database yet.
- AI output can fail or be unavailable; the deterministic rules engine is used as a fallback.
- Review generated requirements with the client before treating the document as an agreed specification.
