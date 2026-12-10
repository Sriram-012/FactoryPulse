# FactoryPulse - Industrial Machine Monitoring System

Real-time industrial machine monitoring portfolio project. Five **simulated** industrial machines publish temperature, vibration, and pressure readings over MQTT. A FastAPI backend ingests messages, stores readings in PostgreSQL, runs threshold-based fault detection, raises automatic maintenance alerts, and serves a responsive live dashboard.

> All machines and sensor readings are **simulated** and clearly labeled `SIMULATED`. No physical industrial equipment is connected.

## Live Demo

- **Dashboard:** https://factorypulse-9ai7.onrender.com/
- **Swagger API Docs:** https://factorypulse-9ai7.onrender.com/docs
- **Health Check:** https://factorypulse-9ai7.onrender.com/health

> **Free-tier cold start notice:** Hosted on Render Free + Neon Free. The service sleeps after ~15 minutes without web traffic (which also allows Neon to scale to zero). The first request after sleep can take ~30–60 seconds to wake up.

## Screenshots

![Dashboard - Normal State](docs/dashboard-normal.png)
![Dashboard - Simulated Overheating & Maintenance Alerts](docs/dashboard-overheat.png)

## Tech Stack

- **Backend:** Python 3.12, FastAPI, Uvicorn, Pydantic
- **Database:** PostgreSQL 16 / Neon PostgreSQL (SSL), SQLAlchemy 2, `psycopg` (v3)
- **Messaging (IoT):** MQTT via Eclipse Mosquitto + Paho MQTT
- **Frontend:** Vanilla HTML, CSS, JavaScript (HTML5 Canvas charts, zero frameworks)
- **DevOps & Testing:** Docker, Docker Compose, Render Free (single unprivileged container), Caddy (optional VPS HTTPS), pytest, Postman

## Features

- Five registered simulated machines (`M-001`–`M-005`) with live status (`normal`, `warning`, `fault`, `offline`).
- Real MQTT telemetry ingestion (`factorypulse/machines/<code>/readings`) and command dispatch (`factorypulse/machines/<code>/command`).
- Threshold-based fault detection (`app/rules.py`):
  - **Temperature:** warning `80 C` / critical `95 C`
  - **Vibration:** warning `5.0 mm/s` / critical `8.0 mm/s`
  - **Pressure:** warning `7.0 bar` / critical `9.0 bar`
- Automatic maintenance alert creation, escalation, deduplication, and resolution when readings normalize.
- Interactive dashboard with live sensor cards, last-60-readings trend charts, active/resolved alerts table, and working **Simulate overheating** / **Cool down** buttons.
- Full CRUD REST API with validation, Swagger UI (`/docs`), `/health` readiness check, `X-API-Key` admin protection, and per-IP rate limiting on public demo actions.

## Architecture

```mermaid
flowchart LR
  SIM[Python Simulator\nPaho MQTT] -- MQTT readings --> MQ[Mosquitto Broker\nAuthenticated]
  MQ -- subscribe --> API[FastAPI Backend\nPaho + SQLAlchemy]
  API --> DB[(PostgreSQL / Neon\nSSL)]
  API -- MQTT command --> MQ
  MQ -- command --> SIM
  UI[Dashboard\nHTML/CSS/JS] -- REST polling --> API
```

## Run Locally (Docker Compose)

```bash
cp .env.example .env   # edit passwords and ADMIN_API_KEY
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build
```

Open http://localhost:8000 (dashboard) and http://localhost:8000/docs (Swagger).

## Cloud Deployment (Render Free + Neon PostgreSQL)

Deployed via `render.yaml` and `Dockerfile.render` (full steps in [DEPLOYMENT.md](DEPLOYMENT.md)):
- **Single unprivileged container (`USER appuser`)** running Mosquitto (bound strictly to `127.0.0.1:1883`, never public), FastAPI on `0.0.0.0:$PORT`, and the Python simulator via `deploy/render/start.sh`.
- **Neon PostgreSQL:** connects over SSL (`sslmode=require`) using `DATABASE_URL` configured in Render's Environment tab (never committed to Git), with dynamic IPv4 resolution for IPv4-only cloud egress and bounded startup retries.
- **Free-tier resource limits:** simulator publishes every `10s` (`SIM_INTERVAL=10`) and readings older than `6h` are pruned (`RETENTION_HOURS=6`).
- An alternative VPS + Docker Compose + Caddy HTTPS setup is also included in [DEPLOYMENT.md](DEPLOYMENT.md).

## API Endpoints

- **Public:** `GET /health`, `GET /api/machines`, `GET /api/machines/{id}`, `GET /api/machines/{id}/readings?limit=`, `GET /api/alerts?active_only=&machine_id=`
- **Public Demo (rate-limited per IP):** `POST /api/demo/machines/{id}/overheat`, `POST /api/demo/machines/{id}/cooldown`
- **Admin (`X-API-Key` header required):** `POST /api/machines`, `PUT /api/machines/{id}`, `DELETE /api/machines/{id}`, `POST /api/alerts/{id}/acknowledge`, `DELETE /api/alerts/{id}`

Import [postman_collection.json](postman_collection.json) into Postman and set `baseUrl` and `adminKey`.

## Test Results & Verification

```bash
pip install -r requirements.txt
pytest                                                                 # unit & API tests
E2E_API_URL=http://localhost:8000 MQTT_HOST=localhost pytest tests/test_e2e.py
```

- **Unit & API tests:** `11 passed` (threshold rules, validation, rate limiter, alert lifecycle, seeded machines/health, admin auth, CRUD, retention pruning, `DATABASE_URL` normalization without secret leakage, dynamic IPv4 resolution).
- **End-to-end integration test:** `1 passed` against local Docker Compose (publishes a real MQTT reading -> ingested into PostgreSQL -> verified via REST API, critical alert, and `fault` status).
- **Live Render + Neon verification:** confirmed HTTP `200` on `/`, `/docs`, and `/health` (`{"status":"ok","database":"up","mqtt":"up"}`), live simulated readings for `M-001`–`M-005`, and fault simulation (`M-001` -> `fault` at `98.56 C` with `vibration:warning` and `temperature:critical` alerts).

## Learning & Interview Prep

See [INTERVIEW_GUIDE.md](INTERVIEW_GUIDE.md) for a concise walkthrough of the architecture, code flow, technologies, and 10 common interview questions.
