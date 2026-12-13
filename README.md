# AI Interview Coach

Practise technical interviews with AI. Pick a topic and a difficulty, answer six freshly written questions, and get a score with feedback on what to revise.

## Try it

**https://interview-coach-web-zuy8.onrender.com**

The site runs on Render's free plan, so:

- The first visit after a quiet period can take 50 seconds or more while the server wakes up.
- Without the setup below, no sign-in is needed: history is tied to your browser and erased when the server restarts.

## How it works

1. Choose a topic: **Python, SQL, Java, DSA or System Design**.
2. Choose **Easy, Medium or Hard**.
3. Answer 6 questions written by AI for your interview.
   - Python, SQL, Java and System Design are multiple choice.
   - DSA questions are coding problems, with a code editor and autocomplete for Python, JavaScript and Java.
4. Get a report: a score out of 100, Pass or Fail (60 or more passes), strengths, things to improve and topics to revise.

### Resume reviewer

Upload a resume (PDF, DOCX or TXT, up to 2 MB) on the **Resume** page to get an ATS score out of 100 and a prioritised list of fixes. Suggestions reword what is already there; they don't ask you to add skills you don't have. The file isn't stored, and email addresses and phone numbers are removed before it is sent to Groq.

### Negotiation coach

On the **Negotiate** page, practise asking your manager for a raise, or negotiating a new job offer with a recruiter. Speak your reply, check the text, and send it; the AI answers in text and aloud. The other side has a hidden budget. At the end you get a score, how much of the available increase you won, better lines to use and tactics for next time.

Voice needs microphone access; you can type instead.

You can also review past sessions, bookmark questions and track your performance over time.

AI can be wrong, including about which answer is correct. Code is reviewed by reading it, not by running it.

## Tech stack

| Part | Technology |
|---|---|
| Frontend | Next.js (JavaScript), Tailwind CSS, CodeMirror |
| Backend | Python, FastAPI |
| Database | SQLite |
| AI | Groq API (`openai/gpt-oss-120b` by default) |
| Hosting | Render |

## Run locally

You need Python 3.12 or newer, Node.js 20.9 or newer, and a [Groq API key](https://console.groq.com/keys).

```bash
git clone https://github.com/sboorela8499/Interview-AI-Coach.git
cd Interview-AI-Coach
cp .env.example .env
```

Add your key to `.env` as `GROQ_API_KEY`. Then start the backend:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

In a second terminal, from the project folder, start the frontend:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000. The API documentation is at http://localhost:8000/docs.

## Tests

With the backend virtual environment active:

```bash
cd backend
pytest
```

The tests use a stand-in for Groq, so they need no API key.

## Configuration

| Variable | Used by | Purpose |
|---|---|---|
| `GROQ_API_KEY` | Backend | Required to generate and score interviews. Never commit it. |
| `GROQ_MODEL` | Backend | Groq model to use |
| `ALLOWED_ORIGINS` | Backend | Frontend URLs allowed to call the API, comma-separated |
| `DATABASE_PATH` | Backend | SQLite file location |
| `AUTH_ENABLED` | Backend | `true` requires Sign in with Google (default `false`) |
| `POSTGRES_ENABLED` | Backend | `true` uses Postgres (default `false`) |
| `DATABASE_URL` | Backend | Postgres URL |
| `GOOGLE_CLIENT_ID` | Backend | Google OAuth client ID |
| `SESSION_SECRET` | Backend | Signs sign-in sessions. Never commit it. |
| `NEXT_PUBLIC_API_URL` | Frontend | Backend URL. Read at build time |

## Deploy on Render

[`render.yaml`](render.yaml) defines both services. In Render, create a **Blueprint** from this repository, then set `GROQ_API_KEY`, `ALLOWED_ORIGINS` and `NEXT_PUBLIC_API_URL`. Pushes to `main` redeploy automatically.

## Sign in with Google and keep progress

Both are optional and off by default, each with its own switch on the API service:

| Switch | `false` (default) | `true` also needs |
|---|---|---|
| `AUTH_ENABLED` | No login page | `GOOGLE_CLIENT_ID`, `SESSION_SECRET` |
| `POSTGRES_ENABLED` | SQLite file | `DATABASE_URL` |

If a switch is `true` and something it needs is missing, the API refuses to start and Render keeps the previous version running.

1. **Google client ID.** In the [Google Cloud Console](https://console.cloud.google.com/apis/credentials), set up the OAuth consent screen (External, then publish it), and create an **OAuth client ID** of type **Web application**. Add your site's URL and `http://localhost:3000` under **Authorized JavaScript origins**. No redirect URI or client secret is needed.
2. **Permanent database.** Render's free plan erases local files on every restart. Create a hosted Postgres (for example a free [Neon](https://neon.tech) project) and copy its connection URL.
3. On the API service, add the values and set the switches to `true`. `SESSION_SECRET` is 32 or more random characters; the Blueprint generates one.

Once `AUTH_ENABLED` is `true`, every page asks you to sign in. History made in a browser before signing in moves to the first account that signs in there, if it is still in the database.

## Project layout

```
backend/    FastAPI app and tests
frontend/   Next.js app
docs/       Product requirements (PRD.md)
```
