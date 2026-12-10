# Build Status
Status: COMPLETE
Last updated: 2026-12-10

Live URL: https://factorypulse-9ai7.onrender.com/
Swagger Docs: https://factorypulse-9ai7.onrender.com/docs
Health Check: https://factorypulse-9ai7.onrender.com/health
GitHub: https://github.com/Sriram-012/FactoryPulse

Verified:
- Backend (FastAPI, SQLAlchemy, psycopg, Paho MQTT), simulator, responsive dashboard, Postman collection, docs, and INTERVIEW_GUIDE.md complete.
- Local Docker Compose stack (api, db, mqtt, simulator) verified; 11 unit/API tests + 1 real MQTT-to-PostgreSQL end-to-end test passed.
- Render Free + Neon PostgreSQL deployment live and verified:
  - GET / -> HTTP 200
  - GET /docs -> HTTP 200
  - GET /health -> HTTP 200 {"status":"ok","database":"up","mqtt":"up"}
  - Live simulated readings active for M-001..M-005
  - POST /api/demo/machines/1/overheat -> M-001 fault (98.56 C) with vibration:warning and temperature:critical alerts; cooldown verified.
- Secrets verified excluded from Git (.env untracked and ignored).
