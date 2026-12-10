"""Real end-to-end test: publish over MQTT -> API stores in PostgreSQL -> read via REST.
Run against a live stack:  docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d
  $env:E2E_API_URL="http://localhost:8000"; $env:MQTT_HOST="localhost"; pytest tests/test_e2e.py
Reads MQTT_USER / MQTT_PASSWORD / ADMIN_API_KEY from the environment (or .env)."""
import json
import os
import time

import httpx
import paho.mqtt.client as mqtt
import pytest

API = os.getenv("E2E_API_URL")
pytestmark = pytest.mark.skipif(not API, reason="set E2E_API_URL to run the end-to-end test")


def wait_for(fn, timeout=20):
    end = time.time() + timeout
    while time.time() < end:
        result = fn()
        if result:
            return result
        time.sleep(1)
    return None


def test_mqtt_to_database_to_alert():
    admin = {"X-API-Key": os.environ["REAL_ADMIN_API_KEY"]}
    code = "E2E-" + str(int(time.time()))
    machine = httpx.post(f"{API}/api/machines", json={"code": code, "name": "E2E Machine"}, headers=admin).json()
    try:
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        c.username_pw_set(os.environ["REAL_MQTT_USER"], os.environ["REAL_MQTT_PASSWORD"])
        c.connect(os.getenv("MQTT_HOST", "localhost"), int(os.getenv("MQTT_PORT", "1883")))
        c.loop_start()
        payload = json.dumps({"temperature": 120.5, "vibration": 2.0, "pressure": 5.0})
        c.publish(f"factorypulse/machines/{code}/readings", payload, qos=1).wait_for_publish()
        c.loop_stop()

        rows = wait_for(lambda: httpx.get(f"{API}/api/machines/{machine['id']}/readings").json())
        assert rows and rows[-1]["temperature"] == 120.5
        alerts = httpx.get(f"{API}/api/alerts?machine_id={machine['id']}").json()
        assert any(a["sensor"] == "temperature" and a["severity"] == "critical" for a in alerts)
        assert httpx.get(f"{API}/api/machines/{machine['id']}").json()["status"] == "fault"
    finally:
        httpx.delete(f"{API}/api/machines/{machine['id']}", headers=admin)

