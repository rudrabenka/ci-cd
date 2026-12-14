# CI/CD Demo — FastAPI · Docker · Caddy · GitHub Actions

A simple, production-style full-stack project: edit a text file on the landing
page → `git push` to `master` → GitHub Actions SSHes into your server →
`git pull` + `docker compose up -d` → the change is live.

No database, no build step, no fuss.

---

## Architecture

```
              git push (master)
                    │
                    ▼
           GitHub Actions CI/CD
           (SSH using secrets)
                    │  git pull + docker compose up -d
                    ▼
┌──────────────────────── Your server ────────────────────────┐
│                                                             │
│  ┌────────────────────┐         ┌────────────────────────┐  │
│  │ Caddy              │  /health│ FastAPI (uv + uvicorn) │  │
│  │ :80 / :443         │────────►│ :8000                  │  │
│  │ • TLS (auto HTTPS) │  /api/* │ • /health              │  │
│  │ • static frontend  │  /docs  │ • /api/*               │  │
│  │   ./frontend (bind)│         │ • ./backend (bind)     │  │
│  └────────────────────┘         └────────────────────────┘  │
│         │                                │                   │
│         └────────── docker compose ──────┘                   │
└─────────────────────────────────────────────────────────────┘
```

* **Caddy** is the only published port (80/443). It serves the static
  frontend directly and reverse-proxies API routes to FastAPI, with
  automatic Let's Encrypt HTTPS for a real domain.
* **FastAPI** exposes `GET /health` (used by the Compose healthcheck and the
  live status widget on the landing page).
* **Bind mounts** — `./backend` and `./frontend` are mounted into the
  containers, so you never rebuild for a content/code change.

## Tech stack

| Layer      | Tool                                   |
|------------|----------------------------------------|
| Backend    | Python 3.12, FastAPI, Uvicorn          |
| Packages   | [uv](https://docs.astral.sh/uv/)       |
| Frontend   | HTML, CSS, JS, Bootstrap 5 (CDN)       |
| Proxy/TLS  | Caddy 2                                |
| Containers | Docker, Docker Compose                 |
| CI/CD      | GitHub Actions (SSH deploy)            |

## Project structure

```
.
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   └── main.py          # FastAPI app (/health, /api/info)
│   ├── Dockerfile           # uv-powered image (deps cached in layers)
│   ├── pyproject.toml       # dependencies (managed by uv)
│   └── uv.lock              # reproducible dependency lock
├── frontend/
│   ├── index.html           # ✏️ edit text/headings/version here
│   ├── css/styles.css       # small custom styles
│   └── js/main.js           # polls /health, shows live status
├── Caddyfile                # reverse proxy + static file config
├── compose.yml              # one-click stack (caddy + api)
├── .env.sample              # copy to .env and edit
├── .gitignore
└── README.md
```

---

## Quick start (local)

Prerequisites: Docker + Docker Compose v2.

```bash
# 1. configure
cp .env.sample .env
#    -> edit APP_NAME, APP_VERSION, DOMAIN (use localhost for a local test)

# 2. build & run everything with one command
docker compose up -d --build

# 3. open it
#    http://localhost            -> landing page
#    http://localhost/health     -> {"status":"ok", ...}
#    http://localhost/docs       -> FastAPI Swagger UI
```

Stop everything: `docker compose down` (add `--volumes` to also drop TLS certs).

### Local development without Docker

```bash
cd backend
uv sync                       # create .venv and install deps
uv run uvicorn app.main:app --reload
# -> http://127.0.0.1:8000/health
```

> The frontend's `/health` widget only works behind Caddy (it needs the
> proxy), so for full-stack testing prefer `docker compose up`.

---

## How editing content works

1. Change any text, heading, badge or version in **`frontend/index.html`**
   (spots are marked with `✏️ EDIT:` comments), or `APP_VERSION` in `.env`.
2. Commit and push to `master`:

   ```bash
   git add .
   git commit -m "update landing page"
   git push origin master
   ```

3. GitHub Actions deploys to the server (see below) and the new content is live.

**Why no rebuild is needed:**

| Change                    | How it goes live                                  |
|---------------------------|---------------------------------------------------|
| `frontend/**` (HTML/CSS/JS) | Instantly — Caddy reads the bind-mounted files live |
| `backend/**/*.py`         | Instantly — uvicorn `--reload` watches the files  |
| `.env`                    | `docker compose up -d --force-recreate`           |
| `pyproject.toml`          | Container start runs `uv sync` automatically      |

---

## Environment variables (`.env`)

Created from `.env.sample`. Used by Compose, Caddy and FastAPI.

| Variable       | Default           | Description                                        |
|----------------|-------------------|----------------------------------------------------|
| `APP_NAME`     | `My Awesome App`  | Shown on the landing page and in `GET /health`     |
| `APP_VERSION`  | `1.0.0`           | Version shown on the page and health endpoint      |
| `DOMAIN`       | `rudra.msttech.in` | Domain Caddy serves (auto-HTTPS). `localhost` for local test |
| `HTTP_PORT`    | `80`              | Host port for HTTP                                 |
| `HTTPS_PORT`   | `443`             | Host port for HTTPS                                |

## API endpoints

| Method | Path            | Description                                  |
|--------|-----------------|----------------------------------------------|
| GET    | `/health`       | Health check: status, app, version, uptime   |
| GET    | `/api/info`     | Basic app info (JSON)                        |
| GET    | `/docs`         | Interactive Swagger UI                        |
| GET    | `/`             | Landing page (static, served by Caddy)        |

---

## Deploying to your server (one-time setup)

On the server (Ubuntu/Debian example):

```bash
# 1. install Docker + the compose plugin, then clone the repo
git clone <your-repo-url> /opt/my-awesome-app
cd /opt/my-awesome-app

# 2. configure
cp .env.sample .env
nano .env          # set DOMAIN to your real domain (DNS A record -> server IP)

# 3. first run
docker compose up -d --build

# 4. verify
curl http://127.0.0.1/health     # or: docker compose ps  (api = healthy)
```

Point your domain's DNS **A record** at the server IP. Caddy automatically
requests and renews the Let's Encrypt certificate on first start.

---

## GitHub Actions — secrets to configure

Your workflow (which you manage yourself) logs into the server over SSH and
runs `git pull` + `docker compose up -d`. Add these under
**Settings → Secrets and variables → Actions → New repository secret**:

| Secret name       | Example value                  | Description                                   |
|-------------------|--------------------------------|-----------------------------------------------|
| `SERVER_IP`       | `203.0.113.10`                 | Public IP of your server                      |
| `SERVER_USER`     | `root`                         | SSH user                                      |
| `SERVER_SSH_PORT` | `22`                           | SSH port (optional, defaults to 22)           |
| `SERVER_SSH_PASSWORD` | `super-secure-p@ss`        | SSH password of the deploy user on the server |
| `SERVER_DIR`      | `/opt/my-awesome-app`          | Absolute path of the cloned project on the server |

Use the SSH password of the deploy user as the `SERVER_SSH_PASSWORD`
secret. Password authentication must be enabled on the server — many
distributions disable it by default:

```bash
# run on the server
sudo sed -i 's/^#\?PasswordAuthentication.*/PasswordAuthentication yes/' /etc/ssh/sshd_config
sudo systemctl restart ssh      # Debian/Ubuntu (use: sudo systemctl restart sshd elsewhere)
```

> If `/etc/ssh/sshd_config` includes files from `sshd_config.d/`, make sure
> none of them sets `PasswordAuthentication no`. Use a strong password — it
> guards your whole server and lives in GitHub's secret store.

### Reference workflow (`.github/workflows/deploy.yml`)

Adapt freely — this is only a reference:

```yaml
name: Deploy on push to master

on:
  push:
    branches: [master]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Deploy over SSH
        uses: appleboy/ssh-action@v1.0.3
        with:
          host: ${{ secrets.SERVER_IP }}
          username: ${{ secrets.SERVER_USER }}
          port: ${{ secrets.SERVER_SSH_PORT || 22 }}
          password: ${{ secrets.SERVER_SSH_PASSWORD }}
          script: |
            cd ${{ secrets.SERVER_DIR }}
            git pull origin master
            docker compose up -d --build
            docker compose restart api
```

Notes:

* `docker compose up -d --build` — image rebuild is cached and fast; the
  container is only recreated when the image actually changed.
* `docker compose restart api` — re-runs `uv sync` and restarts the API so
  dependency/`.env`-adjacent changes always take effect.
* Frontend changes need no restart at all (bind-mounted, served live).

---

## Useful commands

```bash
docker compose ps                      # status (api should be "healthy")
docker compose logs -f api             # follow backend logs
docker compose logs -f caddy           # follow proxy logs
docker compose up -d --build           # deploy after pulling new code
docker compose up -d --force-recreate  # apply .env changes
docker compose down                    # stop (keeps TLS certs)
docker compose down --volumes          # stop and wipe TLS certs
```

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `api` container restarts | `docker compose logs api` — usually a bad `pyproject.toml`/`uv.lock` |
| Landing page loads, status shows "API unreachable" | `docker compose ps` — API unhealthy? Check `docker compose logs api` |
| Caddy exits with a domain error | `DOMAIN` empty/invalid in `.env`; use a real domain or `localhost` |
| HTTPS not issued | DNS A record must point at the server; check `docker compose logs caddy` |
| Port already in use | Change `HTTP_PORT`/`HTTPS_PORT` in `.env` |
| New `.env` values not applied | `docker compose up -d --force-recreate` |

## License

MIT — do whatever you want with it.
