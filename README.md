<p align="center">
  <img src="docs/logo.png" alt="Post Tracer logo" width="180">
</p>

<h1 align="center">Post Tracer</h1>

**Post Tracer is a local backend for tracking social media campaigns, built around TikTok.**

It organizes posts into campaigns, collects performance snapshots over time, and exposes
analytics so you can compare content and roll up results by post, campaign, and platform.
Each post has a timeline of views, likes, comments, shares, and saves, with 24-hour and
48-hour performance windows.

## Features

- **Campaigns** - create campaigns and group posts under them.
- **Posts** - add TikTok posts by URL; Post Tracer detects the platform and fetches post
  metadata (including upload time) through [Ensemble Data](https://ensembledata.com).
- **Analytics** - a poller records metric snapshots over time, and the API serves per-post
  timelines plus campaign and global dashboards. Each post stores its latest polling
  status (`active`, `not_found`, or `error`) so missing or failing posts are visible.
- **Extensible platforms** - social platforms are behind a provider interface; TikTok is
  implemented today.

## Tech stack

- Python 3.12+ and [uv](https://docs.astral.sh/uv/)
- FastAPI and SQLAlchemy (async) with SQLite by default
- Alembic for database migrations
- Ensemble Data API for TikTok post data

## Environment variables

Copy `.env.example` to `.env` and fill in the values:

```bash
cp .env.example .env
```

| Variable                | Required | Description                                                                                                                                             |
| ----------------------- | -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `ENSEMBLE_DATA_API_KEY` | Yes      | API key for [Ensemble Data](https://ensembledata.com), used to fetch TikTok post info. This is the only required value for the current TikTok workflow. |
| `DATA_DIR`              | No       | Directory for local data files. Defaults to `./data`.                                                                                                   |
| `DATABASE_URL`          | No       | Async SQLAlchemy database URL. Defaults to `sqlite+aiosqlite:///./data/app.db`.                                                                         |

## How to run

### 1. Configure environment

Create `.env` from `.env.example` and set `ENSEMBLE_DATA_API_KEY` to an API key from
[ensembledata.com](https://ensembledata.com).

### 2. Create/update the database

```bash
uv run alembic upgrade head
```

This creates the SQLite database at `./data/app.db` by default.

### 3. Start the API

```bash
uv run uvicorn api.app:app --app-dir src --reload --port 8000
```

- API base URL: `http://localhost:8000`
- Interactive docs (Swagger UI): `http://localhost:8000/docs`
- Health/OpenAPI schema: `http://localhost:8000/openapi.json`

### 4. Start the analytics poller (optional)

In a second terminal, from the project root:

```bash
uv run src/main.py post analytics poller --interval 10800
```

The interval is in seconds (`10800` = 3 hours). The poller fetches every tracked post and
stores a new metrics snapshot.

Requests within a cycle are spread evenly over a window (`--spread`, in seconds, default
`600` = 10 minutes) rather than fired all at once, to go easy on the TikTok scraper. With 20
posts and the default spread, one post is fetched every 30 seconds. Use `--spread 0` to
disable throttling.

Polling can be turned off per campaign by setting `analytics_enabled` to `false` (on
create, or later via `PATCH /api/v1/campaigns/{id}`). The poller skips posts in disabled
campaigns entirely: no fetches, no new snapshots and no status changes. Existing snapshots
are kept, and polling resumes on the next cycle once the campaign is re-enabled.

## Run with Docker Compose

1. Create `.env` from `.env.example` and set `ENSEMBLE_DATA_API_KEY`.
2. Start the stack:

```bash
docker compose up --build -d
```

## Run tests

```bash
uv run pytest
```
