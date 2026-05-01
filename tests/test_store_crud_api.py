import random

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def login_admin() -> str:
    response = client.post(
        "/api/auth/login",
        json={
            "email": "admin@test.com",
            "password": "AdminTest123!",
        },
    )

    assert response.status_code == 200
    return response.json()["access_token"]


def test_admin_store_crud_flow():
    token = login_admin()
    headers = {"Authorization": f"Bearer {token}"}

    store_id = f"S{random.randint(9000, 9999)}"

    store_payload = {
        "store_id": store_id,
        "name": "Pytest Store",
        "store_type": "regular",
        "status": "active",
        "latitude": 42.3555,
        "longitude": -71.0602,
        "address_street": "100 Cambridge St",
        "address_city": "Boston",
        "address_state": "MA",
        "address_postal_code": "02114",
        "address_country": "USA",
        "phone": "617-555-9100",
        "services": ["pickup", "returns"],
        "hours_mon": "08:00-22:00",
        "hours_tue": "08:00-22:00",
        "hours_wed": "08:00-22:00",
        "hours_thu": "08:00-22:00",
        "hours_fri": "08:00-22:00",
        "hours_sat": "08:00-22:00",
        "hours_sun": "08:00-22:00",
    }

    create_response = client.post(
        "/api/admin/stores",
        headers=headers,
        json=store_payload,
    )

    assert create_response.status_code == 201

    get_response = client.get(f"/api/admin/stores/{store_id}", headers=headers)

    assert get_response.status_code == 200
    assert get_response.json()["store_id"] == store_id

    patch_response = client.patch(
        f"/api/admin/stores/{store_id}",
        headers=headers,
        json={
            "name": "Pytest Store Updated",
            "services": ["pickup"],
            "hours_sun": "closed",
        },
    )

    assert patch_response.status_code == 200
    assert patch_response.json()["name"] == "Pytest Store Updated"
    assert patch_response.json()["services"] == ["pickup"]
    assert patch_response.json()["hours_sun"] == "closed"

    delete_response = client.delete(f"/api/admin/stores/{store_id}", headers=headers)

    assert delete_response.status_code == 200

    get_after_delete = client.get(f"/api/admin/stores/{store_id}", headers=headers)

    assert get_after_delete.status_code == 200
    assert get_after_delete.json()["status"] == "inactive"