# Практическая №13, вариант 5 — Отель: MongoDB + Redis
Локальная демонстрация без внешних служб: `python main.py --demo`.
В production-режиме: `pip install -r requirements.txt`; `docker compose up -d`; `python main.py --live`.
Тесты локального адаптера: `python -m pytest -q`.
20 документов комнат, 2 индекса, CRUD, 10 запросов, 2 агрегации; Redis хранит карточки комнат и свободные номера с TTL и invalidation.
Локальный деморежим имитирует поведение MongoDB/Redis и позволяет проверить логику без подключения; реальный режим работает с MongoDB и Redis.
