"""REST API ресторана, роли USER/ADMIN, HMAC токены, валидация и обработка ошибок."""

from __future__ import annotations
import base64
import hashlib
import hmac
import logging
import os
import secrets
import time
from fastapi import FastAPI, Depends, HTTPException, Request, Query
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy.pool import StaticPool
from .models import Base, User, Customer, Dish, Order, OrderItem, Delivery
from .business import (
    DomainError,
    RestaurantRepository,
    RestaurantService,
    order_to_dict,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("restaurant21")


class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=80)
    password: str = Field(min_length=6, max_length=100)


class LoginIn(BaseModel):
    username: str
    password: str


class DishIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    category: str = Field(min_length=1, max_length=60)
    price: float = Field(gt=0)
    available: bool = True


class DishPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1)
    category: str | None = Field(default=None, min_length=1)
    price: float | None = Field(default=None, gt=0)
    available: bool | None = None


class PositionIn(BaseModel):
    dish_id: int = Field(gt=0)
    quantity: int = Field(ge=1, le=100)


class OrderIn(BaseModel):
    items: list[PositionIn] = Field(min_length=1)
    address: str = Field(min_length=3, max_length=255)
    customer_id: int | None = None


class StatusIn(BaseModel):
    status: str


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    value = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), bytes.fromhex(salt), 120_000
    ).hex()
    return salt + "$" + value


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, expected = stored.split("$", 1)
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), bytes.fromhex(salt), 120_000
        ).hex()
        return hmac.compare_digest(digest, expected)
    except (ValueError, TypeError):
        return False


def encode_token(user_id: int, key: str, expires_seconds=3600) -> str:
    message = f"{user_id}:{int(time.time()) + expires_seconds}"
    signature = hmac.new(key.encode(), message.encode(), hashlib.sha256).hexdigest()
    return base64.urlsafe_b64encode(f"{message}:{signature}".encode()).decode()


def decode_token(token: str, key: str) -> int | None:
    try:
        raw = base64.urlsafe_b64decode(token.encode()).decode()
        id_text, expires, signature = raw.split(":")
        message = f"{id_text}:{expires}"
        expected = hmac.new(key.encode(), message.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected) or int(expires) < time.time():
            return None
        return int(id_text)
    except (ValueError, UnicodeError, TypeError):
        return None


def create_app(
    url: str | None = None,
    admin_username: str | None = None,
    admin_password: str | None = None,
):
    url = url or os.getenv("DATABASE_URL", "sqlite:///restaurant21.db")
    kwargs = (
        {"connect_args": {"check_same_thread": False}, "poolclass": StaticPool}
        if url.endswith(":memory:")
        else {}
    )
    engine = create_engine(url, pool_pre_ping=True, **kwargs)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(engine, expire_on_commit=False)
    secret = os.getenv("APP_SECRET", "local-development-key-change-me")
    if not secret:
        raise ValueError("APP_SECRET обязателен")
    admin_username = admin_username or os.getenv("ADMIN_USERNAME")
    admin_password = admin_password or os.getenv("ADMIN_PASSWORD")
    if admin_username and admin_password:
        with sessions.begin() as s:
            if not s.scalar(select(User).where(User.username == admin_username)):
                s.add(
                    User(
                        username=admin_username,
                        password_hash=hash_password(admin_password),
                        role="ADMIN",
                    )
                )

    app = FastAPI(
        title="Ресторан — итоговый проект, вариант 5", docs_url="/docs", version="1.0.0"
    )
    app.state.engine = engine
    auth_scheme = HTTPBearer(auto_error=False)

    def get_db():
        with sessions() as db:
            try:
                yield db
                db.commit()
            except Exception:
                db.rollback()
                raise

    def current_user(
        credentials: HTTPAuthorizationCredentials | None = Depends(auth_scheme),
        db: Session = Depends(get_db),
    ) -> User:
        if credentials is None:
            raise HTTPException(401, "Необходим Bearer-токен")
        user_id = decode_token(credentials.credentials, secret)
        user = db.get(User, user_id) if user_id is not None else None
        if user is None:
            raise HTTPException(401, "Недействительный или просроченный токен")
        return user

    def admin_only(user: User = Depends(current_user)) -> User:
        if user.role != "ADMIN":
            raise HTTPException(403, "Только администратор")
        return user

    def owned_order(order_id: int, db: Session, user: User) -> Order:
        order = db.get(Order, order_id)
        if order is None:
            raise DomainError("ORDER_NOT_FOUND", "Заказ не найден", 404)
        if user.role != "ADMIN" and (
            not user.customer or order.customer_id != user.customer.id
        ):
            raise DomainError("FORBIDDEN", "Нет доступа к заказу", 403)
        return order

    @app.exception_handler(DomainError)
    async def on_domain_error(request: Request, exc: DomainError):
        return JSONResponse(
            status_code=exc.status, content={"error": exc.code, "message": exc.message}
        )

    @app.get("/health")
    def health(db: Session = Depends(get_db)):
        db.execute(select(1)).scalar_one()
        return {"status": "ok", "database": "connected"}

    @app.post("/auth/register", status_code=201)
    def register(data: RegisterIn, db: Session = Depends(get_db)):
        try:
            with db.begin_nested():
                user = RestaurantRepository(db).add(
                    User(
                        username=data.username,
                        password_hash=hash_password(data.password),
                        role="USER",
                    )
                )
                RestaurantRepository(db).add(
                    Customer(name=data.username, user_id=user.id)
                )
        except IntegrityError:
            raise DomainError("USER_EXISTS", "Пользователь уже зарегистрирован", 409)
        logger.info("Registered customer id=%s", user.id)
        return {"id": user.id, "username": user.username, "role": user.role}

    @app.post("/auth/login")
    def login(data: LoginIn, db: Session = Depends(get_db)):
        user = RestaurantRepository(db).user_by_name(data.username)
        if not user or not verify_password(data.password, user.password_hash):
            raise HTTPException(401, "Неверный логин или пароль")
        return {
            "access_token": encode_token(user.id, secret),
            "token_type": "bearer",
            "role": user.role,
        }

    @app.get("/customers")
    def customers(db: Session = Depends(get_db), user: User = Depends(admin_only)):
        return [
            {"id": c.id, "name": c.name}
            for c in db.scalars(select(Customer).order_by(Customer.id))
        ]

    @app.get("/dishes")
    def dishes(
        category: str | None = None,
        max_price: float | None = Query(None, gt=0),
        sort: str = "name",
        db: Session = Depends(get_db),
    ):
        if sort not in ("name", "price"):
            raise HTTPException(422, "Допустимая сортировка: name или price")
        return [
            {
                "id": d.id,
                "name": d.name,
                "category": d.category,
                "price": d.price,
                "available": d.available,
            }
            for d in RestaurantRepository(db).list_dishes(category, max_price, sort)
        ]

    @app.get("/dishes/{dish_id}")
    def dish_by_id(dish_id: int, db: Session = Depends(get_db)):
        dish = db.get(Dish, dish_id)
        if dish is None:
            raise DomainError("DISH_NOT_FOUND", "Блюдо не найдено", 404)
        return {
            "id": dish.id,
            "name": dish.name,
            "category": dish.category,
            "price": dish.price,
            "available": dish.available,
        }

    @app.post("/dishes", status_code=201)
    def new_dish(
        data: DishIn, db: Session = Depends(get_db), user: User = Depends(admin_only)
    ):
        try:
            with db.begin_nested():
                dish = RestaurantRepository(db).add(Dish(**data.model_dump()))
        except IntegrityError:
            raise DomainError("DISH_EXISTS", "Такое блюдо уже есть", 409)
        return {
            "id": dish.id,
            "name": dish.name,
            "category": dish.category,
            "price": dish.price,
            "available": dish.available,
        }

    @app.patch("/dishes/{dish_id}")
    def update_dish(
        dish_id: int,
        data: DishPatch,
        db: Session = Depends(get_db),
        user: User = Depends(admin_only),
    ):
        try:
            with db.begin_nested():
                dish = db.get(Dish, dish_id)
                if dish is None:
                    raise DomainError("DISH_NOT_FOUND", "Блюдо не найдено", 404)
                for key, value in data.model_dump(exclude_unset=True).items():
                    setattr(dish, key, value)
        except IntegrityError:
            raise DomainError("DISH_EXISTS", "Такое название уже есть", 409)
        return {
            "id": dish.id,
            "name": dish.name,
            "category": dish.category,
            "price": dish.price,
            "available": dish.available,
        }

    @app.delete("/dishes/{dish_id}", status_code=204)
    def remove_dish(
        dish_id: int, db: Session = Depends(get_db), user: User = Depends(admin_only)
    ):
        with db.begin_nested():
            dish = db.get(Dish, dish_id)
            if dish is None:
                raise DomainError("DISH_NOT_FOUND", "Блюдо не найдено", 404)
            if (
                db.scalar(select(OrderItem).where(OrderItem.dish_id == dish_id))
                is not None
            ):
                raise DomainError(
                    "DISH_IN_ORDER", "Нельзя удалить блюдо из существующего заказа", 409
                )
            db.delete(dish)
        return None

    @app.post("/orders", status_code=201)
    def new_order(
        data: OrderIn, db: Session = Depends(get_db), user: User = Depends(current_user)
    ):
        if user.role == "USER":
            if not user.customer:
                raise DomainError(
                    "CUSTOMER_NOT_FOUND", "Профиль клиента не создан", 404
                )
            customer_id = user.customer.id
            if data.customer_id and data.customer_id != customer_id:
                raise DomainError("FORBIDDEN", "Чужие заказы недоступны", 403)
        else:
            if data.customer_id is None:
                raise DomainError(
                    "CUSTOMER_REQUIRED", "Администратор должен указать customer_id", 422
                )
            customer_id = data.customer_id
        with db.begin_nested():
            order = RestaurantService(RestaurantRepository(db)).place_order(
                customer_id, [x.model_dump() for x in data.items], data.address
            )
            result = order_to_dict(order)
        logger.info("Created order id=%s", order.id)
        return result

    @app.get("/orders")
    def orders(
        status: str | None = None,
        db: Session = Depends(get_db),
        user: User = Depends(current_user),
    ):
        customer_id = None if user.role == "ADMIN" else user.customer.id
        return [
            order_to_dict(x)
            for x in RestaurantRepository(db).list_orders(customer_id, status)
        ]

    @app.get("/orders/{order_id}")
    def order_by_id(
        order_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)
    ):
        return order_to_dict(owned_order(order_id, db, user))

    @app.patch("/orders/{order_id}/status")
    def update_status(
        order_id: int,
        data: StatusIn,
        db: Session = Depends(get_db),
        user: User = Depends(admin_only),
    ):
        with db.begin_nested():
            order = owned_order(order_id, db, user)
            RestaurantService(RestaurantRepository(db)).change_status(
                order, data.status
            )
            result = order_to_dict(order)
        return result

    @app.post("/orders/{order_id}/cancel")
    def cancel_order(
        order_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)
    ):
        with db.begin_nested():
            order = owned_order(order_id, db, user)
            RestaurantService(RestaurantRepository(db)).change_status(
                order, "cancelled"
            )
            result = order_to_dict(order)
        return result

    @app.delete("/orders/{order_id}", status_code=204)
    def delete_order(
        order_id: int, db: Session = Depends(get_db), user: User = Depends(admin_only)
    ):
        with db.begin_nested():
            order = owned_order(order_id, db, user)
            db.delete(order)
        return None

    @app.get("/deliveries")
    def deliveries(db: Session = Depends(get_db), user: User = Depends(current_user)):
        q = select(Delivery).join(Order)
        if user.role != "ADMIN":
            q = q.where(Order.customer_id == user.customer.id)
        result = db.scalars(q.order_by(Delivery.id))
        return [
            {
                "id": x.id,
                "order_id": x.order_id,
                "address": x.address,
                "status": x.status,
            }
            for x in result
        ]

    return app
