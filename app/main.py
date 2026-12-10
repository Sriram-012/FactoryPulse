import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select, text

from app import config, mqtt_client
from app.db import Base, SessionLocal, engine
from app.models import Machine
from app.routers import alerts, demo, machines

logging.basicConfig(level=logging.INFO)
STATIC = Path(__file__).parent / "static"

SEED_MACHINES = [
    ("M-001", "CNC Milling Machine", "Bay A"),
    ("M-002", "Hydraulic Press", "Bay A"),
    ("M-003", "Air Compressor", "Utility Room"),
    ("M-004", "Conveyor Motor", "Bay B"),
    ("M-005", "Injection Molder", "Bay C"),
]


def init_db(retries: int = 6):
    for attempt in range(retries):
        try:
            Base.metadata.create_all(engine)
            break
        except Exception as exc:
            if attempt == retries - 1:
                raise
            delay = min(2 ** attempt, 8)
            logging.warning("Database init attempt %d/%d failed (%s); retrying in %ds", attempt + 1, retries, type(exc).__name__, delay)
            time.sleep(delay)
    with SessionLocal() as db:
        if db.scalar(select(Machine.id).limit(1)) is None:
            for code, name, loc in SEED_MACHINES:
                db.add(Machine(code=code, name=name, location=loc))
            db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    if config.ENABLE_MQTT:
        mqtt_client.start()
        for _ in range(40):
            if mqtt_client.connected:
                break
            time.sleep(0.05)
    yield
    if config.ENABLE_MQTT:
        mqtt_client.stop()


app = FastAPI(
    title="FactoryPulse API",
    description="Industrial machine monitoring. All machines and readings are simulated.",
    version="1.0.0",
    lifespan=lifespan,
)
app.include_router(machines.router)
app.include_router(alerts.router)
app.include_router(demo.router)


@app.get("/health", tags=["health"])
def health():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False
    mqtt_ok = mqtt_client.connected if config.ENABLE_MQTT else False
    ok = db_ok and (mqtt_ok or not config.ENABLE_MQTT)
    payload = {
        "status": "ok" if ok else "degraded",
        "database": "up" if db_ok else "down",
        "mqtt": "up" if mqtt_ok else "down",
    }
    return JSONResponse(payload, status_code=200 if ok else 503)


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
