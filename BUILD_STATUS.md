# Build Status
Last updated: 2026-12-10

Done: backend, simulator, dashboard, Docker files, tests, Postman, docs.
Verified with Docker Compose (Docker 29.10.1): all 4 services (api, db, mqtt, simulator) healthy; /health = ok/up/up; readings stored in PostgreSQL; overheat button drives M-00x to fault via MQTT command; unit tests 8 passed; end-to-end test passed against the containers; `.env` is git-ignored and not tracked.
Fixes this session: compose now forces POSTGRES_HOST=db and MQTT_HOST=mqtt for containers; Mosquitto password file creation fixed (rm -f, chown).

NOT done (blockers): cloud deployment and live URL (needs VPS + domain, see DEPLOYMENT.md), GitHub push (needs repo URL), README screenshots were taken from the earlier WSL run, not the Docker run.

Run: `docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build`
Test: export .env values with POSTGRES_HOST/MQTT_HOST=localhost, then `E2E_API_URL=http://localhost:8000 pytest`.

Render prep (2026-12-10): Dockerfile.render + deploy/render/ (supervisord: mosquitto, api, simulator), render.yaml, DATABASE_URL support (postgres:// normalised to psycopg), SIM_INTERVAL=10, RETENTION_HOURS pruning. Built and run locally against Postgres: health ok, overheat works, 9 tests pass. NOT yet deployed on Render; user must enter DATABASE_URL and ADMIN_API_KEY in Render.

