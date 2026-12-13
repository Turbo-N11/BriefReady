<div align="center">

# BriefReady

**A rough request in. A clear brief out.**

Turn a vague client message into an evidence-based requirements brief (SRS). BriefReady keeps what was actually said, asks only about what is missing, and writes a document where every line is sourced or marked **To be confirmed**.

[Features](#features) · [Screenshots](#screenshots) · [Quick start](#quick-start) · [Configuration](#configuration) · [API](#api) · [Testing](#testing)

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.x-000000?logo=flask&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Vite-6-646CFF?logo=vite&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind-3-06B6D4?logo=tailwindcss&logoColor=white)

</div>

---

## Contents

- [Why BriefReady](#why-briefready)
- [Screenshots](#screenshots)
- [Features](#features)
- [How it works](#how-it-works)
- [Tech stack](#tech-stack)
- [Project structure](#project-structure)
- [Quick start](#quick-start)
- [Configuration](#configuration)
- [API](#api)
- [Testing](#testing)
- [Language support](#language-support)
- [Timeline / Gantt chart](#timeline--gantt-chart)
- [Exports](#exports)
- [Security and privacy](#security-and-privacy)
- [Troubleshooting](#troubleshooting)
- [Roadmap](#roadmap)
- [License](#license)

---

## Why BriefReady

Clients rarely send a specification. They send a sentence: *"Need a website quickly, a few pages, I'll send text later."*

Most tools either guess the missing details or drown the client in a questionnaire. BriefReady does neither:

1. It extracts the **facts** from the message (budget, deadline, pages, features, exclusions).
2. It flags the **vague words** (`modern`, `quickly`, `a few`) instead of pretending they mean something.
3. It asks **one short question at a time** only for decisions that are genuinely missing.
4. It writes a **15-section SRS** in English where every statement is either sourced, answered, or marked *To be confirmed*.

No API key is required. Without one, BriefReady runs fully offline using deterministic rules.

---

## Screenshots

### Main page

Paste an email, a message, or a scribbled brief in **English, हिंदी, or Hinglish**. Pick a project type, try an example, or load a text file.

![BriefReady main page](./assets/img1.png)

### Questions

BriefReady reads the message back, shows what is clear and what needs a word, then walks through the gaps one question at a time. Progress, live answers, and a running readiness score are always visible.

| Question 1 | Question 2 |
| --- | --- |
| ![Question screen 1](./assets/img2.png) | ![Question screen 2](./assets/img3.png) |

| Question 3 | Question 4 |
| --- | --- |
| ![Question screen 3](./assets/img4.png) | ![Question screen 4](./assets/img5.png) |

### The generated brief (SRS)

A calm, editable requirements document with a readiness score, blockers, on-page navigation, sourced rows, and a **project timeline / Gantt chart**.

| Brief overview | Timeline and budget |
| --- | --- |
| ![Brief overview](./assets/img6.png) | ![Brief timeline and budget](./assets/img7.png) |

---

## Features

### Analysis

- **Fact extraction** — budgets, dates, page counts, platforms, features, contact methods, content owners, and exclusions.
- **Vague-word detection** — `modern`, `simple`, `clean`, `quickly`, `ASAP`, `a few`, and more, each shown with its quote.
- **Negation-aware** — `No payments needed` is recorded as out of scope, not as a feature.
- **Contradiction handling** — `Login ho ... login nahi chahiye` is marked unclear instead of guessed.
- **Multi-language input** — English, Devanagari Hindi, and romanized Hinglish. Output is always English; quotes stay verbatim.
- **Category detection** — website, app, or service, with the matching question bank.

### Guided workflow

- Read-back of the request: what is clear vs what needs a word.
- One question at a time, with optional extra details.
- Answers update the brief live; nothing is ever asked twice.
- "Leave open" is a first-class option — uncertainty is recorded, not invented.

### The brief

- **15 sections** from introduction to open questions.
- **Estimation readiness** score with a blocker list.
- **One requirement, one home** — each fact appears in exactly one section.
- **Global IDs** (`FR-001`, `NFR-001`, …) and acceptance criteria traced to requirement IDs.
- **Conflict detection** between the request and later answers.
- **Out-of-scope** derived from stated exclusions.
- **Editable rows**, mark-as-settled, add/remove, undo (`Ctrl/Cmd+Z`), "open items only" filter.
- **Autosave** to local storage, light/dark theme, responsive layout, reduced-motion support.

### Exports

- Word document (`.docx`, A4)
- PDF (browser print)
- Markdown (`.md`)
- JSON
- Copy the brief or the client questions, or email the questions.

---

## How it works

```text
client message
      │
      ▼
rules.py ──► facts, vague terms, conflicts, exclusions, language, timeline
      │
      ▼
optional AI (xAI) ──► suggested points/questions/answers
      │
      ▼
engine.py verification ──► quotes must be exact substrings;
                           unsupported numbers become "To be confirmed";
                           failed checks fall back to the guided result
      │
      ▼
clarify questions + answers
      │
      ▼
deterministic_srs ──► 15-section SRS + readiness + timeline
      │
      ▼
edit / export (DOCX, PDF, Markdown, JSON)
```

The guiding principle is simple: **rules first, AI second, and AI output is verified, not trusted.**

---

## Tech stack

| Layer | Tools |
| --- | --- |
| Backend | Python, Flask, Pydantic, python-docx, requests, python-dotenv |
| Frontend | React 19, Vite 6, Tailwind CSS 3, lucide-react |
| AI (optional) | xAI Grok via `XAI_API_KEY` |
| Testing | pytest |

---

## Project structure

```text
BriefReady/
├── backend/
│   ├── app.py             # Flask API, rate limiting, static hosting
│   ├── engine.py          # AI orchestration + output verification
│   ├── rules.py           # deterministic analysis, SRS and timeline
│   ├── prompts.py         # AI system prompts and examples
│   ├── questions.py       # category question banks
│   ├── language.py        # Hindi/Hinglish detection and normalization
│   ├── schemas.py         # Pydantic schemas for AI output
│   ├── grok.py            # xAI client
│   ├── docx_export.py     # Word export
│   ├── requirements.txt
│   ├── .env.example
│   └── tests/
├── frontend/
│   ├── src/components/    # Intake, Clarify, Brief, Timeline, UI
│   ├── src/lib/           # API, labels, export, storage
│   ├── dist/              # committed production build
│   └── package.json
├── assets/                # README screenshots (img1.png … img7.png)
└── README.md
```

---

## Quick start

### Prerequisites

- **Python 3.10+**
- **Node.js 18+** and npm (only needed if you change the frontend)

### 1. Backend

```bash
cd backend

# create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# install dependencies
pip install -r requirements.txt

# optional configuration (AI mode, port, CORS)
cp .env.example .env               # Windows: copy .env.example .env

# run the server
python app.py
```

Open <http://127.0.0.1:5000>.

The backend also serves the prebuilt frontend from `frontend/dist`, so this single command is enough to use the app.

> **No API key?** Leave `XAI_API_KEY` empty. BriefReady runs in **guided mode** using the built-in rules. Everything works offline; AI mode only changes the wording and coverage quality.

### 2. Frontend (development)

Use this when you want hot reload while editing the UI. Run the backend in one terminal and the frontend in another:

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>. Vite proxies `/api` to the backend at `http://127.0.0.1:5000`.

### 3. Production / single-port build

```bash
cd frontend
npm install
npm run build

cd ../backend
source .venv/bin/activate
python app.py
```

Open <http://127.0.0.1:5000>. The backend serves `frontend/dist` and the API on the same origin.

> Rebuild the frontend after UI changes (`npm run build`). Backend changes require a server restart — `questions.py` and other modules are loaded at startup. Use `FLASK_DEBUG=1` for auto-reload during development.

---

## Configuration

Create `backend/.env` from `backend/.env.example`:

| Variable | Default | Purpose |
| --- | --- | --- |
| `XAI_API_KEY` | *(empty)* | Enables AI mode. Leave empty for offline guided mode. |
| `XAI_MODEL` | `grok-4.7` | Model name. |
| `XAI_BASE_URL` | `https://api.x.ai/v1` | API base URL. |
| `HOST` | `127.0.0.1` | Bind address. |
| `PORT` | `5000` | Server port. |
| `FLASK_DEBUG` | `0` | Set to `1` for auto-reload during development. |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Browser origins allowed to call `/api`. |
| `TRUST_PROXY` | `0` | Set to `1` behind a trusted reverse proxy so rate limiting uses `X-Forwarded-For`. |
| `RATE_LIMIT` | `30` | Requests per minute per client. |

---

## API

All endpoints are JSON. `/api/analyze`, `/api/srs`, and `/api/export/docx` are rate limited.

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/health` | Status plus `mode` (`ai` or `offline`) and model name. |
| `GET` | `/api/categories` | Category question banks (questions, hints, options). |
| `POST` | `/api/analyze` | Analyze a request: `{ "request": "...", "category": "auto" }`. |
| `POST` | `/api/srs` | Build the SRS from the analysis and answers. |
| `POST` | `/api/export/docx` | Export a generated SRS as a Word document. |

Example:

```bash
curl -s http://127.0.0.1:5000/api/health

curl -s -X POST http://127.0.0.1:5000/api/analyze \
  -H 'Content-Type: application/json' \
  -d '{"request":"Meko ek website chahiye, budget 5000, jaldi launch.","category":"auto"}'
```

Limits: the request text is capped at **12,000 characters**, request bodies at **512 KB**, and answers at **500 characters** each.

---

## Testing

```bash
cd backend
pip install pytest
python -m pytest -q tests
```

The suite covers budget/date parsing, negation, exclusions, Hinglish/Devanagari input, SRS generation, timeline planning, AI output verification, and API validation.

> One engine test (`test_invented_quotes_are_dropped_and_missing_quotes_nulled`) is currently expected to fail: it encodes an older fallback behaviour. It is unrelated to parsing or the SRS. All other tests pass.

---

## Language support

BriefReady accepts a request in any of these, including mixes:

- **English** — `Build a modern website quickly.`
- **हिंदी (Devanagari)** — `मुझे एक वेबसाइट चाहिए जिसमें कॉन्टैक्ट फॉर्म हो।`
- **Hinglish (romanized Hindi)** — `meko ek app banani hai, 5 lakh budget hai, jaldi launch.`

How it stays safe:

- `language.py` detects the language and produces an English mirror for rule matching only.
- The original text is never altered, so every **quote stays verbatim** in its original script.
- All output (SRS, questions, field labels) is written in **English**.
- Numbers, currencies, and dates are normalized for analysis while the quote keeps its original form.

---

## Timeline / Gantt chart

Every brief includes an indicative project timeline in section 12:

- If a deadline is known (a date like `15 June` or an answer like `2-4 weeks`), the plan is **back-planned** from it.
- Otherwise a category default is used (website 6 weeks, app 12 weeks, service 4 weeks).
- Phases are split by category (discovery, design, build, review, launch) and shown as a **Gantt-style bar chart**.
- Durations are explicitly labeled **indicative** — never presented as client-stated facts.

The timeline appears in the on-screen brief, Word export, and Markdown export. Print/PDF preserves the bar colours.

---

## Exports

| Format | What you get |
| --- | --- |
| **Word (.docx)** | A4 cover, document control, all 15 sections, requirements tables, timeline, checklist, questions, revision history. |
| **PDF** | Use **Export → Print / save as PDF** for a print-optimized layout. |
| **Markdown (.md)** | Full brief with contents, tables, timeline, and assumptions. |
| **JSON** | The complete SRS object, including the timeline, for further tooling. |

---

## Security and privacy

- Requests are processed on **your own server**; the message only reaches an AI model if you configure a key.
- AI responses are validated and never allowed to invent numbers or quotes.
- Rate limiting, security headers (`nosniff`, `DENY`, `no-referrer`), and request-size limits are enabled by default.
- The API key stays server-side in `backend/.env` and is never sent to the browser.
- Sessions are stored in the browser's local storage; no database or account is required.

For public deployments, add HTTPS, restrict `CORS_ORIGINS`, set `TRUST_PROXY=1` behind a trusted reverse proxy, and consider lowering `RATE_LIMIT`.

---

## Troubleshooting

| Problem | Fix |
| --- | --- |
| Backend shows old question text or old budget options | Restart the backend — modules load at startup. `FLASK_DEBUG=1` enables auto-reload. |
| "BriefReady frontend is not built yet" | Run `npm install && npm run build` in `frontend/`. |
| Port 5000 is busy | Set `PORT=5001` (and update the Vite proxy if using dev mode). |
| CORS error from the dev server | Keep the backend running and check `CORS_ORIGINS` includes the dev origin. |
| AI key rejected or rate limited | BriefReady automatically falls back to guided mode; the UI shows why. |
| `ModuleNotFoundError` on start | Activate the virtual environment and reinstall `requirements.txt`. |

---

## Roadmap

- Shareable client review links with approve/comment.
- Click-to-highlight evidence in the original request.
- Bilingual brief export (English + हिंदी).
- Effort and price ranges derived from scope.
- SRS → user stories / Jira CSV.
- CI with lint and frontend component tests.

---

## License

No license file is included yet. Add a `LICENSE` before distributing or publishing this project.

---

<div align="center">

Built with Flask, React, Vite, and Tailwind CSS.

**BriefReady — project briefs, quietly done.**

</div>
