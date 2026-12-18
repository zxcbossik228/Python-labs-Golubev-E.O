# Практическая №20, вариант 5 — Ресторан: Docker, PostgreSQL, CI/CD
## Локальная проверка (SQLite)
`pip install -r requirements.txt`; `python main.py --demo`; `python -m pytest -q`.
## Docker + PostgreSQL
Скопируйте `.env.example` в `.env`, поменяйте пароль; запустите `docker compose up --build`.
API: http://127.0.0.1:8020/docs; health: http://127.0.0.1:8020/health.
БД PostgreSQL запускается в отдельном контейнере; её данные сохраняются в volume postgres_data между остановками.
CI GitHub Actions: checkout, Python setup, pip install, Ruff lint, pytest, docker build.
Важно: в текущей среде Docker отсутствует; контейнерная сборка и CI локально не проверялись.
