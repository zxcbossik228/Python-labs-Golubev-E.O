# Практическая №12, вариант 5 — Ресторан (SQLAlchemy 2)
`pip install -r requirements.txt`
`python main.py` — создание клиента, блюд, составного заказа, транзакция, поиск и сортировка (демо в памяти).
`python -m pytest -q` — тесты.
Для постоянной БД: импортировать `make_engine()`; по умолчанию restaurant.db.
Сущности: Customer, Dish, Order, OrderItem. Реляционные связи и ограничения — через ORM.
