# Архитектура итогового проекта (уровень A)
Client -> FastAPI (`src/api.py`) -> Service (`src/business.py`) -> Repository (`src/business.py`) -> SQLAlchemy models (`src/models.py`) -> PostgreSQL (Docker) / SQLite (локально).

Сущности: User (USER/ADMIN), Customer, Dish, Order, OrderItem, Delivery. Сущности связаны ForeignKey. Регистрация автоматически создаёт Customer.
Заказ создаётся атомарно: проверка клиента, проверка доступности всех блюд, подсчёт стоимости, добавление Order, OrderItem и Delivery в одной транзакции. При ошибке транзакция откатывается.
Доступ: USER просматривает меню, заказывает только от своего Customer и отменяет собственные заказы; ADMIN может создавать блюда, менять цены и статусы, удалять заказы.
Токены: собственный HMAC-подписанный bearer-токен с TTL, пароль PBKDF2-HMAC-SHA256 и случайная соль.
Ограничения учебной версии: нет фонового курьера, оплаты, миграций Alembic и промышленного reverse proxy.
