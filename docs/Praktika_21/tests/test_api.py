import pytest


def test_01_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_02_public_menu(client):
    assert client.get("/dishes").status_code == 200


def test_03_register(client):
    assert (
        client.post(
            "/auth/register", json={"username": "ivan", "password": "userpass123"}
        ).status_code
        == 201
    )


def test_04_duplicate(client):
    payload = {"username": "ivan", "password": "userpass123"}
    client.post("/auth/register", json=payload)
    assert client.post("/auth/register", json=payload).status_code == 409


def test_05_login_wrong(client):
    assert (
        client.post(
            "/auth/login", json={"username": "admin", "password": "bad"}
        ).status_code
        == 401
    )


def test_06_login_good(client):
    assert (
        client.post(
            "/auth/login", json={"username": "admin", "password": "adminpass123"}
        ).status_code
        == 200
    )


def test_07_unauthorized_order(client):
    assert client.get("/orders").status_code == 401


def test_08_forbidden_dish(client, user):
    assert (
        client.post(
            "/dishes",
            headers=user,
            json={"name": "Тест", "category": "Тест", "price": 100},
        ).status_code
        == 403
    )


def test_09_admin_create_dish(client, admin):
    assert (
        client.post(
            "/dishes",
            headers=admin,
            json={"name": "Суп", "category": "Первое", "price": 200},
        ).status_code
        == 201
    )


def test_10_duplicate_dish(client, admin, dish):
    assert (
        client.post(
            "/dishes",
            headers=admin,
            json={"name": "Паста", "category": "Горячее", "price": 200},
        ).status_code
        == 409
    )


def test_11_get_dish(client, dish):
    assert client.get(f"/dishes/{dish['id']}").json()["name"] == "Паста"


def test_12_missing_dish(client):
    assert client.get("/dishes/999").status_code == 404


def test_13_filter(client, admin, dish):
    assert len(client.get("/dishes?category=Горячее").json()) == 1


def test_14_sort(client, admin, dish):
    assert client.get("/dishes?sort=price").status_code == 200


def test_15_invalid_sort(client):
    assert client.get("/dishes?sort=invalid").status_code == 422


def test_16_patch_dish(client, admin, dish):
    assert (
        client.patch(
            f"/dishes/{dish['id']}", headers=admin, json={"price": 500}
        ).json()["price"]
        == 500
    )


def test_17_invalid_price(client, admin):
    assert (
        client.post(
            "/dishes", headers=admin, json={"name": "А", "category": "Б", "price": -1}
        ).status_code
        == 422
    )


def test_18_delete_dish(client, admin, dish):
    assert client.delete(f"/dishes/{dish['id']}", headers=admin).status_code == 204


def test_19_create_order(client, user, order):
    assert order["total"] == 700


def test_20_empty_order(client, user):
    assert (
        client.post(
            "/orders", headers=user, json={"items": [], "address": "ул. Ленина, 10"}
        ).status_code
        == 422
    )


def test_21_missing_dish_order(client, user):
    assert (
        client.post(
            "/orders",
            headers=user,
            json={
                "items": [{"dish_id": 999, "quantity": 1}],
                "address": "ул. Ленина, 10",
            },
        ).status_code
        == 404
    )


def test_22_unavailable_dish(client, admin, user, dish):
    client.patch(f"/dishes/{dish['id']}", headers=admin, json={"available": False})
    assert (
        client.post(
            "/orders",
            headers=user,
            json={
                "items": [{"dish_id": dish["id"], "quantity": 1}],
                "address": "ул. Ленина, 10",
            },
        ).status_code
        == 409
    )


def test_23_order_get(client, user, order):
    assert client.get(f"/orders/{order['id']}", headers=user).status_code == 200


def test_24_list_order(client, user, order):
    assert len(client.get("/orders", headers=user).json()) == 1


def test_25_status_user_forbidden(client, user, order):
    assert (
        client.patch(
            f"/orders/{order['id']}/status", headers=user, json={"status": "delivered"}
        ).status_code
        == 403
    )


def test_26_status_admin(client, admin, order):
    assert (
        client.patch(
            f"/orders/{order['id']}/status", headers=admin, json={"status": "preparing"}
        ).json()["status"]
        == "preparing"
    )


def test_27_invalid_transition(client, admin, order):
    assert (
        client.patch(
            f"/orders/{order['id']}/status", headers=admin, json={"status": "delivered"}
        ).status_code
        == 409
    )


def test_28_cancel(client, user, order):
    assert (
        client.post(f"/orders/{order['id']}/cancel", headers=user).json()["status"]
        == "cancelled"
    )


def test_29_deliveries(client, user, order):
    assert len(client.get("/deliveries", headers=user).json()) == 1


def test_30_admin_delete(client, admin, order):
    assert client.delete(f"/orders/{order['id']}", headers=admin).status_code == 204


def test_31_dish_cannot_delete(client, admin, order, dish):
    assert client.delete(f"/dishes/{dish['id']}", headers=admin).status_code == 409


def test_32_missing_order(client, user):
    assert client.get("/orders/999", headers=user).status_code == 404


def test_33_second_user_cannot_read(client, user, order):
    client.post("/auth/register", json={"username": "anna", "password": "strongpass"})
    token = client.post(
        "/auth/login", json={"username": "anna", "password": "strongpass"}
    ).json()["access_token"]
    assert (
        client.get(
            f"/orders/{order['id']}", headers={"Authorization": "Bearer " + token}
        ).status_code
        == 403
    )


def test_34_bad_token(client):
    assert (
        client.get("/orders", headers={"Authorization": "Bearer broken"}).status_code
        == 401
    )
