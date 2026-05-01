from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def login(email: str, password: str) -> str:
    response = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )

    assert response.status_code == 200
    return response.json()["access_token"]


def test_health_check():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_admin_login_success():
    response = client.post(
        "/api/auth/login",
        json={
            "email": "admin@test.com",
            "password": "AdminTest123!",
        },
    )

    assert response.status_code == 200

    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_password_fails():
    response = client.post(
        "/api/auth/login",
        json={
            "email": "admin@test.com",
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401


def test_admin_can_list_users():
    token = login("admin@test.com", "AdminTest123!")

    response = client.get(
        "/api/admin/users",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    data = response.json()
    assert "results" in data
    assert data["total"] >= 3


def test_marketer_cannot_list_users():
    token = login("marketer@test.com", "MarketerTest123!")

    response = client.get(
        "/api/admin/users",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_viewer_can_list_stores():
    token = login("viewer@test.com", "ViewerTest123!")

    response = client.get(
        "/api/admin/stores",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200


def test_viewer_cannot_create_store():
    token = login("viewer@test.com", "ViewerTest123!")

    response = client.post(
        "/api/admin/stores",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "store_id": "S9001",
            "name": "Unauthorized Test Store",
            "store_type": "regular",
            "status": "active",
            "latitude": 42.3555,
            "longitude": -71.0602,
            "address_street": "100 Cambridge St",
            "address_city": "Boston",
            "address_state": "MA",
            "address_postal_code": "02114",
            "address_country": "USA",
            "phone": "617-555-0100",
            "services": ["pickup"],
            "hours_mon": "08:00-22:00",
            "hours_tue": "08:00-22:00",
            "hours_wed": "08:00-22:00",
            "hours_thu": "08:00-22:00",
            "hours_fri": "08:00-22:00",
            "hours_sat": "08:00-22:00",
            "hours_sun": "08:00-22:00",
        },
    )

    assert response.status_code == 403


def test_public_search_by_coordinates():
    response = client.post(
        "/api/stores/search",
        json={
            "latitude": 42.3601,
            "longitude": -71.0589,
            "radius_miles": 100,
        },
    )

    assert response.status_code == 200

    data = response.json()
    assert "searched_location" in data
    assert "applied_filters" in data
    assert "results" in data


def test_public_search_invalid_multiple_inputs():
    response = client.post(
        "/api/stores/search",
        json={
            "address": "Boston, MA",
            "latitude": 42.3601,
            "longitude": -71.0589,
            "radius_miles": 10,
        },
    )

    assert response.status_code == 400