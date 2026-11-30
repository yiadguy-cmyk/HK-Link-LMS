"""FR-07 / FR-08 / NFR-04: public tracking, negative lookups and data exposure."""

import pytest


def test_track_existing_shipment(client):
    response = client.get("/api/public/track/LMS-2026-001")
    body = response.get_json()
    assert response.status_code == 200
    assert body["shipment"]["id"] == "LMS-2026-001"
    assert body["shipment"]["history"], "checkpoint timeline must not be empty"


def test_track_is_case_insensitive(client):
    assert client.get("/api/public/track/lms-2026-002").status_code == 200


def test_track_unknown_identifier_returns_404(client):
    response = client.get("/api/public/track/LMS-9999-404")
    body = response.get_json()
    assert response.status_code == 404
    assert body["code"] == 404


@pytest.mark.xfail(
    strict=False,
    reason="BUG-06: public endpoint exposes full receiver contact details (NFR-04)",
)
def test_public_payload_masks_contact_details(client):
    body = client.get("/api/public/track/LMS-2026-002").get_json()
    assert "*" in body["shipment"]["receiverPhone"]
