# Практическая №10, вариант 5 — REST API задач
`pip install -r requirements.txt`
Сервер: `python main.py`
Клиент: `python client.py`
Демо без открытого порта: `python main.py --demo`
Тесты: `python -m pytest -q`
REST: /tasks (GET, POST), /tasks/{id} (GET, PUT, PATCH, DELETE), /tasks/by-priority/{priority}, /health.
