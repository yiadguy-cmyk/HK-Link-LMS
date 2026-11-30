"""
Test fixtures for the HK-Link LMS API.

Each test runs against a throw-away SQLite file so the demo data in
hk_link_lms.db is never touched. app.py keeps DB_PATH at module level, so it is
monkeypatched here before the schema is created.

Note: a plain tempfile is used instead of pytest's tmp_path so the suite also
runs in restricted environments where creating directories under the system
temp root is not permitted.
"""

import os
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as app_module
import db as app_db


@pytest.fixture
def client(monkeypatch):
    handle, db_path = tempfile.mkstemp(prefix="lms-test-", suffix=".db")
    os.close(handle)

    monkeypatch.setattr(app_db, "DB_PATH", db_path)
    app_db.init_db(force_reset=True)
    app_module.app.config.update(TESTING=True, SECRET_KEY="test-secret")

    with app_module.app.test_client() as test_client:
        yield test_client

    try:
        os.remove(db_path)
    except OSError:
        pass


@pytest.fixture
def login(client):
    def _login(username="admin", password="admin123"):
        response = client.post(
            "/api/auth/login", json={"username": username, "password": password}
        )
        assert response.status_code == 200, response.get_json()
        return response

    return _login


@pytest.fixture
def shipment_payload():
    def _payload(**overrides):
        data = {
            "senderName": "Test Sender Ltd",
            "originDistrict": "Sha Tin",
            "receiverName": "Test Receiver",
            "receiverPhone": "+852 9000 0000",
            "destAddress": "1 Test Road, Kowloon",
            "weightKg": 10,
            "priority": "Standard",
            "packageDesc": "Test parcel",
            "driverId": "",
        }
        data.update(overrides)
        return data

    return _payload
