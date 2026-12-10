"""Settings read from environment variables (.env in Docker)."""
import os
import re

from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError


def _get(name, default=None):
    return os.getenv(name, default)


def normalize_database_url(raw: str | None) -> str:
    """Validate and normalize DATABASE_URL for SQLAlchemy + psycopg without leaking secrets."""
    if not raw or not raw.strip():
        return URL.create(
            "postgresql+psycopg",
            username=_get("POSTGRES_USER", "factorypulse"),
            password=_get("POSTGRES_PASSWORD", ""),
            host=_get("POSTGRES_HOST", "localhost"),
            port=int(_get("POSTGRES_PORT", "5432")),
            database=_get("POSTGRES_DB", "factorypulse"),
        ).render_as_string(hide_password=False)

    cleaned = raw.strip()
    cleaned = re.sub(r"^DATABASE_URL\s*=\s*", "", cleaned, flags=re.IGNORECASE).strip()
    cleaned = re.sub(r"^psql\s+", "", cleaned, flags=re.IGNORECASE).strip()
    while len(cleaned) >= 2 and cleaned[0] == cleaned[-1] and cleaned[0] in ("'", '"'):
        cleaned = cleaned[1:-1].strip()

    if cleaned.lower().startswith("sqlite:"):
        try:
            make_url(cleaned)
        except ArgumentError:
            raise ValueError("Invalid sqlite DATABASE_URL format") from None
        return cleaned

    if not re.match(r"^postgres(?:ql)?(?:\+[a-z0-9_]+)?://", cleaned, flags=re.IGNORECASE):
        raise ValueError(
            "Invalid DATABASE_URL: expected postgresql://<user>:<password>@<host>/<database>?sslmode=require"
        )

    normalized = re.sub(
        r"^postgres(?:ql)?(?:\+[a-z0-9_]+)?://",
        "postgresql+psycopg://",
        cleaned,
        count=1,
        flags=re.IGNORECASE,
    )

    try:
        parsed = make_url(normalized)
    except ArgumentError:
        raise ValueError(
            "Invalid DATABASE_URL format. Expected postgresql://<user>:<password>@<host>/<database>?sslmode=require"
        ) from None

    if not parsed.host or not parsed.database:
        raise ValueError("Invalid DATABASE_URL: missing host or database name")

    return normalized


DATABASE_URL = normalize_database_url(_get("DATABASE_URL"))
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

