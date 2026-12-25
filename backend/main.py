import os, re, sqlite3, json, hashlib
from datetime import datetime, timezone
from urllib.parse import urlparse
from typing import Optional
import requests
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl

load_dotenv()
app = FastAPI(title="GitScope API", version="1.0.0")
origins = [x.strip() for x in os.getenv("FRONTEND_ORIGIN", "http://localhost:5173").split(",")]
app.add_middleware(CORSMiddleware, allow_origins=origins + ["https://*.vercel.app"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

DB_PATH = os.getenv("DATABASE_PATH", "./gitscope.db")
GITHUB_API = "https://api.github.com"
TOKEN = os.getenv("GITHUB_TOKEN", "").strip()

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""CREATE TABLE IF NOT EXISTS analyses (
        repo TEXT PRIMARY KEY, analyzed_at TEXT NOT NULL, payload TEXT NOT NULL
    )""")
    return conn

class AnalyzeRequest(BaseModel):
    url: HttpUrl

def parse_repo(url: str):
    parsed = urlparse(str(url))
    if parsed.hostname not in ("github.com", "www.github.com"):
        raise HTTPException(400, "Please enter a github.com repository URL.")
    parts = [p for p in parsed.path.strip("/").split("/") if p]
    if len(parts) < 2:
        raise HTTPException(400, "URL must look like https://github.com/owner/repository")
    owner, repo = parts[0], parts[1].removesuffix(".git")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", owner) or not re.fullmatch(r"[A-Za-z0-9_.-]+", repo):
        raise HTTPException(400, "Invalid owner or repository name.")
    return owner, repo

def gh(path, params=None):
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    response = requests.get(f"{GITHUB_API}{path}", headers=headers, params=params, timeout=25)
    if response.status_code == 404:
        raise HTTPException(404, "Repository not found, or it is private.")
    if response.status_code == 403 and response.headers.get("X-RateLimit-Remaining") == "0":
        raise HTTPException(429, "GitHub API rate limit reached. Add a GitHub token to backend/.env and try again.")
    if response.status_code >= 400:
        raise HTTPException(response.status_code, f"GitHub API error: {response.text[:250]}")
    return response.json()

def paged(path, params=None, pages=3):
    output = []
    for page in range(1, pages + 1):
        data = gh(path, {**(params or {}), "per_page": 100, "page": page})
        if not data: break
        output.extend(data)
        if len(data) < 100: break
    return output

def iso_date(value):
    if not value: return None
    try: return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError: return None

def analyze(owner, repo):
    full = f"{owner}/{repo}"
    info = gh(f"/repos/{full}")
    commits = paged(f"/repos/{full}/commits", {"since": (datetime.now(timezone.utc).replace(year=datetime.now(timezone.utc).year-1)).isoformat()}, pages=3)
    contributors = paged(f"/repos/{full}/contributors", pages=2)
    issues = paged(f"/repos/{full}/issues", {"state":"all"}, pages=3)
    prs = paged(f"/repos/{full}/pulls", {"state":"all"}, pages=3)

    # The issues endpoint also returns PRs. Exclude them for issue-only counts.
    issue_only = [i for i in issues if "pull_request" not in i]
    open_issues = sum(1 for i in issue_only if i.get("state") == "open")
    closed_issues = len(issue_only) - open_issues
    open_prs = sum(1 for p in prs if p.get("state") == "open")
    closed_prs = sum(1 for p in prs if p.get("state") == "closed" and not p.get("merged_at"))
    merged_prs = sum(1 for p in prs if p.get("merged_at"))

    activity = {}
    for c in commits:
        author = (c.get("author") or {}).get("login") or (c.get("commit",{}).get("author",{}).get("name")) or "Unknown"
        activity[author] = activity.get(author, 0) + 1
    top = sorted([{"login": k, "commits": v} for k,v in activity.items()], key=lambda x: x["commits"], reverse=True)[:8]
    recent_commits = []
    for c in commits[:30]:
        commit = c.get("commit", {})
        recent_commits.append({
            "sha": c.get("sha","")[:7],
            "message": (commit.get("message") or "").splitlines()[0][:120],
            "author": (c.get("author") or {}).get("login") or commit.get("author",{}).get("name") or "Unknown",
            "date": commit.get("author",{}).get("date"),
            "url": c.get("html_url")
        })

    pushed = iso_date(info.get("pushed_at"))
    days_inactive = (datetime.now(timezone.utc) - pushed).days if pushed else 9999
    inactive = days_inactive >= 90
    # Transparent 0–100 score. Each component and weight is returned to the UI.
    activity_score = max(0, 30 - min(days_inactive, 180) / 6) # 30 points
    contributor_score = min(len(contributors), 10) * 2       # 20 points
    issue_total = open_issues + closed_issues
    issue_score = 20 if issue_total == 0 else min(20, (closed_issues / issue_total) * 20)
    pr_total = open_prs + closed_prs + merged_prs
    pr_score = 20 if pr_total == 0 else min(20, ((merged_prs + closed_prs) / pr_total) * 20)
    commit_score = min(len(commits), 100) / 100 * 10          # 10 points
    score = round(activity_score + contributor_score + issue_score + pr_score + commit_score)
    score = max(0, min(100, score))
    if score >= 80: grade = "Healthy"
    elif score >= 60: grade = "Good"
    elif score >= 40: grade = "Needs attention"
    else: grade = "At risk"

    months = {}
    for c in commits:
        date = iso_date(c.get("commit",{}).get("author",{}).get("date"))
        if date:
            key = date.strftime("%Y-%m")
            months[key] = months.get(key, 0) + 1
    timeline = [{"month": k, "commits": v} for k,v in sorted(months.items())]
    contributor_rows = []
    for c in contributors[:10]:
        contributor_rows.append({"login": c.get("login") or "Unknown", "contributions": c.get("contributions",0), "avatar": c.get("avatar_url"), "url": c.get("html_url")})

    return {
        "repository": {"name": info.get("full_name"), "description": info.get("description"), "url": info.get("html_url"),
          "stars": info.get("stargazers_count",0), "forks": info.get("forks_count",0), "watchers": info.get("watchers_count",0),
          "language": info.get("language"), "created_at": info.get("created_at"), "updated_at": info.get("updated_at"),
          "pushed_at": info.get("pushed_at"), "default_branch": info.get("default_branch"), "license": (info.get("license") or {}).get("spdx_id")},
        "summary": {"commits_last_year": len(commits), "contributors": len(contributors), "open_issues": open_issues,
          "closed_issues": closed_issues, "open_prs": open_prs, "closed_prs": closed_prs, "merged_prs": merged_prs,
          "days_inactive": days_inactive, "inactive": inactive},
        "health": {"score": score, "grade": grade, "components": [
          {"name":"Recent activity","score":round(activity_score,1),"out_of":30,"explanation":"Recency of the latest push; full points at 0 days, declining to 0 at 180 days."},
          {"name":"Contributor diversity","score":contributor_score,"out_of":20,"explanation":"2 points per contributor, capped at 10 contributors."},
          {"name":"Issue closure","score":round(issue_score,1),"out_of":20,"explanation":"Share of sampled issues that are closed; no issues earns full points."},
          {"name":"Pull request throughput","score":round(pr_score,1),"out_of":20,"explanation":"Share of sampled PRs that are merged or closed; no PRs earns full points."},
          {"name":"Commit volume","score":round(commit_score,1),"out_of":10,"explanation":"Up to 100 commits in the last year."}]},
        "timeline": timeline, "contributors": contributor_rows, "most_active": top, "recent_commits": recent_commits,
        "data_note": "GitHub REST API results are sampled: up to 300 commits, 200 contributors, and 300 issues/PRs. Commit activity covers the last year."
    }

@app.get("/api/health")
def health():
    return {"status":"ok", "service":"GitScope API"}

@app.post("/api/analyze")
def analyze_repo(request: AnalyzeRequest):
    owner, repo = parse_repo(str(request.url))
    key = f"{owner}/{repo}".lower()
    result = analyze(owner, repo)
    with db() as conn:
        conn.execute("INSERT OR REPLACE INTO analyses(repo, analyzed_at, payload) VALUES(?,?,?)",
                     (key, datetime.now(timezone.utc).isoformat(), json.dumps(result)))
    return result

@app.get("/api/history")
def history():
    with db() as conn:
        rows = conn.execute("SELECT repo, analyzed_at FROM analyses ORDER BY analyzed_at DESC LIMIT 20").fetchall()
    return [{"repository":r[0],"analyzed_at":r[1]} for r in rows]
