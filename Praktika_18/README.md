# Практическая №18, вариант 5 — Тестирование бронирования гостиницы
`python main.py` — демонстрация бронирования и отмены.
`pip install -r requirements.txt`
`python -m pytest -v` — unit, mock, parameterized и интеграционные тесты.
Файлы тестов: tests/test_unit.py (15), tests/test_mock.py (6), tests/test_parametrize.py (3 тестовые функции с несколькими наборами), tests/test_integration.py (2).
Сервис и Repository взаимодействуют с SQLite; mock заменяет хранилище.
