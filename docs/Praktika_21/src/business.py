"""Repository и Service: доменные правила оформления заказа."""

from __future__ import annotations
from dataclasses import dataclass
from typing import Any
from sqlalchemy import select
from sqlalchemy.orm import Session
from .models import User, Customer, Dish, Order, OrderItem, Delivery


@dataclass
class DomainError(Exception):
    code: str
    message: str
    status: int = 400

    def __str__(self):
        return self.message


def calculate_total(prices_and_qty: list[tuple[float, int]]) -> float:
    if not prices_and_qty or any(
        price <= 0 or qty <= 0 for price, qty in prices_and_qty
    ):
        raise DomainError("INVALID_ITEMS", "В заказе требуются корректные позиции", 422)
    return round(sum(price * quantity for price, quantity in prices_and_qty), 2)


class RestaurantRepository:
    def __init__(self, db: Session):
        self.db = db

    def user_by_name(self, name: str):
        return self.db.scalar(select(User).where(User.username == name))

    def user(self, id: int):
        return self.db.get(User, id)

    def customer(self, id: int):
        return self.db.get(Customer, id)

    def dish(self, id: int):
        return self.db.get(Dish, id)

    def order(self, id: int):
        return self.db.get(Order, id)

    def add(self, obj):
        self.db.add(obj)
        self.db.flush()
        return obj

    def list_dishes(
        self,
        category: str | None = None,
        max_price: float | None = None,
        sort: str = "name",
    ):
        q = select(Dish)
        if category:
            q = q.where(Dish.category == category)
        if max_price is not None:
            q = q.where(Dish.price <= max_price)
        column = Dish.price if sort == "price" else Dish.name
        return self.db.scalars(q.order_by(column.asc())).all()

    def list_orders(self, customer_id: int | None, status: str | None = None):
        q = select(Order)
        if customer_id is not None:
            q = q.where(Order.customer_id == customer_id)
        if status:
            q = q.where(Order.status == status)
        return self.db.scalars(q.order_by(Order.id.desc())).all()


class RestaurantService:
    def __init__(self, repo: RestaurantRepository):
        self.repo = repo

    def place_order(self, customer_id: int, items: list[dict], address: str) -> Order:
        if self.repo.customer(customer_id) is None:
            raise DomainError("CUSTOMER_NOT_FOUND", "Клиент не найден", 404)
        if not address.strip():
            raise DomainError("INVALID_ADDRESS", "Адрес доставки обязателен", 422)
        if not items:
            raise DomainError("EMPTY_ORDER", "Нельзя создать пустой заказ", 422)
        rows = []
        for item in items:
            dish = self.repo.dish(item["dish_id"])
            if dish is None:
                raise DomainError(
                    "DISH_NOT_FOUND", f"Блюдо {item['dish_id']} не найдено", 404
                )
            if not dish.available:
                raise DomainError(
                    "DISH_UNAVAILABLE", f"Блюдо {dish.name} недоступно", 409
                )
            rows.append((dish, item["quantity"]))
        total = calculate_total([(dish.price, qty) for dish, qty in rows])
        order = self.repo.add(
            Order(customer_id=customer_id, status="created", total=total)
        )
        for dish, qty in rows:
            self.repo.add(
                OrderItem(
                    order_id=order.id,
                    dish_id=dish.id,
                    quantity=qty,
                    unit_price=dish.price,
                )
            )
        self.repo.add(Delivery(order_id=order.id, address=address, status="pending"))
        self.repo.db.flush()
        return order

    def change_status(self, order: Order, new_status: str) -> Order:
        allowed = {
            "created": {"preparing", "cancelled"},
            "preparing": {"delivering", "cancelled"},
            "delivering": {"delivered"},
            "delivered": set(),
            "cancelled": set(),
        }
        if new_status not in allowed.get(order.status, set()):
            raise DomainError(
                "INVALID_TRANSITION",
                f"Недопустимый переход {order.status} → {new_status}",
                409,
            )
        order.status = new_status
        order.delivery.status = {
            "delivering": "in_transit",
            "delivered": "delivered",
            "cancelled": "cancelled",
        }.get(new_status, order.delivery.status)
        return order


def order_to_dict(order: Order) -> dict:
    return {
        "id": order.id,
        "customer_id": order.customer_id,
        "status": order.status,
        "total": order.total,
        "items": [
            {"dish_id": x.dish_id, "quantity": x.quantity, "unit_price": x.unit_price}
            for x in order.items
        ],
        "delivery": {"address": order.delivery.address, "status": order.delivery.status}
        if order.delivery
        else None,
    }
