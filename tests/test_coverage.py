"""Coverage for the requirements that the first test pass did not reach:
FR-03 (dashboard data), FR-04 (driver sees only own shipments) and FR-11
(database export / reset)."""


def test_dashboard_payload_supports_kpi_counts(client, login):
    """FR-03: the admin dashboard aggregates the lifecycle state of every shipment."""
    login()
    body = client.get("/api/shipments").get_json()
    shipments = body["shipments"]

    assert len(shipments) == 6
    assert set(item["status"] for item in shipments) <= {
        "Order Created",
        "Picked Up",
        "Sorting Hub (Kwai Chung)",
        "Out for Delivery",
        "Delivered",
    }
    assert body["nextTrackingId"].startswith("LMS-2026-")


def test_driver_only_sees_own_shipments(client, login):
    """FR-04: a driver's manifest is filtered by driverId."""
    login("driver_hui", "driver123")
    shipments = client.get("/api/shipments").get_json()["shipments"]

    assert shipments, "driver_hui must have at least one assigned shipment"
    assert {item["driverId"] for item in shipments} == {"DRV-308"}


def test_admin_can_export_database(client, login):
    """FR-11: the export endpoint returns a valid SQLite file."""
    login()
    response = client.get("/api/db/export")

    assert response.status_code == 200
    assert response.data.startswith(b"SQLite format 3")


def test_admin_can_reset_database(client, login, shipment_payload):
    """FR-11: resetting restores the seeded dataset."""
    login()
    created = client.post("/api/shipments", json=shipment_payload())
    assert created.status_code == 201

    assert client.post("/api/db/reset").status_code == 200

    shipments = client.get("/api/shipments").get_json()["shipments"]
    assert len(shipments) == 6
    assert all(item["id"] <= "LMS-2026-006" for item in shipments)
