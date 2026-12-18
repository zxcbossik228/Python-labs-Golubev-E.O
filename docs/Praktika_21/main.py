"""Лабораторная №21, вариант 5 — итоговый проект ресторана, уровень A.
python main.py --demo — полный цикл заказа с проверкой прав.
python main.py — FastAPI сервер с БД из DATABASE_URL.
"""

import os
import sys
from src.api import create_app

app = create_app()


def demo():
    from fastapi.testclient import TestClient

    with TestClient(
        create_app(
            "sqlite:///:memory:", admin_username="admin", admin_password="adminpass123"
        )
    ) as client:

        def req(method, url, token=None, data=None):
            headers = {"Authorization": f"Bearer {token}"} if token else {}
            response = client.request(method, url, json=data, headers=headers)
            print(
                method,
                url,
                response.status_code,
                (
                    "{access_token: [скрыт], token_type: bearer}"
                    if url == "/auth/login" and response.status_code == 200
                    else str(response.json())[:220]
                )
                if response.content
                else "",
            )
            return response

        req("GET", "/health")
        req(
            "POST",
            "/auth/register",
            data={"username": "ivan", "password": "userpass123"},
        )
        admin = req(
            "POST",
            "/auth/login",
            data={"username": "admin", "password": "adminpass123"},
        ).json()["access_token"]
        user = req(
            "POST", "/auth/login", data={"username": "ivan", "password": "userpass123"}
        ).json()["access_token"]
        req(
            "POST",
            "/dishes",
            admin,
            {"name": "Паста", "category": "Горячее", "price": 350, "available": True},
        )
        req(
            "POST",
            "/dishes",
            admin,
            {"name": "Суп", "category": "Первое", "price": 210, "available": True},
        )
        order = req(
            "POST",
            "/orders",
            user,
            {
                "items": [{"dish_id": 1, "quantity": 2}, {"dish_id": 2, "quantity": 1}],
                "address": "ул. Ленина, 10",
            },
        )
        if order.status_code == 201:
            order_id = order.json()["id"]
            req("GET", "/orders", user)
            req("PATCH", f"/orders/{order_id}/status", admin, {"status": "preparing"})
            req("PATCH", f"/orders/{order_id}/status", admin, {"status": "delivering"})
            req("PATCH", f"/orders/{order_id}/status", admin, {"status": "delivered"})
            req("GET", "/deliveries", user)
        req(
            "POST",
            "/dishes",
            user,
            {"name": "Ошибка", "category": "Другое", "price": 100},
        )


if __name__ == "__main__":
    if "--demo" in sys.argv:
        demo()
    else:
        import uvicorn

        uvicorn.run(
            app, host="0.0.0.0" if os.getenv("IN_DOCKER") else "127.0.0.1", port=8021
        )
