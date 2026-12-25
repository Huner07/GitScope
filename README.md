# GitScope — GitHub Repository Intelligence

A full-stack repository analytics dashboard. Paste a public GitHub repository URL to inspect project metadata, commit activity, contributors, issue/PR statistics, inactivity, and a transparent repository health score.

## Features
- GitHub REST API integration with optional personal access token
- Commit activity timeline and recent commit feed
- Contributor leaderboard and most-active contributors
- Open/closed issue and pull request metrics
- Inactivity warning based on the latest push (90-day threshold)
- Explainable 0–100 health score with visible component weights
- SQLite stores the latest analysis per repository
- React + Recharts dashboard; FastAPI backend

## Stack
React, Vite, Recharts, Python, FastAPI, GitHub REST API, SQLite.

## Run locally

### Requirements
- Python 3.10+
- Node.js 18+
- Git

### 1. Backend
Open a terminal in the project folder:
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env   # Windows
# macOS/Linux: cp .env.example .env
```
Optional: create a GitHub personal access token with public repository read access and put it in `GITHUB_TOKEN` in `backend/.env`. Do not commit this file.
```bash
uvicorn main:app --reload --port 8000
```
Backend docs: http://127.0.0.1:8000/docs

### 2. Frontend (new terminal)
```bash
cd frontend
npm install
# Copy .env.example to .env (Windows: copy .env.example .env)
npm run dev
```
Open the local URL Vite prints (normally http://localhost:5173).

## API
- `GET /api/health` — service health check
- `POST /api/analyze` — JSON body: `{"url":"https://github.com/owner/repo"}`
- `GET /api/history` — latest analyzed repository names and timestamps

## Health score methodology
The score is a transparent heuristic, not an official GitHub metric:
| Metric | Weight | Rule |
|---|---:|---|
| Recent activity | 30 | Based on days since last push; declines to zero at 180 days |
| Contributor diversity | 20 | 2 points per contributor, capped at 10 |
| Issue closure | 20 | Closed issues divided by sampled issues; no issues = full points |
| PR throughput | 20 | Merged or closed PRs divided by sampled PRs; no PRs = full points |
| Commit volume | 10 | Up to 100 commits in the last year |

Grades: 80–100 Healthy, 60–79 Good, 40–59 Needs attention, 0–39 At risk. A repository is flagged inactive after 90 days without a push.

## Data limitations
GitHub unauthenticated API requests are rate-limited. A token raises the limit. To keep the demo responsive, this project samples up to 300 commits, 200 contributors, and 300 issues/PRs. Commit activity covers the last year. The score should be interpreted as a heuristic, not a definitive assessment of code quality or maintainability. GitHub may return partial histories for very large repositories.

## Deployment

### Backend on Render
1. Push this repository to GitHub.
2. In Render, create **New → Web Service**, connect the repository.
3. Set **Root Directory** to `backend`.
4. Build command: `pip install -r requirements.txt`
5. Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
6. Add environment variables: `GITHUB_TOKEN` (optional), `FRONTEND_ORIGIN` (your deployed Vercel URL).
7. Deploy and copy the Render service URL.

Note: Render's local filesystem may be ephemeral on free instances, so SQLite history can reset after redeploy/restart. For durable production persistence, use a Render persistent disk or managed database.

### Frontend on Vercel
1. Import the same GitHub repository into Vercel.
2. Set **Root Directory** to `frontend`.
3. Framework preset: Vite.
4. Add environment variable `VITE_API_URL` with your Render backend URL (no trailing slash).
5. Deploy. Add the Vercel domain to backend `FRONTEND_ORIGIN` on Render and redeploy the backend.

## Resume bullet (edit to match your actual work)
**GitScope | React, Python, FastAPI, GitHub REST API, Recharts, SQLite**
- Built a full-stack GitHub repository analytics dashboard that visualizes commit trends, contributor activity, and issue/PR metrics using the GitHub REST API.
- Designed an explainable 100-point repository health score and 90-day inactivity detection using transparent activity and collaboration metrics.
- Implemented a FastAPI backend with SQLite persistence and a responsive React dashboard with interactive Recharts visualizations.
