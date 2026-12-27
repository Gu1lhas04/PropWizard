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

**Rankings**
- Standings by conference (W-L, GB, home/away, last 10, streak)
- Team defense: points, rebounds, assists and threes allowed per game, ranked
- Defense vs position (PG/SG/SF/PF/C): what each team allows to each position. Positions come from the Rotowire lineups; players without one get an estimate from the NBA position and height

**Props & betting (play money)**
- Props analysis with hit rates over the last 10/20 games or the whole season (premium; free
  accounts get 3 random props a day)
- Bet slip with singles and parlays, €1000 virtual wallet, bet history and P&L chart
- Sweat Station: live progress of pending bets with notifications
- Bets are graded automatically from box scores / game logs

**Premium** — Stripe subscriptions (weekly, monthly, yearly).

**Player projection** — for each prop: predicted minutes × per-minute production (recent form weighted) × opponent factor (defense vs position, damped and capped ±15%), adjusted for blowout risk. Over/under probability blends a normal model with the bookmakers' no-vig probability; +EV is shown when the best odds pay more than that.

**Recommendation record** — every prop the analysis recommends (80%+ hit rate over the last 10 games, or +EV by the projection) is saved before the game with its line, best odds, projection and EV, graded afterwards from the game log, and shown in *Props → Historial* (hit rate, units, ROI, 80%+ vs +EV, by market / side).

**Leagues** — public username, overall leaderboard of the simulated bets (profit and ROI over 7 days, 30 days or all time) and private leagues between friends (invite code / link).

**Telegram alerts** — users link their account in *Alertas* (bell icon) and pick which alerts they get: graded bets, confirmed starting lineups (Rotowire) and (premium) players with props today going OUT.

**Mobile app (PWA)** — installable from the browser (Android: "Instalar" banner; iPhone: Share → Add to Home Screen). The service worker (`frontend/public/sw.js`) only caches the app shell, never API data; bump `VERSION` there when changing it.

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

**API types:** declare a `response_model` (in `backend/schemas.py`) on new or changed
endpoints, then run `npm run gen:api`. The frontend uses the generated types
(`Schemas[...]` in `src/api/types.ts`), so a backend change that breaks the frontend
fails `npm run build` instead of failing silently in the browser. Endpoints without a
`response_model` still use hand-written types in `src/api/types.ts`.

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
| `NBA_PROXY_URL` | Optional residential proxy for stats.nba.com (worker in the cloud) |
| `PT_ODDS_URL` | URL of pt-odds-api (bookmaker scrapers), source of the NBA prop lines. Empty = old covers.com scraper |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_BOT_USERNAME` | Telegram alerts: bot token and name from @BotFather (API and worker). Empty = alerts off |
| `VITE_API_URL` | Frontend → API base URL (`frontend/.env`) |

## ⏱️ Worker jobs

| Job | Every | What it does |
|---|---|---|
| `refresh_live` | 10 s | Scoreboard + box score/play-by-play of live games → Redis |
| `grade_bets` | 5 min | Grades pending bets and recommendations + Telegram alert to the owner |
| `refresh_gamelogs` | 1 h | Game logs for teams that played |
| `update_scores` | 1 h | Fills in missing final scores |
| `update_schedule` | 6 h | Schedule for yesterday + next 7 days |
| `refresh_props` | 30 min | Scrapes current prop lines |
| `nba_requests` | 3 s | Handles on-demand NBA requests queued by the API |
| `refresh_tracking` | 4 h | League tracking stats (passing, rebounding) → Redis |
| `track_injuries` | 5 min | Rotowire lineups → records every player status change (history) + Telegram alerts (confirmed starting lineups, players with props going OUT) |
| `snapshot_picks` | 30 min | Saves the recommended props (80%+) of games that haven't started (record) |
| `telegram_updates` | 5 s | Reads messages sent to the Telegram bot (`/start <code>` links an account, `/parar` unlinks) |

Status: `GET /admin/jobs`. Collected line/status history: `GET /admin/history`. Run one now: `POST /admin/jobs/{id}/run` (both need `X-Admin-Key`).

## 🌍 Deploying publicly

> **Production on a single server with Docker:** see [DEPLOY.md](DEPLOY.md)
> (`docker-compose.prod.yml`: Caddy with automatic HTTPS, production frontend build,
> API, worker, Postgres and Redis).

**`stats.nba.com` blocks datacenter IPs** (AWS, GCP, Azure, Render, Railway, Heroku…).
Requests from a cloud server just time out. The live endpoints on `cdn.nba.com` are not
blocked.

PropWizard is built around this:

- **The API never calls `stats.nba.com`.** When it needs something it doesn't have yet
  (a player's game logs, shot zones, scores of an old date…) it queues a request in Redis
  and answers with what it has (the frontend shows "loading" and retries).
- **Only the worker talks to `stats.nba.com`**, so only the worker needs a "residential"
  connection. Pick one:

| Option | Cost | How |
|---|---|---|
| **Worker at home** (recommended) | free | Site, API, Postgres and Redis in the cloud; the worker on any always-on machine at home (PC, Raspberry Pi). |
| Worker in the cloud + residential proxy | ~€5–15/month | Run the worker with `NBA_PROXY_URL=http://user:pass@host:port`. |

**Worker at home**

1. Use a Postgres and a Redis reachable from the internet with TLS (e.g. Neon/Supabase
   for Postgres, Upstash for Redis).
2. In the cloud, run the frontend and the API (`backend` service) — **not** the worker.
3. At home:

   ```bash
   cp .env.worker.example .env.worker   # cloud DATABASE_URL and REDIS_URL
   docker compose -f docker-compose.worker.yml up -d --build
   ```

4. Check it's alive: `GET /admin/jobs` → `"worker_alive": true`.

If the home machine is off, the site keeps working with the data it has; live scores still
work (the API reads `cdn.nba.com` directly when the cache is cold), but new game logs,
grading and props stop until the worker is back.

Also set in production: `APP_ENV=production`, `FRONTEND_URL`, `CORS_ORIGINS`,
`GOOGLE_REDIRECT_URI` and, in the frontend build, `VITE_API_URL`. If the site and the API
are on different domains, put them under the same parent domain (e.g. `propwizard.com` and
`api.propwizard.com`) so the session cookie is sent.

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
