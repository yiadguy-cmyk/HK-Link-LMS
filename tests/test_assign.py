"""FR-02: driver assignment and vehicle-capacity checks."""

import pytest


def test_assign_driver(client, login):
    login()
    response = client.patch(
        "/api/shipments/LMS-2026-005/assign", json={"driverId": "DRV-402"}
    )
    assert response.status_code == 200
    assert response.get_json()["shipment"]["driverId"] == "DRV-402"


def test_assign_unknown_driver_returns_404(client, login):
    login()
    response = client.patch(
        "/api/shipments/LMS-2026-005/assign", json={"driverId": "DRV-999"}
    )
    assert response.status_code == 404


@pytest.mark.xfail(
    strict=False,
    reason="BUG-04: FR-02 requires the assignment to respect maxCapacityKg",
)
def test_assign_rejects_overweight_shipment(client, login, shipment_payload):
    login()
    created = client.post("/api/shipments", json=shipment_payload(weightKg=90))
    shipment_id = created.get_json()["shipment"]["id"]

    # DRV-402 carries at most 80 kg
    response = client.patch(
        f"/api/shipments/{shipment_id}/assign", json={"driverId": "DRV-402"}
    )
    assert response.status_code == 400
