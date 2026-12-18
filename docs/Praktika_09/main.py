"""Лабораторная №9, вариант 5: TCP-сервис учебных задач.
Запуск: python main.py (сервер); python main.py --demo (проверка без сети).
Клиент: python client.py
"""
from __future__ import annotations
from dataclasses import asdict, dataclass
import json
import logging
import socketserver
import sys
import threading
from typing import Any

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')


@dataclass
class Task:
    id: int
    title: str
    priority: int
    status: str
    assignee: str


class TaskRepository:
    def __init__(self) -> None:
        self._data: dict[int, Task] = {}
        self._lock = threading.RLock()

    def get_all(self) -> list[Task]:
        with self._lock:
            return list(self._data.values())

    def get(self, task_id: int) -> Task:
        with self._lock:
            if task_id not in self._data:
                raise LookupError('Задача не найдена')
            return self._data[task_id]

    def add(self, item: Task) -> Task:
        with self._lock:
            if item.id in self._data:
                raise ValueError('Задача с таким ID уже существует')
            self._data[item.id] = item
            return item

    def update(self, task_id: int, changes: dict[str, Any]) -> Task:
        with self._lock:
            old = self.get(task_id)
            item = Task(**{**asdict(old), **changes, 'id': task_id})
            self._data[task_id] = item
            return item

    def delete(self, task_id: int) -> None:
        with self._lock:
            self.get(task_id)
            del self._data[task_id]


class TaskService:
    def __init__(self, repository: TaskRepository) -> None:
        self.repo = repository

    @staticmethod
    def validate(payload: dict[str, Any]) -> None:
        if not isinstance(payload.get('id'), int) or isinstance(payload['id'], bool) or payload['id'] <= 0:
            raise ValueError('ID должен быть положительным целым числом')
        if not isinstance(payload.get('title'), str) or not payload['title'].strip():
            raise ValueError('Название задачи обязательно')
        if type(payload.get('priority')) is not int or not 1 <= payload['priority'] <= 5:
            raise ValueError('Приоритет должен быть от 1 до 5')
        if payload.get('status') not in ('new', 'in_progress', 'done'):
            raise ValueError('Недопустимый статус')
        if not isinstance(payload.get('assignee'), str) or not payload['assignee'].strip():
            raise ValueError('Исполнитель обязателен')

    def execute(self, request: dict[str, Any]) -> dict[str, Any]:
        try:
            command = str(request.get('command', '')).upper()
            if command == 'LIST':
                value: Any = [asdict(x) for x in self.repo.get_all()]
            elif command == 'GET':
                value = asdict(self.repo.get(int(request['id'])))
            elif command == 'CREATE':
                value = dict(request['data'])
                self.validate(value)
                value = asdict(self.repo.add(Task(**value)))
            elif command == 'UPDATE':
                task_id = int(request['id'])
                data = {**asdict(self.repo.get(task_id)), **dict(request['data']), 'id': task_id}
                self.validate(data)
                value = asdict(self.repo.update(task_id, dict(request['data'])))
            elif command == 'DELETE':
                self.repo.delete(int(request['id']))
                value = {'deleted': True}
            elif command == 'FILTER_BY_PRIORITY':
                priority = int(request['priority'])
                if priority not in range(1, 6):
                    raise ValueError('Приоритет должен быть от 1 до 5')
                value = [asdict(x) for x in self.repo.get_all() if x.priority == priority]
            elif command == 'PING':
                value = {'message': 'pong'}
            else:
                raise ValueError('Неизвестная команда')
            return {'ok': True, 'data': value, 'error': None}
        except (ValueError, KeyError, TypeError, LookupError) as error:
            return {'ok': False, 'data': None, 'error': str(error)}


class TaskHandler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        self.request.settimeout(20)
        for raw in self.rfile:
            try:
                request = json.loads(raw.decode('utf-8'))
                if not isinstance(request, dict):
                    raise ValueError('Запрос должен быть JSON-объектом')
                result = self.server.service.execute(request)  # type: ignore[attr-defined]
            except (ValueError, UnicodeDecodeError) as exc:
                result = {'ok': False, 'data': None, 'error': str(exc)}
            self.wfile.write((json.dumps(result, ensure_ascii=False) + '\n').encode('utf-8'))


class TaskServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, address: tuple[str, int], service: TaskService):
        super().__init__(address, TaskHandler)
        self.service = service


def demo() -> None:
    service = TaskService(TaskRepository())
    for request in [
        {'command': 'CREATE', 'data': {'id': 1, 'title': 'Написать отчёт', 'priority': 5, 'status': 'new', 'assignee': 'Иван'}},
        {'command': 'CREATE', 'data': {'id': 2, 'title': 'Проверить программу', 'priority': 3, 'status': 'in_progress', 'assignee': 'Анна'}},
        {'command': 'LIST'},
        {'command': 'FILTER_BY_PRIORITY', 'priority': 5},
        {'command': 'UPDATE', 'id': 1, 'data': {'status': 'done'}},
        {'command': 'GET', 'id': 1},
        {'command': 'DELETE', 'id': 2},
        {'command': 'GET', 'id': 99},
    ]:
        response = service.execute(request)
        print(request['command'], '=>', json.dumps(response, ensure_ascii=False))


def main() -> None:
    if '--demo' in sys.argv:
        demo()
        return
    service = TaskService(TaskRepository())
    with TaskServer(('127.0.0.1', 9095), service) as server:
        print('TCP сервер задач: 127.0.0.1:9095; для выхода Ctrl+C')
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print('Остановка сервера')


if __name__ == '__main__':
    main()
