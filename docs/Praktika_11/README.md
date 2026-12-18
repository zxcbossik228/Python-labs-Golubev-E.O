# Практическая №11, вариант 5 — БД учебных задач
`python main.py` — 15 SQL-запросов, транзакция и автономный TTL-кэш. Все данные демо в памяти.
`python main.py --server` — JSON HTTP API с cache-aside и Cache-Control; создаёт tasks.db (SQLite).
Для настоящего Redis: `pip install -r requirements.txt`, `docker compose up -d`, затем задайте `REDIS_URL=redis://127.0.0.1:6379/0` перед запуском. Без переменной используется локальный TTL-адаптер.
Статические ресурсы доступны по `/static/style.css`, `/static/app.js`, `/static/logo.svg` с `Cache-Control`.
`python -m unittest -q test_main.py` — автотесты.
SQLite: users, tasks, tags, task_tags (+ audit). Индексы по приоритету и исполнителю.
В автономном режиме NoSQL-кэш заменяется совместимым in-memory адаптером; при `REDIS_URL` используется настоящий Redis.
