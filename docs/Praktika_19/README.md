# Практическая №19, вариант 5 — Микросервисы ресторана
Сервисы: menu, orders, delivery и API Gateway. У каждого собственный SQLite volume (Database per Service).
Асинхронное событие OrderCreated передаётся через RabbitMQ в delivery. Gateway реализует retry для GET и Circuit Breaker.
Установка для демо: `pip install fastapi uvicorn httpx pytest pydantic` (или `pip install -r requirements.txt`).
Локальное демо: `python main.py --demo`, тесты: `python -m pytest -q`.
Вся система: `docker compose up --build`.
Тестовые запросы:
```
curl -X POST http://localhost:8019/menu -H 'Content-Type: application/json' -d '{"name":"Паста","price":350}'
curl http://localhost:8019/menu
curl -X POST http://localhost:8019/orders -H 'Content-Type: application/json' -d '{"customer":"Иван","dish_id":1,"quantity":2,"address":"ул. Ленина, 10"}'
curl http://localhost:8019/delivery
```
Примечание: для фактической доставки события нужен RabbitMQ из Compose. Автономный demo имитирует событие, но не проверяет работу брокера.
