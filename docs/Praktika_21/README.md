# Практическая работа №21, вариант 5 — Итоговый проект «Ресторан»
**Уровень A:** REST API FastAPI + SQLAlchemy + PostgreSQL, Repository/Service, автоматические тесты, Docker Compose, GitHub Actions CI.

## Демонстрация без Docker
Python 3.11+: `pip install -r requirements.txt`; `python main.py --demo`; `python -m pytest -q`.
Демо использует SQLite в памяти и демонстрирует регистрацию, вход, блюдо, составной заказ и переходы статусов.

## Запуск в Docker
1. Скопируйте `.env.example` в `.env`.
2. Замените `POSTGRES_PASSWORD`, `APP_SECRET`, `ADMIN_PASSWORD` собственными надёжными значениями.
3. Выполните `docker compose up --build`.
4. Swagger: http://127.0.0.1:8021/docs; health: http://127.0.0.1:8021/health.
5. В Swagger: /auth/login -> access_token; кнопка Authorize для Bearer-токена.

## Основные API
- POST /auth/register, POST /auth/login
- GET /dishes, GET /dishes/{id}, POST /dishes (ADMIN), PATCH /dishes/{id} (ADMIN), DELETE /dishes/{id} (ADMIN)
- POST /orders, GET /orders, GET /orders/{id}, PATCH /orders/{id}/status (ADMIN), POST /orders/{id}/cancel, DELETE /orders/{id} (ADMIN)
- GET /deliveries, GET /customers (ADMIN), GET /health

## Бизнес-правила
Нельзя создать пустой заказ, заказать недоступное блюдо, указать чужого клиента, изменить статус с нарушением переходов, удалить блюдо из существующего заказа. Создание заказа и доставки выполняется в одной транзакции.

CI: `.github/workflows/ci.yml` выполняет lint Ruff, pytest с покрытием, Docker build при push и PR.
Режим без Docker создаёт локальную SQLite-БД; в Compose отдельный PostgreSQL-сервис, данные сохраняются в volume.
