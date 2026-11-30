"""FR-09 / FR-10: authentication, session handling and role separation."""


def test_login_success(client):
    response = client.post(
        "/api/auth/login", json={"username": "admin", "password": "admin123"}
    )
    body = response.get_json()
    assert response.status_code == 200
    assert body["user"]["role"] == "admin"


def test_login_wrong_password_is_rejected(client):
    response = client.post(
        "/api/auth/login", json={"username": "admin", "password": "wrong"}
    )
    assert response.status_code == 401


def test_login_missing_fields_is_rejected(client):
    response = client.post("/api/auth/login", json={"username": "", "password": ""})
    assert response.status_code == 400


def test_me_before_login(client):
    assert client.get("/api/auth/me").get_json()["authenticated"] is False


def test_me_after_login(client, login):
    login()
    body = client.get("/api/auth/me").get_json()
    assert body["authenticated"] is True
    assert body["user"]["username"] == "admin"


def test_logout_clears_session(client, login):
    login()
    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").get_json()["authenticated"] is False


def test_protected_route_requires_login(client):
    # FR-10: unauthenticated access must be rejected, not silently rendered
    assert client.get("/api/shipments").status_code == 401


def test_driver_cannot_create_shipment(client, login, shipment_payload):
    login("driver_hui", "driver123")
    response = client.post("/api/shipments", json=shipment_payload())
    assert response.status_code == 403
