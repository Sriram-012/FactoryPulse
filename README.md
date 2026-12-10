# FactoryPulse - Industrial Machine Monitoring System

Five **simulated** industrial machines publish temperature, vibration and pressure over MQTT. A FastAPI backend stores them in PostgreSQL, detects threshold faults, raises maintenance alerts and serves a live dashboard. No real equipment is connected; all data is labelled SIMULATED.

**Live URL:** not deployed yet. Render Free + Neon setup is ready: see [DEPLOYMENT.md](DEPLOYMENT.md) (`render.yaml`, `Dockerfile.render`).

![Dashboard, normal](docs/dashboard-normal.png)
![Dashboard, overheating simulated](docs/dashboard-overheat.png)

## Architecture

```mermaid
flowchart LR
  SIM[Simulator\nPython + Paho] -- MQTT readings --> MQ[Mosquitto]
  MQ -- subscribe --> API[FastAPI backend]
  API --> DB[(PostgreSQL)]
  API -- MQTT command --> MQ
  MQ -- command --> SIM
  UI[Dashboard\nHTML/CSS/JS] -- REST polling --> API
```

Topics: `factorypulse/machines/<code>/readings` (simulator to backend) and `factorypulse/machines/<code>/command` (backend to simulator).

Thresholds (`app/rules.py`): temperature warning 80 / critical 95 C; vibration 5 / 8 mm/s; pressure 7 / 9 bar.

## Run locally (Docker)

```bash
cp .env.example .env        # then edit every password and ADMIN_API_KEY
docker compose up -d --build
```
Open http://localhost:8000 (dashboard) and http://localhost:8000/docs (Swagger). Add `-f docker-compose.dev.yml` to also expose PostgreSQL and MQTT on localhost.

## Tests

```bash
pip install -r requirements.txt
pytest                      # unit tests (SQLite, no MQTT), e2e test skipped
# end-to-end (needs running stack with docker-compose.dev.yml, and .env values exported):
E2E_API_URL=http://localhost:8000 MQTT_HOST=localhost pytest tests/test_e2e.py
```
The e2e test publishes a real MQTT message, waits for it in PostgreSQL via the API, and checks the critical alert and fault status.

## API

Public: `GET /health`, `GET /api/machines`, `GET /api/machines/{id}`, `GET /api/machines/{id}/readings?limit=`, `GET /api/alerts?active_only=&machine_id=`.
Rate limited (per IP): `POST /api/demo/machines/{id}/overheat`, `POST /api/demo/machines/{id}/cooldown`.
Admin (header `X-API-Key`): `POST /api/machines`, `PUT /api/machines/{id}`, `DELETE /api/machines/{id}`, `POST /api/alerts/{id}/acknowledge`, `DELETE /api/alerts/{id}`.

Import `postman_collection.json` into Postman and set `adminKey`.

## Security
Secrets live only in `.env` (git-ignored). Mosquitto requires username/password; in production PostgreSQL and MQTT are not published. Admin endpoints need the API key; demo actions are rate limited (`DEMO_RATE_LIMIT` per `DEMO_RATE_WINDOW` seconds).

## Project layout
`app/` backend (routers, models, rules, MQTT), `app/static/` dashboard, `simulator/` machine simulator, `mosquitto/` broker config, `tests/`, `docker-compose*.yml`, `Caddyfile`.

## Push to GitHub
```bash
git add . && git commit -m "Initial commit: FactoryPulse"
git remote add origin https://github.com/YOUR_USER/factorypulse.git
git push -u origin main
```
Verified status: the full Docker Compose stack (API, PostgreSQL, Mosquitto, simulator) was built and run locally, and the unit and end-to-end tests pass against it. Screenshots above were captured from an earlier local run with PostgreSQL and Mosquitto installed natively, same code. Not yet deployed to the cloud.


