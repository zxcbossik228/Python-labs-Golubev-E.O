# Практическая №17, вариант 5 — Telegram-бот отеля (aiogram 3)
Локальная демонстрация бронирования: `python main.py --demo`.
Тесты: `python -m pytest -q`.
Реальный бот: `pip install -r requirements.txt`; задайте переменную `BOT_TOKEN` (не публикуйте токен); `python main.py`.
Команды: /start, /rooms, /book (диалог FSM), /history, /cancel_booking ID.
Используются Router, Dispatcher, Middleware, Inline и Reply keyboard, FSM, SQLite, проверка пересечений периодов, клиент/бронирование.
