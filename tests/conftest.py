import os
import tempfile

# Must be set before the app is imported: unit tests use SQLite and no MQTT.
# Keep real credentials for the e2e test before overriding them for unit tests.
for _k in ('ADMIN_API_KEY', 'MQTT_USER', 'MQTT_PASSWORD'):
    os.environ.setdefault('REAL_' + _k, os.environ.get(_k, ''))
_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(_tmp, "test.db")
os.environ["ENABLE_MQTT"] = "false"
os.environ["ADMIN_API_KEY"] = "test-admin-key"
os.environ["DEMO_RATE_LIMIT"] = "3"

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c

