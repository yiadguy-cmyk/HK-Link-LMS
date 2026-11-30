"""FR-01: shipment CRUD and input validation (boundary values included)."""

import pytest


def test_create_shipment_returns_next_tracking_id(client, login, shipment_payload):
    login()
    response = client.post("/api/shipments", json=shipment_payload())
    body = response.get_json()
    assert response.status_code == 201
    assert body["shipment"]["id"] == "LMS-2026-007"
    assert body["shipment"]["status"] == "Order Created"


def test_create_rejects_zero_weight(client, login, shipment_payload):
    login()
    response = client.post("/api/shipments", json=shipment_payload(weightKg=0))
    assert response.status_code == 400


def test_create_accepts_upper_boundary(client, login, shipment_payload):
    login()
    response = client.post("/api/shipments", json=shipment_payload(weightKg=500))
    assert response.status_code == 201


def test_create_rejects_above_upper_boundary(client, login, shipment_payload):
    login()
    response = client.post("/api/shipments", json=shipment_payload(weightKg=500.01))
    assert response.status_code == 400


def test_create_rejects_missing_receiver(client, login, shipment_payload):
    login()
    response = client.post("/api/shipments", json=shipment_payload(receiverName=""))
    body = response.get_json()
    assert response.status_code == 400
    assert any("Receiver" in item for item in body["details"])


@pytest.mark.xfail(
    strict=False,
    reason="BUG-03: message states 0.1-500 kg but validation only rejects weight <= 0",
)
def test_create_rejects_below_lower_boundary(client, login, shipment_payload):
    login()
    response = client.post("/api/shipments", json=shipment_payload(weightKg=0.05))
    assert response.status_code == 400


def test_update_unknown_shipment_returns_404(client, login, shipment_payload):
    login()
    response = client.put("/api/shipments/LMS-2026-999", json=shipment_payload())
    assert response.status_code == 404


def test_delete_shipment_removes_record(client, login):
    login()
    assert client.delete("/api/shipments/LMS-2026-006").status_code == 200
    assert client.get("/api/public/track/LMS-2026-006").status_code == 404


@pytest.mark.xfail(
    strict=False, reason="BUG-01: FR-06 requires delivered records to be locked"
)
def test_delivered_shipment_is_locked_for_update(client, login, shipment_payload):
    login()
    response = client.put("/api/shipments/LMS-2026-002", json=shipment_payload())
    assert response.status_code == 409


@pytest.mark.xfail(
    strict=False, reason="BUG-02: FR-06 requires delivered records to be locked"
)
def test_delivered_shipment_is_locked_for_delete(client, login):
    login()
    assert client.delete("/api/shipments/LMS-2026-002").status_code == 409
