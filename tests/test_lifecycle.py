"""FR-05 / FR-06: the five-stage lifecycle and its guards."""


def _shipment(client, shipment_id):
    payload = client.get("/api/shipments").get_json()["shipments"]
    return next(item for item in payload if item["id"] == shipment_id)


def test_advance_without_driver_is_rejected(client, login):
    # LMS-2026-005 is still "Order Created" with no driver assigned (NFR-02 guard)
    login()
    response = client.post("/api/shipments/LMS-2026-005/advance")
    assert response.status_code == 400


def test_advance_moves_one_stage_and_appends_log(client, login):
    login()
    before = _shipment(client, "LMS-2026-004")
    assert before["status"] == "Picked Up"

    response = client.post("/api/shipments/LMS-2026-004/advance")
    after = _shipment(client, "LMS-2026-004")

    assert response.status_code == 200
    assert after["status"] == "Sorting Hub (Kwai Chung)"
    assert len(after["history"]) == len(before["history"]) + 1


def test_full_lifecycle_reaches_delivered(client, login):
    login()
    for _ in range(3):
        assert client.post("/api/shipments/LMS-2026-004/advance").status_code == 200
    assert _shipment(client, "LMS-2026-004")["status"] == "Delivered"


def test_advance_past_delivered_is_rejected(client, login):
    login()
    response = client.post("/api/shipments/LMS-2026-002/advance")
    assert response.status_code == 400


def test_driver_can_advance_own_shipment(client, login):
    # driver_hui owns DRV-308, which is assigned to LMS-2026-004
    login("driver_hui", "driver123")
    assert client.post("/api/shipments/LMS-2026-004/advance").status_code == 200


def test_driver_cannot_advance_another_drivers_shipment(client, login):
    login("driver_chan", "driver123")
    assert client.post("/api/shipments/LMS-2026-004/advance").status_code == 403
