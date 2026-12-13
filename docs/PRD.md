# PRD: AI Interview Coach (v2, MVP)

| | |
|---|---|
| Status | Draft v2 |
| Backend | Python 3.12, FastAPI, SQLite |
| Frontend | Next.js (JavaScript) and Tailwind CSS, based on the Stitch designs |
| AI | Groq API, writes the questions and scores the answers |
| Hosting | Render.com, two services (API and web) from one repo |

---

## 1. Overview

A candidate picks a **topic** from a dropdown and a **difficulty**. The app asks **6 questions** written by AI for that interview, one at a time. At the end, **Groq evaluates all the answers** and the candidate sees a **report**.

**Users:** students preparing for technical interviews.

### What changed from v1
| v1 | v2 (MVP) |
|----|----------|
| AI asks and reacts to every question | AI writes the questions and scores the answers |
| Free-text topic box | Dropdown of topics |
| In-memory sessions | SQLite sessions |
| Plain HTML/CSS/JS frontend | Next.js (JavaScript), placeholder for now |

### Later (not MVP)
- AI generates questions (behind the same `QuestionProvider` interface).
- AI feedback after each answer, and follow-up probing.
- Free-text topics.

### Non-goals (MVP)
Accounts or login, voice or video, interview history UI, large-scale concurrency.

---

## 2. Screens (built)

Screens marked *added* are suggestions beyond the original list.

| # | Screen | Route | Contents |
|---|--------|-------|----------|
| 1 | **Home** | `/` | What the product does, "Start practising" button, how it works in 3 steps |
| 2 | **Dashboard** | `/dashboard` | Quick start, resume unfinished interview, last few sessions, average score, weak topics |
| 3 | **Interview configuration** | `/interview/new` | Topic dropdown, difficulty, summary ("6 questions"), Start |
| 4 | **AI loading state** | (state) | Animated progress with messages. Used while preparing questions and while Groq scores |
| 5 | **Generated questions** | `/interview/[id]/questions` | The 6 selected questions, bookmark toggle on each, "Begin practice" |
| 6 | **Answer practice** | `/interview/[id]` | One question at a time: four options, or for DSA a code editor with autocomplete and a language switch. "Question 2 of 6", progress bar, elapsed time, bookmark |
| 7 | **Report** *added* | `/interview/[id]/report` | Score, Pass/Fail, strengths, improvements, topics to revise |
| 8 | **My interview sessions** | `/sessions` | List with topic, difficulty, date, status, score. Filter and sort. Resume or view |
| 9 | **Session review** *added* | `/sessions/[id]` | Each question with the answer given, the report, "Retry this interview" |
| 10 | **Bookmarks** | `/bookmarks` | Saved questions grouped by topic, remove, practise again |
| 11 | **Performance dashboard** | `/performance` | Score trend, average by topic and difficulty, pass rate, streak, most frequent topics to revise |
| 12 | **Past questions** *added* | `/questions` | Browse every question you have been asked, by topic and difficulty, and bookmark any |
| 13 | **Error, empty and not-found states** *added* | (states) | "No sessions yet", "No bookmarks yet", scorer busy + Retry, session not found |

**Navigation:** Home, Dashboard, New interview, My sessions, Bookmarks, Performance, Past questions. A top pill bar, which scrolls sideways on mobile.

**Flow:** Home → Dashboard → Configuration → Loading → Generated questions → Answer practice → Loading → Report → Sessions / Performance.

---

## 3. Functional Requirements

### 3.1 Question generation
- **Nothing is preset.** Groq writes 6 new questions when an interview starts.
- **Topics:** Python, SQL, Java, DSA, System Design. **Difficulties:** Easy, Medium, Hard.
- **Python, SQL, Java, System Design:** multiple choice, 4 options, shuffled by the server. Each has a concept and an explanation.
- **DSA:** coding problems with a function name, parameters and Java signature, from which the server builds starter code.
- The prompt lists up to 30 questions this browser has already seen on the topic, to avoid repeats.
- Output is schema-validated and retried once, then `502 questions_invalid`; no session is created.

### 3.2 Scoring
- Groq reviews and scores **every** interview. For multiple choice it is given the options, the candidate's choices and the answer key, and is asked to flag a wrong key.
- **Code is not executed.**
- Correct answers are never sent to the browser until all 6 questions are answered.

### 3.3 Rules
| ID | Rule |
|----|------|
| R1 | Topic must be one of the listed topics. Difficulty is exactly `Easy`, `Medium` or `Hard`. |
| R2 | An interview has **exactly 6 questions**, enforced by the server. |
| R3 | The report always has `score` (integer 0–100), `verdict` (`Pass`/`Fail`), and three lists: `strengths`, `improvements`, `revise_topics`. |
| R4 | The Groq API key lives only on the backend (environment variable). It never reaches the browser or the repository. |
| R5 | User text is always rendered as text, never as HTML. |
| R6 | The verdict is derived by the server from the score: `score >= 60` is Pass. |

### 3.4 Failure handling
| Failure | Server behaviour | What the user sees |
|---------|------------------|--------------------|
| Groq report is not valid JSON | Validate with Pydantic. Retry once. Then `502 report_invalid`. The interview stays finished, so the report can be retried. | "We couldn't build your report. Try again." + Retry |
| Groq busy (429/5xx/timeout) | Retry up to 2 times with backoff. Then `503 model_busy`. | "The scorer is busy. Please try again in a moment." + Retry |
| Groq key missing or rejected | `503 model_unavailable`, logged, details never returned. | "Scoring is unavailable right now." |
| Unknown session (expired, or the database was wiped) | `404 session_not_found` | "This interview wasn't found. Start a new one." |
| Invalid input | `422 validation_error` | Inline field error |
| Answer after the interview ended | `409 interview_finished` | "This interview has already ended." |
| Report requested too early | `409 interview_not_finished` | "Finish all 6 questions first." |

---

## 4. Architecture

```
Next.js (Render web service)
        │  JSON over HTTP  (NEXT_PUBLIC_API_URL)
        ▼
FastAPI (Render web service)
   ├── routes ── interview_service ── question_generator ── Groq API
   │                    │
   │                    ├── SessionStore (SQLite)
   │                    └── report_service ── GroqClient ── Groq API
   └── config (env vars)
```

Questions are generated once, when the interview starts, and stored with the session so they stay the same on refresh.

---

## 5. Folder Structure

```
Interview-AI-Coach/
├── docs/
│   └── PRD.md
├── render.yaml                    # Render Blueprint: API + web
├── .gitignore
├── .env.example
├── backend/
│   ├── requirements.txt
│   ├── pytest.ini
│   ├── app/
│   │   ├── main.py                # app, CORS, routers, error handlers
│   │   ├── core/
│   │   │   ├── config.py          # settings from env
│   │   │   └── errors.py          # AppError + JSON error handlers
│   │   ├── api/routes/
│   │   │   ├── health.py
│   │   │   ├── topics.py
│   │   │   └── interviews.py
│   │   ├── schemas/
│   │   │   ├── interview.py
│   │   │   └── report.py
│   │   ├── services/
│   │   │   ├── question_generator.py  # AI-written questions, validated
│   │   │   ├── interview_service.py
│   │   │   ├── report_service.py  # prompt, parse, validate, retry
│   │   │   └── groq_client.py     # Groq HTTP client, retry/backoff
│   │   ├── store/
│   │   │   └── sqlite_store.py
│   └── tests/
│       ├── conftest.py            # fake Groq client, temp DB
│       ├── test_topics.py
│       ├── test_interview_flow.py
│       └── test_report.py
└── frontend/                      # Next.js, JavaScript. Placeholder until designs arrive
    ├── package.json
    ├── next.config.js
    └── src/
        ├── app/
        │   ├── layout.js              # navigation shell
        │   ├── page.js                # Home
        │   ├── dashboard/page.js
        │   ├── interview/
        │   │   ├── new/page.js        # Configuration
        │   │   └── [id]/
        │   │       ├── page.js        # Answer practice
        │   │       ├── questions/page.js
        │   │       └── report/page.js
        │   ├── sessions/
        │   │   ├── page.js
        │   │   └── [id]/page.js       # Session review
        │   ├── bookmarks/page.js
        │   ├── performance/page.js
        │   ├── questions/page.js      # Past questions
        │   └── not-found.js
        ├── components/                # Nav, Loader, QuestionCard, ScoreGauge, charts, EmptyState
        └── lib/                       # API client, client id
```

---

## 6. API Specification

Base path: `/api/v1`. JSON bodies.

### `GET /health`
`200 {"status": "ok"}` (outside `/api/v1`, used by Render).

### `GET /topics`
```json
{ "topics": ["Python", "SQL", "Java", "DSA", "System Design"],
  "difficulties": ["Easy", "Medium", "Hard"],
  "questions_per_interview": 6 }
```

### `POST /interviews`
Request: `{ "topic": "Python", "difficulty": "Medium" }`

Response `201`:
```json
{ "session_id": "uuid", "topic": "Python", "difficulty": "Medium",
  "question_number": 1, "max_questions": 6,
  "question": { "type": "mcq", "text": "...", "options": ["...", "...", "...", "..."] } }
```
Errors: `422 validation_error`.

### `POST /interviews/{session_id}/answers`
Request, multiple choice: `{ "choice": 0 }` (0 to 3).
Request, DSA: `{ "code": "...", "language": "python" }` (`python`, `javascript` or `java`, max 10000 characters).

Response `200`: `{ "question_number", "max_questions", "finished", "question" }`, where `question` is null after the 6th answer.

A **question object** is `{ "type": "mcq" | "code", "text", "options", "starter" }`. It is used everywhere the API returns a question (start, answers, state), and never includes the correct option.

Once finished, `GET /interviews/{id}` adds `correct_choice` and `explanation` to each answered multiple choice question.
Errors: `404 session_not_found`, `409 interview_finished`, `422 validation_error`.

### `POST /interviews/{session_id}/report`
Idempotent: once generated, the stored report is returned.
```json
{ "score": 72, "verdict": "Pass",
  "strengths": ["..."], "improvements": ["..."], "revise_topics": ["..."] }
```
Errors: `404 session_not_found`, `409 interview_not_finished`, `502 report_invalid`, `503 model_busy`, `503 model_unavailable`.

### `GET /interviews/{session_id}`
Returns topic, difficulty, `question_number`, `max_questions`, `finished`, the current `question`, and the list of answered `{question, answer}` pairs (for page refresh).
Errors: `404 session_not_found`.

### Error shape
```json
{ "error": { "code": "model_busy", "message": "The scorer is busy. Please try again." } }
```

---

### Endpoints for the other screens (all send `X-Client-Id`)
| Endpoint | Used by |
|----------|---------|
| `POST /interviews` also returns all 6 `questions` | Generated questions |
| `GET /sessions` (status, score, dates) | Dashboard, My sessions |
| `GET /interviews/{id}` also returns the saved report | Session review |
| `DELETE /interviews/{id}` | My sessions |
| `GET /bookmarks`, `POST /bookmarks`, `DELETE /bookmarks/{id}` | Bookmarks |
| `GET /stats` (trend, averages, pass rate, streak, weak topics) | Dashboard, Performance |
| `GET /questions` | Past questions |

**Identity without login:** the browser creates a random id, keeps it in `localStorage`, and sends it as `X-Client-Id`. Sessions, bookmarks and stats are filtered by it (CORS must allow the header). History is per browser and is not secure user authentication.

---

## 7. Data Model (SQLite)

**sessions**
| Column | Type |
|--------|------|
| `id` | TEXT PK (UUID) |
| `topic` | TEXT |
| `difficulty` | TEXT |
| `questions` | TEXT (JSON list of the 6 chosen questions) |
| `answers` | TEXT (JSON list of answers so far) |
| `report` | TEXT (JSON, null until generated) |
| `created_at`, `updated_at` | TEXT (ISO timestamps) |

**Also:** a `client_id` column on `sessions`, and a `bookmarks` table (`id`, `client_id`, `topic`, `difficulty`, `question`, `created_at`, unique per client and question). Old sessions are kept (`session_ttl_days = 0`) so history and charts stay meaningful.

`finished` is derived: `len(answers) == 6`. The database path comes from `DATABASE_PATH`.

---

## 8. Security

- `GROQ_API_KEY` is read from the environment only. `.env` is git-ignored. `.env.example` holds no real values. On Render it is set as a secret environment variable.
- The backend never returns raw upstream errors or the key.
- CORS is restricted to `ALLOWED_ORIGINS`.
- Candidate answers are placed in the user message of the Groq prompt, clearly delimited, never in the system instructions. The reply is schema-validated regardless of its content, and the score is clamped to 0–100.
- All SQL uses parameter binding.
- The frontend renders text as React children, never `dangerouslySetInnerHTML`.

---

## 9. Hosting on Render

- **API service:** root `backend`, build `pip install -r requirements.txt`, start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, health check `/health`.
- **Web service:** root `frontend`, build `npm install && npm run build`, start `npm start`.
- Env vars: backend `GROQ_API_KEY`, `GROQ_MODEL`, `ALLOWED_ORIGINS`, `DATABASE_PATH`; frontend `NEXT_PUBLIC_API_URL`.
- **SQLite caveat:** a Render service's filesystem is wiped on every deploy or restart unless a persistent disk is attached. Persistent disks need a paid plan. On the free plan, sessions are lost on redeploy, and the "session not found" message covers that. With a disk, set `DATABASE_PATH` to the disk mount path (for example `/var/data/app.db`).

---

## 10. Milestones

| # | Milestone | Status |
|---|-----------|--------|
| 1 | Backend: SQLite, AI question generation, interview endpoints | Done |
| 2 | Groq scoring and report endpoint | Done, not yet run against the real API |
| 3 | Client id, sessions, bookmarks, stats, question browsing | Done |
| 4 | Frontend screens from section 2, connected to the API | Done |
| 5 | Run scoring with a real Groq key | Waiting for the key |
| 6 | Deploy to Render and check end to end | Not started |

---

## 11. UI Design Brief (for Google Stitch)

**Style:** calm, modern study tool. Light theme, generous whitespace, one indigo accent, rounded cards, readable sans-serif. Desktop first, works on mobile. All text on screen is plain text.

**App shell:** left sidebar (Dashboard, New interview, My sessions, Bookmarks, Performance, Past questions) and a content area. The Home page has a top bar instead.

1. **Home:** hero headline, one-line pitch, "Start practising" button, 3-step "how it works", topic cards.
2. **Dashboard:** greeting, stat tiles (interviews, average score, pass rate, streak), "Resume interview" card, recent sessions, weak topics, "New interview" button.
3. **Interview configuration:** topic cards or dropdown (Python, SQL, Java, DSA, System Design), Easy/Medium/Hard segmented control, summary panel, Start.
4. **AI loading state:** centred animation, rotating messages ("Picking your questions…", "Reading your answers…", "Writing your report…"), skeleton cards.
5. **Generated questions:** numbered list of 6 question cards with bookmark icons, "Begin practice".
6. **Answer practice:** progress bar, "Question 2 of 6", timer, question card with four options; for DSA, problem on the left and a code editor on the right. Submit, bookmark.
7. **Report:** circular score gauge, Pass (green) or Fail (red), strengths, things to improve, topic chips to revise.
8. **My sessions:** table or cards, filters (topic, difficulty, status), score badge, Resume/View/Delete.
9. **Session review:** report summary and an expandable list of question and answer pairs, "Retry".
10. **Bookmarks:** question cards grouped by topic, filter, remove, "Practise".
11. **Performance:** score trend line chart, average by topic bar chart, pass rate, streak, most common revision topics.
12. **Past questions:** topic tabs, difficulty filter, searchable list with bookmark icons.
13. **States:** empty (no sessions, no bookmarks, no data for charts), error banner with Retry, session not found, 404.

---

## 12. Open Questions

1. Which Groq model should be the default? The model name is configurable via `GROQ_MODEL`.
2. Is a Pass threshold of 60 right, or should it vary by difficulty?
3. Will you upgrade Render to a plan with a persistent disk? Without it, sessions, bookmarks and performance history are erased on every deploy.
4. Is per-browser history (no login) enough, or do you want accounts?

---

## 13. Resume Reviewer

**Screen:** `/resume`. Upload, loading, then result.

**`POST /api/v1/resume/review`** (multipart field `file`, header `X-Client-Id`) returns `ats_score`, `categories`, `summary`, `strengths` and `fixes` (`section`, `issue`, `fix`, `priority`, optional `before` and `after`).

| Rule | Detail |
|---|---|
| Files | PDF (up to 5 pages), DOCX or TXT; 2 MB; 200 to 12,000 characters of text |
| Score | Groq scores formatting, structure, impact, clarity and keywords; the server weights them 20/20/30/20/10 |
| Honesty | The prompt forbids new skills or facts, and `guard.py` also removes suggestions and rewrites that introduce them |
| Privacy | Nothing is stored; emails and phone numbers are redacted before the model sees the text |
| Errors | `413 file_too_large`, `415 unsupported_file`, `422 resume_unreadable`, `422 not_a_resume`, `502 review_invalid`, `503 model_busy` / `model_unavailable` |

**Design:** the feature lives in `backend/app/resume/`, one responsibility per file. New file formats are added as new extractors, and the reviewer depends on a language model interface rather than on Groq.

**Limits:** the score is an estimate and is not matched against a job description. The fabrication check is a heuristic.

---

## 14. Negotiation Coach

**Screens:** `/negotiate` (setup), `/negotiate/{id}` (conversation, then feedback).

**Scenarios:** a raise with your manager, or a new job offer with a recruiter. **Difficulty:** Easy, Medium, Hard.

| API (under `/api/v1/negotiations`) | Does |
|---|---|
| `POST /` | Start: `scenario`, `role`, `currency`, `current_salary`, `target_salary`, `background`, `difficulty` |
| `GET /{id}` | Current state |
| `POST /{id}/messages` | Your reply; returns the AI's answer |
| `POST /{id}/feedback` | Ends the practice and reviews it |
| `POST /transcribe` | Audio (up to 5 MB) to text, using Groq `whisper-large-v3-turbo` |

**Rules**
- At most 8 replies.
- The server picks a hidden budget ceiling from the difficulty (never above +60%). The AI may not exceed it or lower an offer; a reply that does is rejected and retried.
- The ceiling is revealed only in the feedback.
- Score = average of preparation, anchoring, justification, confidence and closing. Money won is computed by the server.
- Audio is not stored. Transcripts are stored with the practice in SQLite (table `negotiations`), which is wiped on redeploy on the free plan.
- The coach is told never to advise lying or inventing competing offers.

**Design:** `backend/app/negotiation/`, one responsibility per file. Scenarios are data (`scenarios.py`); the model, transcriber and repository are injected.

---

## 15. Sign-in and Saved Progress

**Off by default.** `AUTH_ENABLED=true` turns it on (needs `GOOGLE_CLIENT_ID` and `SESSION_SECRET`); every data route then needs `Authorization: Bearer <session>`, and `X-Client-Id` no longer identifies anyone.

**Flow:** `/login` shows Google's button, the browser gets a signed ID token, `POST /api/v1/auth/google` checks its signature, audience, issuer and expiry, and returns the app's own 30-day session. `GET /api/v1/auth/config` tells the frontend whether sign-in is on.

**Owner id:** `google:<sub>`, stored where the anonymous browser id used to be. Name and email stay in the session token and are not stored in the database.

**Migration:** on sign-in, that browser's anonymous history moves to the account.

**Storage:** Postgres at `DATABASE_URL` when `POSTGRES_ENABLED=true`, otherwise SQLite at `DATABASE_PATH`. Resume reviews are still not saved.

**Limits:** signing out only removes the session from that browser; changing `SESSION_SECRET` signs everyone out.
