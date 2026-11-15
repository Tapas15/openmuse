# OpenMuse Docker (local/self-host)

Runs the full app in containers: **API** (Node 24) + **web UI** (Expo web export, nginx) + **browser worker** (Playwright/Chromium, optional). The Linux “computer” (Docker-in-Docker) is **not** included.

> Key/cost details and free alternatives: see [`docker/KEYS-AND-COSTS.md`](KEYS-AND-COSTS.md).

## Prerequisites
- Docker Engine/Desktop with `docker compose`.
- **Required key (server-only):** `CPK_INTELLIGENCE_API_KEY` (CopilotKit Intelligence). Get it via:
  ```powershell
  npx copilotkit@latest login
  npx copilotkit@latest project select
  ```
  Docs: https://docs.copilotkit.ai/intelligence/connect-your-runtime (Developer plan is free with limits; verify current terms).
- **Model:** this setup is configured to use **local Ollama (free, no paid model API key)** — keep Ollama running and have a model pulled (e.g. `ollama pull llama3.2:3b`, check with `ollama list`). To use a paid provider instead, set `MODEL` + that provider’s key/base URL in `.env.docker`.

## 1) Configure
```powershell
cd C:\Users\Tapas\Documents\open_muse
# if starting fresh:
# Copy-Item .env.docker.example .env.docker
notepad .env.docker
```
Set (at minimum):
- `CPK_INTELLIGENCE_API_KEY=` **(required)** — paste your key.
- `OPENAI_API_KEY=` (or another provider key) matching `MODEL`.
- `OPENMUSE_ACCESS_KEY=`, `TOKEN_ENCRYPTION_KEY=`, `WORKER_TOKEN=` — generate random secrets (see `.env.docker.example`).
- `CPK_TELEMETRY_ID=` *(optional, recommended)* — from the **same** CopilotKit project (CLI writes it to `.env` where you ran `project select`). Leave blank if you don’t have it.

**Keep secrets private and never commit `.env.docker`** (gitignored).

Model (OpenAI-compatible gateway example; local/free via Ollama):
```env
AGENT_BACKEND=model
MODEL=openai/llama3.2:3b
OPENAI_BASE_URL=http://host.docker.internal:11434/v1
OPENAI_API_KEY=ollama
OPENAI_CHAT_COMPLETIONS=true
```
Use `MODEL=openai/<vendor/model-id>` for OpenMuse (required provider prefix). Change `MODEL` to any model available on your gateway/provider. The `api` service maps `host.docker.internal` so the container can reach services on the host. Keep Ollama listening (default `:11434`) when using local Ollama.

Build-time notes:
- `EXPO_PUBLIC_API_URL` and `PUBLIC_API_URL` are **baked into the web bundle at build time** and must be the API URL the user’s **browser** can reach. For a non-localhost host, set both, keep `ALLOWED_ORIGINS` in sync, and rebuild (`--build`).
- `WORKSPACE_MODE=live` is required because the API binds `0.0.0.0` in Docker (sample mode is loopback-only).
- **Computer (optional):** set `COMPUTER_ENABLED=true`, mount Docker socket (enabled in `docker/compose.yaml`), and build the sandbox image once: `docker build -t openmuse-computer:local -f apps/computer/Dockerfile apps/computer`. After changing `.env.docker`, recreate affected services (`docker compose ... up -d --force-recreate api`).

## 2) Build & run (first build)
First build downloads dependencies and the **Playwright/Chromium** image for the browser worker — it can take a long time on slow networks. Run **without `-d`** first to watch progress/errors:
```powershell
cd C:\Users\Tapas\Documents\open_muse
docker compose -f docker/compose.yaml --env-file .env.docker up --build
```
When healthy, open a new terminal (or stop with `Ctrl+C` and re-run detached):
```powershell
docker compose -f docker/compose.yaml --env-file .env.docker up -d
docker compose -f docker/compose.yaml --env-file .env.docker ps
docker compose -f docker/compose.yaml --env-file .env.docker logs -f api
```
- UI: http://localhost:8081 — sign in with `OPENMUSE_ACCESS_KEY` from `.env.docker`
- API health: http://localhost:8787/api/health

## 3) Run without the browser worker (faster / if browser build fails)
```powershell
# optional: in .env.docker set BROWSER_WORKER_URL= and WORKER_TOKEN= (blank)
docker compose -f docker/compose.yaml --env-file .env.docker up --build api web --scale browser=0
```
Chat/tasks work; page reads, screenshots, and “Take control” do not.

## Useful commands
```powershell
docker compose -f docker/compose.yaml --env-file .env.docker ps
docker compose -f docker/compose.yaml --env-file .env.docker logs -f api
docker compose -f docker/compose.yaml --env-file .env.docker logs -f web
docker compose -f docker/compose.yaml --env-file .env.docker restart api
docker compose -f docker/compose.yaml --env-file .env.docker down        # stop
docker compose -f docker/compose.yaml --env-file .env.docker down -v     # stop + DELETE data (destructive)
```

## Data & rebuilds
- `openmuse-data` volume: PGlite DB, PDFs, signing key (keep private/back up). Chat threads live in CopilotKit Intelligence.
- `browser-profiles` volume: persistent Chromium profiles.
- Web config changes (`EXPO_PUBLIC_API_URL`) require rebuilding the web image: `docker compose ... build web`.

## What this does NOT do
- No Docker “computer” (terminal sandbox) — not wired here.
- No live Gmail/Calendar until you configure Google OAuth and a reachable `PUBLIC_API_URL`/callback.
- No native Android/iOS installers (this serves the **web** UI).
- No production hardening (TLS, multi-tenant auth). Use HTTPS/reverse proxy for remote access.

## Troubleshooting
- **`401`/key errors:** confirm `CPK_INTELLIGENCE_API_KEY` is correct and for the intended project (and `CPK_TELEMETRY_ID` matches that project, or leave it blank).
- **Model errors / poor tool use:** ensure Ollama is running and the model is pulled; small models may struggle with tools — try a stronger local model (e.g. `openai/qwen3.5:latest` if pulled) or switch to a capable provider.
- **Slow/hanging build:** npm/registry or Playwright image download on a slow network — retry, or run core-only (section 3).
- **CORS/origin errors:** `ALLOWED_ORIGINS` must include the web origin; `PUBLIC_API_URL`/`EXPO_PUBLIC_API_URL` must match how the browser reaches the API (rebuild web after changing).


cd C:\Users\Tapas\Documents\open_muse
docker compose -f docker/compose.yaml --env-file .env.docker ps
docker compose -f docker/compose.yaml --env-file .env.docker logs -f api
docker compose -f docker/compose.yaml --env-file .env.docker down        # stop
docker compose -f docker/compose.yaml --env-file .env.docker down -v     # stop + wipe data

# start + rebuild (after code/Dockerfile changes)
docker compose -f docker/compose.yaml --env-file .env.docker up -d --build

# core only (skip browser worker)
docker compose -f docker/compose.yaml --env-file .env.docker up -d api web --scale browser=0

# status / logs / stop
docker compose -f docker/compose.yaml --env-file .env.docker ps
docker compose -f docker/compose.yaml --env-file .env.docker logs -f api
docker compose -f docker/compose.yaml --env-file .env.docker down
docker compose -f docker/compose.yaml --env-file .env.docker logs -f browser api



# all services, follow (Ctrl+C to stop)
docker compose -f docker/compose.yaml --env-file .env.docker logs -f

# one service (most useful for CAPTCHA/browser issues)
docker compose -f docker/compose.yaml --env-file .env.docker logs -f browser
docker compose -f docker/compose.yaml --env-file .env.docker logs -f api
docker compose -f docker/compose.yaml --env-file .env.docker logs -f web

# only recent + follow (last 100 lines)
docker compose -f docker/compose.yaml --env-file .env.docker logs -f --tail=100 browser api

# logs since a time / last run window
docker compose -f docker/compose.yaml --env-file .env.docker logs --since=10m browser api


docker compose -f docker/compose.yaml --env-file .env.docker ps
curl.exe -sS http://localhost:8787/api/health
curl.exe -sS -o NUL -w "%{http_code}`n" http://localhost:8081/

# browser worker health (internal)
docker compose -f docker/compose.yaml --env-file .env.docker exec browser node -e "fetch('http://127.0.0.1:8790/health').then(r=>r.text()).then(console.log)"

# restart a service (keeps image/volumes)
docker compose -f docker/compose.yaml --env-file .env.docker restart api
docker compose -f docker/compose.yaml --env-file .env.docker restart browser

# apply .env.docker changes (recreates container, no rebuild)
docker compose -f docker/compose.yaml --env-file .env.docker up -d api

# rebuild+restart ONLY the changed service (cached layers)
docker compose -f docker/compose.yaml --env-file .env.docker up --build -d browser
docker compose -f docker/compose.yaml --env-file .env.docker up --build -d api
docker compose -f docker/compose.yaml --env-file .env.docker up --build -d web

# rebuild browser without touching others, show progress
$env:BUILDKIT_PROGRESS="plain"; docker compose -f docker/compose.yaml --env-file .env.docker build browser; docker compose -f docker/compose.yaml --env-file .env.docker up -d browser

docker compose -f docker/compose.yaml --env-file .env.docker exec api sh
docker compose -f docker/compose.yaml --env-file .env.docker exec browser sh

# active browser sessions (authed)
docker compose -f docker/compose.yaml --env-file .env.docker exec browser node -e "fetch('http://127.0.0.1:8790/sessions',{headers:{authorization:'Bearer '+process.env.WORKER_TOKEN}}).then(r=>r.text()).then(console.log)"

# recent container events/resource use
docker events --since 10m --until 0s
docker stats --no-stream

docker compose -f docker/compose.yaml --env-file .env.docker logs -f --tail=100 browser api