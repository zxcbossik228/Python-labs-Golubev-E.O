"""Практика №12, вариант 5: ресторан, SQLAlchemy ORM, заказ из нескольких блюд."""
from __future__ import annotations
from datetime import datetime
import os
import sys
from sqlalchemy import create_engine, String, Float, ForeignKey, Integer, CheckConstraint, select, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, Session, selectinload

class Base(DeclarativeBase):pass

class Customer(Base):
    __tablename__='customers'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(100),nullable=False,unique=True)
    orders:Mapped[list['Order']]=relationship(back_populates='customer')

class Dish(Base):
    __tablename__='dishes'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(100),nullable=False,unique=True)
    price:Mapped[float]=mapped_column(Float,nullable=False)
    __table_args__=(CheckConstraint('price >= 0'),)

class Order(Base):
    __tablename__='orders'
    id:Mapped[int]=mapped_column(primary_key=True)
    customer_id:Mapped[int]=mapped_column(ForeignKey('customers.id'),nullable=False)
    status:Mapped[str]=mapped_column(String(30),default='new')
    customer:Mapped[Customer]=relationship(back_populates='orders')
    items:Mapped[list['OrderItem']]=relationship(back_populates='order',cascade='all, delete-orphan',lazy='selectin')

class OrderItem(Base):
    __tablename__='order_items'
    id:Mapped[int]=mapped_column(primary_key=True)
    order_id:Mapped[int]=mapped_column(ForeignKey('orders.id'),nullable=False)
    dish_id:Mapped[int]=mapped_column(ForeignKey('dishes.id'),nullable=False)
    quantity:Mapped[int]=mapped_column(Integer,nullable=False)
    price:Mapped[float]=mapped_column(Float,nullable=False)
    __table_args__=(CheckConstraint('quantity > 0'),CheckConstraint('price >= 0'))
    order:Mapped[Order]=relationship(back_populates='items')
    dish:Mapped[Dish]=relationship()


def make_engine(memory=False):
    url='sqlite+pysqlite:///:memory:' if memory else os.getenv('DATABASE_URL','sqlite:///restaurant.db')
    engine=create_engine(url,echo=False)
    Base.metadata.create_all(engine)
    return engine

class RestaurantRepository:
    def __init__(self,session:Session):self.db=session
    def customer(self,name:str):
        if not name.strip():raise ValueError('Имя обязательно')
        obj=Customer(name=name);self.db.add(obj);self.db.flush();return obj
    def dish(self,name:str,price:float):
        if not name.strip() or price<0:raise ValueError('Неверные данные блюда')
        obj=Dish(name=name,price=price);self.db.add(obj);self.db.flush();return obj
    def get_dish(self,id:int):return self.db.get(Dish,id)
    def dishes(self,min_price=0,sort='name',descending=False):
        col=Dish.price if sort=='price' else Dish.name
        return self.db.scalars(select(Dish).where(Dish.price>=min_price).order_by(col.desc() if descending else col.asc())).all()
    def search(self,text:str):
        return self.db.scalars(select(Dish).where(Dish.name.ilike(f'%{text}%'))).all()
    def edit_dish(self,id:int,price:float):
        obj=self.get_dish(id)
        if obj is None:raise LookupError('Блюдо не найдено')
        if price<0:raise ValueError('Цена не может быть отрицательной')
        obj.price=price;return obj
    def delete_dish(self,id:int):
        obj=self.get_dish(id)
        if obj is None:raise LookupError('Блюдо не найдено')
        self.db.delete(obj)
    def orders_of_customer(self,customer_id:int):
        return self.db.scalars(select(Order).where(Order.customer_id==customer_id)).all()

class RestaurantService:
    def __init__(self,repo:RestaurantRepository):self.repo=repo
    def create_order(self,customer_id:int,positions:list[tuple[int,int]]) -> Order:
        if not positions:raise ValueError('Заказ не может быть пустым')
        if self.repo.db.get(Customer,customer_id) is None:raise LookupError('Клиент не найден')
        # Вызов делается внутри транзакции caller; при ошибке caller откатывает её.
        order=Order(customer_id=customer_id)
        self.repo.db.add(order);self.repo.db.flush()
        for dish_id,quantity in positions:
            dish=self.repo.get_dish(dish_id)
            if dish is None:raise LookupError('Блюдо не найдено')
            if quantity<1:raise ValueError('Количество должно быть положительным')
            self.repo.db.add(OrderItem(order_id=order.id,dish_id=dish_id,quantity=quantity,price=dish.price))
        self.repo.db.flush()
        return order
    @staticmethod
    def total(order:Order):return round(sum(x.price*x.quantity for x in order.items),2)


def demo():
    engine=make_engine(True)
    with Session(engine) as db:
        try:
            repo=RestaurantRepository(db)
            customer=repo.customer('Иван')
            pasta=repo.dish('Паста',350)
            soup=repo.dish('Суп',210)
            db.flush()
            order=RestaurantService(repo).create_order(customer.id,[(pasta.id,2),(soup.id,1)])
            print('Заказ:',order.id,'Клиент:',customer.name)
            for item in order.items:print('Блюдо:',item.dish.name,'шт:',item.quantity,'цена:',item.price)
            print('Сумма заказа:',RestaurantService.total(order))
            print('Поиск:',[x.name for x in repo.search('Па')])
            print('Сортировка:',[(x.name,x.price) for x in repo.dishes(sort='price',descending=True)])
            print('Заказы клиента:',len(repo.orders_of_customer(customer.id)))
            repo.edit_dish(soup.id,220)
            print('Новая цена супа:',repo.get_dish(soup.id).price)
            db.commit()
            print('Транзакция зафиксирована')
        except Exception:
            db.rollback()
            raise
    engine.dispose()

if __name__=='__main__':demo()
