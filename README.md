# PropWizard — NBA Props & Analytics

PropWizard is an NBA analytics platform focused on **player props**: live games, player
trends, prop hit rates, simulated betting with a virtual wallet, and a premium tier.

## 🏀 Features

**Games**
- Live scoreboard, box score, play-by-play, shot chart and scoring timeline
- Pre-game view: projected lineups (Rotowire), head-to-head, top props and blowout risk
- Game times in your local timezone

**Players & teams**
- Player game log chart with prop line, hit rates and custom lines/odds
- Filters by opponent and *with/without teammate* (premium)
- Domino effect (who gains when a star sits), rotation predictor, blowout bench
- Shot zones and the next opponent's defensive zones

**Props & betting (play money)**
- Props analysis with hit rates over the last 10/20 games or the whole season (premium)
- Bet slip with singles and parlays, €1000 virtual wallet, bet history and P&L chart
- Sweat Station: live progress of pending bets with notifications
- Bets are graded automatically from box scores / game logs

**Premium** — Stripe subscriptions (weekly, monthly, yearly).

## 🧱 Architecture

```
               ┌──────────────┐  /api (cookies)  ┌───────────────┐
  Browser ───▶ │  Frontend    │ ───────────────▶ │  API          │──┐
               │  React+Vite  │                  │  FastAPI      │  │ reads only
               └──────────────┘                  └───────────────┘  ▼
                                                         ┌──────────────────────┐
                                                         │ Postgres  +  Redis   │
                                                         └──────────────────────┘
               ┌──────────────┐  scheduled jobs                     ▲
  NBA / odds ◀─│  Worker      │─────────────────────────────────────┘
   scrapers    │  worker.py   │  live data, game logs, schedule, props, grading
               └──────────────┘
```

- **The API never waits on the NBA.** Live data (scoreboard, box score, play-by-play) is
  kept warm in Redis by the worker; on a cache miss only one request per key goes to the
  NBA (Redis lock) and the last good copy is served if the NBA fails.
- **The worker** runs every scheduled job, each behind a Redis lock, so the API can run
  with several processes (`uvicorn --workers N`) without double-grading bets.
- **Backend layers:** `routers/` (HTTP only) → `services/` (logic) → `clients/` (the only
  code that talks to external APIs).
- **Frontend data:** every request goes through `src/api/` (TanStack Query hooks + one
  fetch client). Identical requests are shared, polled and cached.

## 🛠️ Tech stack

| | |
|---|---|
| Frontend | React 19, TypeScript, Vite 7, Tailwind CSS 4, TanStack Query 5, Recharts, Framer Motion |
| Backend | FastAPI, SQLAlchemy 2.0, Alembic, Pydantic 2, APScheduler (worker) |
| Data | PostgreSQL 15, Redis 7 |
| NBA data | `nba_api`, NBA Live/CDN endpoints, `curl_cffi` (stats.nba.com), Playwright + BeautifulSoup scrapers |
| Payments / auth | Stripe, Google OAuth (state + PKCE), JWT in an HttpOnly cookie |

## 🚀 Quick start (Docker)

```bash
cp .env.example .env
# edit .env — at least JWT_SECRET:
#   python -c "import secrets; print(secrets.token_urlsafe(48))"
docker compose up --build
```

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| API (Swagger) | http://localhost:8082/docs |
| pgAdmin | http://localhost:5051 |

The backend container applies database migrations on start-up. The `worker` container
starts fetching NBA data immediately (schedule, scores, game logs, live games).

## 💻 Local development

**Backend** (Python 3.12, Postgres and Redis running):

```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements-dev.txt
playwright install chromium          # used by the props scraper

python db_migrate.py                 # create / upgrade the schema
python -m scripts.player_info_data   # optional: seed teams and players

uvicorn main:app --reload --port 8082   # API
python worker.py                        # scheduled jobs (separate terminal)
```

**Frontend** (Node 22):

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173
npm run build      # type-check + production build
npm run lint
npm run gen:api    # regenerate src/api/schema.d.ts from the running API's OpenAPI
```

## ⚙️ Configuration

All settings come from `.env` (see `.env.example`). The important ones:

| Variable | Purpose |
|---|---|
| `DATABASE_URL`, `REDIS_URL` | Postgres and Redis connections |
| `JWT_SECRET` | **Required** — the API refuses to start without it |
| `FRONTEND_URL`, `CORS_ORIGINS` | Frontend URL (OAuth/Stripe redirects) and allowed CORS origins |
| `COOKIE_SECURE` | HTTPS-only cookies (defaults to true when `APP_ENV=production`) |
| `ADMIN_API_KEY` | Enables `/admin/*` (sent as the `X-Admin-Key` header) |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI` | Google login |
| `STRIPE_*` | Stripe keys, webhook secret and price IDs |
| `NBA_SEASON` | Optional override (e.g. `2025-26`); by default computed from the date |
| `LOG_LEVEL` | Logging level (default `INFO`) |
| `VITE_API_URL` | Frontend → API base URL (`frontend/.env`) |

## ⏱️ Worker jobs

| Job | Every | What it does |
|---|---|---|
| `refresh_live` | 10 s | Scoreboard + box score/play-by-play of live games → Redis |
| `grade_bets` | 5 min | Grades pending bets |
| `refresh_gamelogs` | 1 h | Game logs for teams that played |
| `update_scores` | 1 h | Fills in missing final scores |
| `update_schedule` | 6 h | Schedule for yesterday + next 7 days |
| `refresh_props` | 30 min | Scrapes current prop lines |

Status: `GET /admin/jobs`. Run one now: `POST /admin/jobs/{id}/run` (both need `X-Admin-Key`).

## 🗄️ Database migrations (Alembic)

```bash
cd backend
alembic revision --autogenerate -m "describe the change"   # after editing models.py
# review the file in migrations/versions/
python db_migrate.py                                       # apply
```

Databases created before Alembic are detected, completed and stamped automatically.

## ✅ Tests

```bash
cd backend
pytest                                                    # SQLite
TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5433/appdb_test pytest
```

The suite covers betting (placement, grading, cancellation), Stripe webhooks, auth and
Google OAuth, premium access, the worker and the Redis cache. **Snapshot tests** record the
responses of the games/stats endpoints with a fixed dataset and a mocked NBA, so refactors
can't silently change behaviour (`UPDATE_SNAPSHOTS=1 pytest` to regenerate on purpose).

CI (GitHub Actions) runs the migrations, `alembic check` and the tests against Postgres.

## 🗂️ Project structure

```
backend/
  main.py            FastAPI app (routers, CORS, admin endpoints)
  worker.py          scheduled jobs (separate process)
  routers/           HTTP layer only
  services/          business logic (games, bets, grading, player analysis, shot zones…)
  clients/           NBA live/stats access through the Redis cache
  migrations/        Alembic
  tests/             pytest + snapshots
  scripts/           data loading scripts (scripts/dev: one-off inspection tools)
frontend/src/
  api/               fetch client, TanStack Query hooks, generated OpenAPI types
  pages/             route pages
  components/        UI (game-live/, player-stats/, pregame/, games/, ui/)
  context/           bet slip, wallet, sweat station, notifications, theme
```

## 📄 License

MIT
