import pytest
from fastapi.testclient import TestClient
from src.api import create_app


@pytest.fixture
def client():
    with TestClient(
        create_app(
            "sqlite:///:memory:", admin_username="admin", admin_password="adminpass123"
        )
    ) as c:
        yield c


@pytest.fixture
def admin(client):
    r = client.post(
        "/auth/login", json={"username": "admin", "password": "adminpass123"}
    )
    assert r.status_code == 200
    return {"Authorization": "Bearer " + r.json()["access_token"]}


@pytest.fixture
def user(client):
    client.post("/auth/register", json={"username": "ivan", "password": "userpass123"})
    r = client.post("/auth/login", json={"username": "ivan", "password": "userpass123"})
    assert r.status_code == 200
    return {"Authorization": "Bearer " + r.json()["access_token"]}


@pytest.fixture
def dish(client, admin):
    response = client.post(
        "/dishes",
        headers=admin,
        json={"name": "Паста", "category": "Горячее", "price": 350, "available": True},
    )
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def order(client, user, dish):
    response = client.post(
        "/orders",
        headers=user,
        json={
            "items": [{"dish_id": dish["id"], "quantity": 2}],
            "address": "ул. Ленина, 10",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()
