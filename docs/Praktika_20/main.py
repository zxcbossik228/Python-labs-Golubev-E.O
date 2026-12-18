"""Практика №20, вариант 5: ресторанное API, Docker, PostgreSQL, CI.
Локальное демо: python main.py --demo. Сервер: python main.py.
"""

from __future__ import annotations
import os
import sys
import logging
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, ForeignKey, String, Float, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session, sessionmaker
from sqlalchemy.pool import StaticPool

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("restaurant20")


class Base(DeclarativeBase):
    pass


class Customer(Base):
    __tablename__ = "customers"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)


class Dish(Base):
    __tablename__ = "dishes"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    price: Mapped[float] = mapped_column(Float, nullable=False)


class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), nullable=False)
    dish_id: Mapped[int] = mapped_column(ForeignKey("dishes.id"), nullable=False)
    quantity: Mapped[int] = mapped_column(nullable=False)
    total: Mapped[float] = mapped_column(Float, nullable=False)


class CustomerIn(BaseModel):
    name: str = Field(min_length=1)


class DishIn(BaseModel):
    name: str = Field(min_length=1)
    price: float = Field(gt=0)


class OrderIn(BaseModel):
    customer_id: int = Field(gt=0)
    dish_id: int = Field(gt=0)
    quantity: int = Field(ge=1)


class Repository:
    def __init__(self, db: Session):
        self.db = db

    def add_customer(self, data: CustomerIn):
        x = Customer(name=data.name)
        self.db.add(x)
        self.db.flush()
        return x

    def add_dish(self, data: DishIn):
        x = Dish(name=data.name, price=data.price)
        self.db.add(x)
        self.db.flush()
        return x

    def get_dish(self, id):
        return self.db.get(Dish, id)

    def dishes(self):
        return self.db.scalars(select(Dish).order_by(Dish.id)).all()

    def orders(self):
        return self.db.scalars(select(Order).order_by(Order.id)).all()


class Service:
    def __init__(self, repo: Repository):
        self.repo = repo

    def order(self, data: OrderIn) -> Order:
        db = self.repo.db
        if db.get(Customer, data.customer_id) is None:
            raise HTTPException(404, "Клиент не найден")
        dish = self.repo.get_dish(data.dish_id)
        if dish is None:
            raise HTTPException(404, "Блюдо не найдено")
        order = Order(
            customer_id=data.customer_id,
            dish_id=data.dish_id,
            quantity=data.quantity,
            total=round(dish.price * data.quantity, 2),
        )
        db.add(order)
        db.flush()
        return order


def create_app(url=None):
    url = url or os.getenv("DATABASE_URL", "sqlite:///restaurant20.db")
    kwargs = (
        {"connect_args": {"check_same_thread": False}, "poolclass": StaticPool}
        if url.endswith(":memory:")
        else {}
    )
    engine = create_engine(url, pool_pre_ping=True, **kwargs)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(engine, expire_on_commit=False)
    app = FastAPI(title="Ресторан в Docker — вариант 5")
    app.state.engine = engine

    def get_db():
        with sessions() as db:
            yield db

    @app.get("/health")
    def health(db: Session = Depends(get_db)):
        db.execute(select(1)).scalar_one()
        return {"status": "ok", "database": "connected"}

    @app.get("/dishes")
    def dishes(db: Session = Depends(get_db)):
        return [
            {"id": x.id, "name": x.name, "price": x.price}
            for x in Repository(db).dishes()
        ]

    @app.post("/customers", status_code=201)
    def customers(data: CustomerIn, db: Session = Depends(get_db)):
        with db.begin():
            x = Repository(db).add_customer(data)
        logger.info("Customer created %s", x.id)
        return {"id": x.id, "name": x.name}

    @app.post("/dishes", status_code=201)
    def create_dish(data: DishIn, db: Session = Depends(get_db)):
        from sqlalchemy.exc import IntegrityError

        try:
            with db.begin():
                x = Repository(db).add_dish(data)
        except IntegrityError:
            raise HTTPException(409, "Блюдо с таким названием уже существует")
        logger.info("Dish created %s", x.id)
        return {"id": x.id, "name": x.name, "price": x.price}

    @app.post("/orders", status_code=201)
    def create_order(data: OrderIn, db: Session = Depends(get_db)):
        with db.begin():
            x = Service(Repository(db)).order(data)
        logger.info("Order created %s", x.id)
        return {"id": x.id, "total": x.total}

    @app.get("/orders")
    def orders(db: Session = Depends(get_db)):
        return [
            {
                "id": x.id,
                "customer_id": x.customer_id,
                "dish_id": x.dish_id,
                "total": x.total,
            }
            for x in Repository(db).orders()
        ]

    return app


app = create_app()


def demo():
    from fastapi.testclient import TestClient

    with TestClient(create_app("sqlite:///:memory:")) as c:
        print("Health:", c.get("/health").json())
        print("Клиент:", c.post("/customers", json={"name": "Иван"}).json())
        print("Блюдо:", c.post("/dishes", json={"name": "Паста", "price": 350}).json())
        print(
            "Заказ:",
            c.post(
                "/orders", json={"customer_id": 1, "dish_id": 1, "quantity": 2}
            ).json(),
        )
        print("Меню:", c.get("/dishes").json())
        print("Заказы:", c.get("/orders").json())


if __name__ == "__main__":
    if "--demo" in sys.argv:
        demo()
    else:
        import uvicorn

        uvicorn.run(
            app, host="0.0.0.0" if os.getenv("IN_DOCKER") else "127.0.0.1", port=8020
        )
