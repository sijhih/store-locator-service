from pathlib import Path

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


def test_csv_import_stores_50():
    token = login_admin()

    csv_path = Path("data/stores_50.csv")
    assert csv_path.exists()

    with csv_path.open("rb") as file:
        response = client.post(
            "/api/admin/stores/import",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": ("stores_50.csv", file, "text/csv")},
        )

    assert response.status_code == 200

    data = response.json()
    assert data["total_rows"] == 50
    assert data["failed"] == 0
    assert data["created"] + data["updated"] == 50


def test_csv_import_rejects_non_csv_file():
    token = login_admin()

    response = client.post(
        "/api/admin/stores/import",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("bad.txt", b"not,a,csv", "text/plain")},
    )

    assert response.status_code == 400