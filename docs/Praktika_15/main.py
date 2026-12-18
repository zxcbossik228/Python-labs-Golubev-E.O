"""Практика №15, вариант 5: ресторанное Flask-приложение с SQLAlchemy и Jinja2.
python main.py --demo — проверка расчётов, не требует Flask.
python main.py — веб-сервер после pip install -r requirements.txt.
"""
from __future__ import annotations
from dataclasses import dataclass
import os
import sys
from sqlalchemy import create_engine, ForeignKey, String, Float, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, Session, sessionmaker


@dataclass
class CartItem:
    name: str
    price: float
    qty: int


def cart_total(items:list[CartItem]) -> float:
    if not items or any(x.price<0 or x.qty<1 for x in items):
        raise ValueError('Некорректные позиции заказа')
    return round(sum(x.price*x.qty for x in items),2)


class Base(DeclarativeBase):pass

class Category(Base):
    __tablename__='categories'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(80),unique=True)
    dishes:Mapped[list['Dish']]=relationship(back_populates='category')

class Dish(Base):
    __tablename__='dishes'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(100),unique=True)
    price:Mapped[float]=mapped_column(Float)
    category_id:Mapped[int]=mapped_column(ForeignKey('categories.id'))
    category:Mapped[Category]=relationship(back_populates='dishes')

class Order(Base):
    __tablename__='orders'
    id:Mapped[int]=mapped_column(primary_key=True)
    status:Mapped[str]=mapped_column(String(30),default='new')
    items:Mapped[list['OrderItem']]=relationship(back_populates='order',cascade='all, delete-orphan',lazy='selectin')

class OrderItem(Base):
    __tablename__='order_items'
    id:Mapped[int]=mapped_column(primary_key=True)
    order_id:Mapped[int]=mapped_column(ForeignKey('orders.id'))
    dish_id:Mapped[int]=mapped_column(ForeignKey('dishes.id'))
    qty:Mapped[int]=mapped_column()
    unit_price:Mapped[float]=mapped_column(Float)
    order:Mapped[Order]=relationship(back_populates='items')
    dish:Mapped[Dish]=relationship()


class RestaurantService:
    def __init__(self,db:Session):self.db=db
    def list_dishes(self):return self.db.scalars(select(Dish).order_by(Dish.name)).all()
    def add_dish(self,name:str,price:float,category_id:int):
        if not name.strip() or price<0:raise ValueError('Неверные данные блюда')
        if self.db.get(Category,category_id) is None:raise LookupError('Категория не найдена')
        dish=Dish(name=name,price=price,category_id=category_id);self.db.add(dish);self.db.flush();return dish
    def place_order(self,dish_id:int,quantity:int):
        dish=self.db.get(Dish,dish_id)
        if dish is None:raise LookupError('Блюдо не найдено')
        if quantity<1:raise ValueError('Количество должно быть от 1')
        order=Order(status='new');self.db.add(order);self.db.flush()
        self.db.add(OrderItem(order_id=order.id,dish_id=dish.id,qty=quantity,unit_price=dish.price))
        self.db.flush();return order
    @staticmethod
    def total(order:Order):return round(sum(x.unit_price*x.qty for x in order.items),2)


def create_app(url=None):
    from flask import Flask, render_template, request, redirect, url_for, jsonify, abort
    from sqlalchemy.exc import IntegrityError
    app=Flask(__name__)
    app.config['SECRET_KEY']=os.getenv('FLASK_SECRET','development-secret')
    engine=create_engine(url or os.getenv('DATABASE_URL','sqlite:///restaurant15.db'))
    Base.metadata.create_all(engine)
    sessions=sessionmaker(bind=engine,expire_on_commit=False)

    def get_db():return sessions()

    @app.get('/')
    def index():
        with get_db() as db:
            dishes=db.scalars(select(Dish).order_by(Dish.name)).all()
            categories=db.scalars(select(Category).order_by(Category.name)).all()
            return render_template('menu.html',dishes=dishes,categories=categories)

    @app.post('/categories')
    def new_category():
        name=request.form.get('name','').strip()
        if not name:return 'Название обязательно',400
        with get_db() as db:
            try:
                db.add(Category(name=name));db.commit()
            except IntegrityError:
                db.rollback();return 'Дубликат категории',409
        return redirect(url_for('index'))

    @app.post('/dishes')
    def new_dish():
        with get_db() as db:
            try:
                RestaurantService(db).add_dish(request.form.get('name',''),float(request.form['price']),int(request.form['category_id']))
                db.commit()
            except (ValueError,LookupError,IntegrityError) as error:
                db.rollback();return f'Ошибка: {error}',400
        return redirect(url_for('index'))

    @app.post('/dishes/<int:id>/price')
    def change_price(id):
        with get_db() as db:
            dish=db.get(Dish,id)
            if dish is None:abort(404)
            try:
                price=float(request.form['price'])
                if price<0:raise ValueError('Отрицательная цена')
            except ValueError as exc:return str(exc),400
            dish.price=price;db.commit()
        return redirect(url_for('index'))

    @app.post('/dishes/<int:id>/delete')
    def delete_dish(id):
        with get_db() as db:
            dish=db.get(Dish,id)
            if dish is None:abort(404)
            if db.scalar(select(OrderItem).where(OrderItem.dish_id==id)) is not None:
                return 'Блюдо участвует в заказе',409
            db.delete(dish);db.commit()
        return redirect(url_for('index'))

    @app.post('/orders')
    def create_order():
        with get_db() as db:
            try:
                order=RestaurantService(db).place_order(int(request.form['dish_id']),int(request.form['qty']))
                order_id=order.id;db.commit()
            except (ValueError,LookupError) as exc:
                db.rollback();return str(exc),400
        return redirect(url_for('get_order',id=order_id))

    @app.get('/orders/<int:id>')
    def get_order(id):
        with get_db() as db:
            order=db.get(Order,id)
            if order is None:abort(404)
            return render_template('order.html',order=order,total=RestaurantService.total(order))

    @app.get('/api/dishes')
    def dishes_api():
        with get_db() as db:
            return jsonify([{'id':d.id,'name':d.name,'price':d.price,'category':d.category.name} for d in RestaurantService(db).list_dishes()])

    @app.get('/health')
    def health():return jsonify({'status':'ok'})

    return app


def demo():
    items=[CartItem('Паста',350,2),CartItem('Суп',210,1)]
    print('Вариант 5 — Ресторан')
    for i in items:print(i.name,'цена:',i.price,'количество:',i.qty)
    print('Итого:',cart_total(items))
    try:cart_total([CartItem('Суп',100,0)])
    except ValueError as error:print('Проверка данных:',error)
    print('Для веб-интерфейса: pip install -r requirements.txt; python main.py')

if __name__=='__main__':
    if '--demo' in sys.argv:demo()
    else:
        try:app=create_app()
        except ImportError as exc:
            print('Установите зависимости: pip install -r requirements.txt');raise SystemExit(2) from exc
        app.run('127.0.0.1',8015,debug=False)
