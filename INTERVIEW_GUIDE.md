# Interview Guide

## Architecture
Simulator (Python, paho) --MQTT--> Mosquitto broker --MQTT--> FastAPI backend (paho subscriber) --> PostgreSQL.
Dashboard (HTML/CSS/JS) polls the REST API every 3 seconds. The "Simulate overheating" button calls the API, which publishes an MQTT command that the simulator receives.

## Code workflow
1. `simulator/simulator.py` publishes JSON readings for 5 machines to `factorypulse/machines/<code>/readings`.
2. `app/mqtt_client.py` receives each message, validates it (`ReadingIn`) and calls `services.process_reading`.
3. `app/services.py` saves the reading, compares it with `app/rules.py` thresholds, opens/escalates/resolves alerts and updates machine status.
4. `app/routers/*` expose CRUD, readings, alerts and demo actions; `app/security.py` has the API key check and rate limiter.
5. `app/static/` renders cards, charts and alerts.

## Technologies
- **FastAPI**: typed REST framework, automatic validation and Swagger at `/docs`.
- **PostgreSQL + SQLAlchemy**: relational storage of machines, readings, alerts.
- **MQTT / Mosquitto / Paho**: lightweight publish-subscribe protocol common in IoT.
- **Docker Compose**: runs all services identically anywhere; Caddy adds HTTPS.
- **pytest**: unit tests (SQLite) and one real end-to-end test (MQTT + PostgreSQL).

## 10 interview questions
1. **Why MQTT instead of HTTP for sensors?** It is lightweight, keeps one connection open, supports publish-subscribe and QoS, and suits unreliable networks.
2. **What is the flow of one reading?** Simulator publishes, broker routes, backend subscriber validates and stores, rules create alerts, dashboard reads via REST.
3. **How does fault detection work?** Each sensor value is compared with warning and critical limits in `rules.py`; a critical value gives machine status "fault" and a maintenance alert.
4. **How do you avoid duplicate alerts?** Only one unresolved alert per machine and sensor is kept; it resolves when readings return to normal.
5. **How are admin endpoints protected?** Create/update/delete and alert changes require an `X-API-Key` header compared in constant time with `ADMIN_API_KEY` from `.env`.
6. **How is the public demo button protected?** An in-memory per-IP rate limiter returns HTTP 429. With several API workers you would use Redis instead.
7. **How are secrets managed?** In `.env` (git-ignored); `.env.example` has placeholders only. Mosquitto's password file is generated at container start.
8. **Why is MQTT not public in production?** Only the Docker private network can reach it, which shrinks the attack surface; only Caddy exposes 80/443.
9. **How does data persist?** PostgreSQL stores data in the `pgdata` Docker volume.
10. **What would you improve?** Alembic migrations, WebSockets instead of polling, TLS for MQTT, per-machine thresholds, user login, data retention for old readings.
