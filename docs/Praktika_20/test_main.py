import pytest
from fastapi.testclient import TestClient
from main import create_app


@pytest.fixture
def c():
    with TestClient(create_app("sqlite:///:memory:")) as client:
        yield client


def test_health(c):
    assert c.get("/health").json()["status"] == "ok"


def test_empty(c):
    assert c.get("/dishes").json() == []


def test_customer(c):
    assert c.post("/customers", json={"name": "Иван"}).status_code == 201


def test_dish(c):
    assert c.post("/dishes", json={"name": "Паста", "price": 350}).status_code == 201


def test_invalid_price(c):
    assert c.post("/dishes", json={"name": "Паста", "price": -1}).status_code == 422


def test_duplicate(c):
    assert c.post("/dishes", json={"name": "Паста", "price": 350}).status_code == 201
    assert c.post("/dishes", json={"name": "Паста", "price": 350}).status_code == 409


def test_order(c):
    c.post("/customers", json={"name": "Иван"})
    c.post("/dishes", json={"name": "Паста", "price": 350})
    assert (
        c.post("/orders", json={"customer_id": 1, "dish_id": 1, "quantity": 2}).json()[
            "total"
        ]
        == 700
    )


def test_no_customer(c):
    assert (
        c.post(
            "/orders", json={"customer_id": 99, "dish_id": 1, "quantity": 2}
        ).status_code
        == 404
    )


def test_list_orders(c):
    c.post("/customers", json={"name": "Иван"})
    c.post("/dishes", json={"name": "Паста", "price": 350})
    c.post("/orders", json={"customer_id": 1, "dish_id": 1, "quantity": 2})
    assert len(c.get("/orders").json()) == 1
