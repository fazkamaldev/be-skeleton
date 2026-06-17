import os

import httpx
import pytest

BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8080")


@pytest.fixture(scope="module")
def client() -> httpx.Client:
    with httpx.Client(base_url=BASE_URL, timeout=10.0) as http_client:
        yield http_client


@pytest.fixture(scope="module", autouse=True)
def require_healthy_api(client: httpx.Client) -> None:
    response = client.get("/health")
    if response.status_code != 200:
        pytest.skip(f"API not healthy at {BASE_URL}: {response.status_code}")


def test_health_ok(client: httpx.Client) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "db": "up"}


def test_create_list_get_update_patch_delete(client: httpx.Client) -> None:
    create_response = client.post(
        "/api/site-settings",
        json={"site_key": "test_key", "site_value": "test_value"},
    )
    assert create_response.status_code == 201
    created = create_response.json()
    assert created["site_key"] == "test_key"
    assert created["site_value"] == "test_value"
    setting_id = created["id"]

    list_response = client.get("/api/site-settings")
    assert list_response.status_code == 200
    assert any(item["id"] == setting_id for item in list_response.json())

    get_response = client.get(f"/api/site-settings/{setting_id}")
    assert get_response.status_code == 200
    assert get_response.json()["id"] == setting_id

    put_response = client.put(
        f"/api/site-settings/{setting_id}",
        json={"site_key": "test_key", "site_value": "updated_value"},
    )
    assert put_response.status_code == 200
    assert put_response.json()["site_value"] == "updated_value"

    patch_response = client.patch(
        f"/api/site-settings/{setting_id}",
        json={"site_value": "patched_value"},
    )
    assert patch_response.status_code == 200
    assert patch_response.json()["site_value"] == "patched_value"

    delete_response = client.delete(f"/api/site-settings/{setting_id}")
    assert delete_response.status_code == 204
    assert delete_response.text == ""


def test_get_not_found(client: httpx.Client) -> None:
    response = client.get("/api/site-settings/999999")
    assert response.status_code == 404
    assert response.json() == {"detail": "Setting not found"}


def test_duplicate_site_key_conflict(client: httpx.Client) -> None:
    first = client.post(
        "/api/site-settings",
        json={"site_key": "dup_key", "site_value": "one"},
    )
    assert first.status_code == 201
    setting_id = first.json()["id"]

    duplicate = client.post(
        "/api/site-settings",
        json={"site_key": "dup_key", "site_value": "two"},
    )
    assert duplicate.status_code == 409

    client.delete(f"/api/site-settings/{setting_id}")


def test_invalid_body_validation(client: httpx.Client) -> None:
    response = client.post("/api/site-settings", json={"site_key": ""})
    assert response.status_code == 422
