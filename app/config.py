"""Settings read from environment variables (.env in Docker)."""
import os
import re


def _get(name, default=None):
    return os.getenv(name, default)


def _db_url():
    # Hosted providers (Neon) give postgresql://...; SQLAlchemy needs the psycopg driver name.
    url = _get("DATABASE_URL")
    if url:
        return re.sub(r"^postgres(ql)?://", "postgresql+psycopg://", url)
    return (
    "postgresql+psycopg://{u}:{p}@{h}:5432/{d}".format(
        u=_get("POSTGRES_USER", "factorypulse"),
        p=_get("POSTGRES_PASSWORD", ""),
        h=_get("POSTGRES_HOST", "localhost"),
        d=_get("POSTGRES_DB", "factorypulse"),
    )
    )


DATABASE_URL = _db_url()
MQTT_HOST = _get("MQTT_HOST", "localhost")
MQTT_PORT = int(_get("MQTT_PORT", "1883"))
MQTT_USER = _get("MQTT_USER", "")
MQTT_PASSWORD = _get("MQTT_PASSWORD", "")
ADMIN_API_KEY = _get("ADMIN_API_KEY", "")
ENABLE_MQTT = _get("ENABLE_MQTT", "true").lower() == "true"
DEMO_RATE_LIMIT = int(_get("DEMO_RATE_LIMIT", "5"))
DEMO_RATE_WINDOW = int(_get("DEMO_RATE_WINDOW", "60"))

TOPIC_READINGS = "factorypulse/machines/+/readings"
TOPIC_COMMAND = "factorypulse/machines/{code}/command"
RETENTION_HOURS = int(_get("RETENTION_HOURS", "24"))

