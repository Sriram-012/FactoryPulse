import json

from sqlalchemy import select

from app import rules
from app.db import SessionLocal
from app.models import Alert, Machine
from app.schemas import ReadingIn
from app.security import RateLimiter
from app.services import process_reading

HEADERS = {"X-API-Key": "test-admin-key"}


def test_rules_levels():
    r = rules.evaluate({"temperature": 100, "vibration": 5.5, "pressure": 5})
    assert r == {"temperature": "critical", "vibration": "warning", "pressure": "normal"}
    assert rules.machine_status(r) == "fault"
    assert rules.machine_status({"a": "normal"}) == "normal"


def test_reading_validation():
    try:
        ReadingIn(temperature=20, vibration=-1, pressure=5)
        assert False, "should fail"
    except ValueError:
        pass


def test_rate_limiter():
    rl = RateLimiter()
    assert all(rl.check("ip", 2, 10, now=0) for _ in range(2))
    assert not rl.check("ip", 2, 10, now=1)
    assert rl.check("ip", 2, 10, now=11)


def test_alert_created_then_resolved(client):
    with SessionLocal() as db:
        m = db.scalar(select(Machine).where(Machine.code == "M-001"))
        process_reading(db, m, {"temperature": 100, "vibration": 2, "pressure": 5})
        alert = db.scalar(select(Alert).where(Alert.machine_id == m.id, Alert.sensor == "temperature"))
        assert alert.severity == "critical" and not alert.resolved
        assert m.status == "fault"
        process_reading(db, m, {"temperature": 100, "vibration": 2, "pressure": 5})
        assert len(db.scalars(select(Alert).where(Alert.sensor == "temperature")).all()) == 1  # no duplicate
        process_reading(db, m, {"temperature": 50, "vibration": 2, "pressure": 5})
        db.refresh(alert)
        assert alert.resolved and m.status == "normal"


def test_seeded_machines_and_health(client):
    assert len(client.get("/api/machines").json()) == 5
    assert client.get("/health").json()["database"] == "up"


def test_admin_protection(client):
    body = {"code": "T-100", "name": "Test Lathe"}
    assert client.post("/api/machines", json=body).status_code == 401
    assert client.post("/api/machines", json=body, headers={"X-API-Key": "wrong"}).status_code == 401


def test_machine_crud(client):
    body = {"code": "T-200", "name": "Test Lathe", "location": "Lab"}
    r = client.post("/api/machines", json=body, headers=HEADERS)
    assert r.status_code == 201
    mid = r.json()["id"]
    assert client.post("/api/machines", json=body, headers=HEADERS).status_code == 409
    assert client.put(f"/api/machines/{mid}", json={"name": "Renamed"}, headers=HEADERS).json()["name"] == "Renamed"
    assert client.post("/api/machines", json={"code": "bad code!", "name": "x"}, headers=HEADERS).status_code == 422
    assert client.delete(f"/api/machines/{mid}", headers=HEADERS).status_code == 204
    assert client.get(f"/api/machines/{mid}").status_code == 404


def test_demo_rate_limited(client):
    codes = [client.post("/api/demo/machines/9999/overheat").status_code for _ in range(5)]
    assert 429 in codes


def test_prune_old_readings(client):
    from datetime import datetime, timedelta, timezone

    from app.models import Reading
    from app.services import prune_old_readings

    with SessionLocal() as db:
        m = db.scalar(select(Machine).where(Machine.code == "M-002"))
        old = datetime.now(timezone.utc) - timedelta(hours=10)
        db.add(Reading(machine_id=m.id, temperature=50, vibration=1, pressure=5, created_at=old))
        db.commit()
        assert prune_old_readings(db, 6) >= 1


def test_database_url_normalization():
    import pytest

    from app.config import normalize_database_url

    expected = "postgresql+psycopg://user:pw@ep-demo.neon.tech/neondb?sslmode=require&channel_binding=require"
    variants = [
        "postgresql://user:pw@ep-demo.neon.tech/neondb?sslmode=require&channel_binding=require",
        "postgres://user:pw@ep-demo.neon.tech/neondb?sslmode=require&channel_binding=require",
        "postgresql+psycopg2://user:pw@ep-demo.neon.tech/neondb?sslmode=require&channel_binding=require",
        "  'postgresql://user:pw@ep-demo.neon.tech/neondb?sslmode=require&channel_binding=require'  ",
        "psql 'postgresql://user:pw@ep-demo.neon.tech/neondb?sslmode=require&channel_binding=require'",
        'DATABASE_URL="postgresql://user:pw@ep-demo.neon.tech/neondb?sslmode=require&channel_binding=require"',
    ]
    for raw in variants:
        assert normalize_database_url(raw) == expected

    assert normalize_database_url("sqlite:///test.db") == "sqlite:///test.db"

    secret = "super-secret-pw-999"
    for bad in [
        f"not-a-url-{secret}",
        f"mysql://user:{secret}@host/db",
        f"postgresql://user:{secret}@host:notaport/db",
        f"postgresql://user:{secret}@/onlydb",
        f"postgresql://user:{secret}@onlyhost/",
    ]:
        with pytest.raises(ValueError) as exc:
            normalize_database_url(bad)
        assert secret not in str(exc.value)


def test_resolve_ipv4_hostaddr():
    import ipaddress

    from app.db import resolve_ipv4_hostaddr

    addr = resolve_ipv4_hostaddr("localhost", 5432)
    assert addr is not None and ipaddress.IPv4Address(addr)
    assert resolve_ipv4_hostaddr("127.0.0.1", 5432) is None
    assert resolve_ipv4_hostaddr("nonexistent.invalid", 5432) is None
