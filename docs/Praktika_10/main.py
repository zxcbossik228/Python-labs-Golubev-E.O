"""Практика №10, вариант 5 (из №9): REST API учебных задач.
Запуск: python main.py; демо: python main.py --demo.
"""
from dataclasses import dataclass, asdict
import sys
from threading import RLock
from typing import Optional
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field


@dataclass
class Task:
    id: int
    title: str
    priority: int
    status: str
    assignee: str


class TaskIn(BaseModel):
    id: int = Field(gt=0)
    title: str = Field(min_length=1)
    priority: int = Field(ge=1, le=5)
    status: str = Field(pattern=r'^(new|in_progress|done)$')
    assignee: str = Field(min_length=1)


class TaskPatch(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1)
    priority: Optional[int] = Field(default=None, ge=1, le=5)
    status: Optional[str] = Field(default=None, pattern=r'^(new|in_progress|done)$')
    assignee: Optional[str] = Field(default=None, min_length=1)


class Repository:
    def __init__(self):
        self.items: dict[int, Task] = {}
        self.lock = RLock()

    def list(self) -> list[Task]:
        with self.lock:
            return list(self.items.values())

    def get(self, task_id: int) -> Task:
        with self.lock:
            if task_id not in self.items:
                raise KeyError('Задача не найдена')
            return self.items[task_id]

    def add(self, task: Task) -> Task:
        with self.lock:
            if task.id in self.items:
                raise ValueError('ID уже существует')
            self.items[task.id] = task
            return task

    def save(self, task: Task) -> Task:
        with self.lock:
            self.items[task.id] = task
            return task

    def delete(self, task_id: int):
        with self.lock:
            self.get(task_id)
            del self.items[task_id]


class Service:
    def __init__(self, repo: Repository):
        self.repo = repo

    def get(self, task_id: int) -> Task:
        try:
            return self.repo.get(task_id)
        except KeyError:
            raise HTTPException(404, 'Задача не найдена')

    def add(self, data: TaskIn) -> Task:
        try:
            return self.repo.add(Task(**data.model_dump()))
        except ValueError as exc:
            raise HTTPException(409, str(exc))

    def update(self, task_id: int, data: dict, replace=False) -> Task:
        old = self.get(task_id)
        merged = {**asdict(old), **data, 'id': task_id}
        validated = TaskIn(**merged)
        return self.repo.save(Task(**validated.model_dump()))

    def delete(self, task_id: int):
        self.get(task_id)
        self.repo.delete(task_id)


repo = Repository()
service = Service(repo)
app = FastAPI(title='Учебные задачи — вариант 5', version='1.0')


@app.get('/health')
def health():
    return {'status': 'ok'}


@app.get('/tasks')
def all_tasks(priority: Optional[int] = Query(None, ge=1, le=5),
              status: Optional[str] = None, sort: str = 'id', desc: bool = False):
    if sort not in ('id', 'title', 'priority'):
        raise HTTPException(422, 'Неизвестный параметр сортировки')
    items = service.repo.list()
    if priority is not None:
        items = [item for item in items if item.priority == priority]
    if status:
        items = [item for item in items if item.status == status]
    return [asdict(x) for x in sorted(items, key=lambda x: getattr(x, sort), reverse=desc)]


@app.get('/tasks/by-priority/{priority}')
def by_priority(priority: int):
    if not 1 <= priority <= 5:
        raise HTTPException(422, 'Приоритет от 1 до 5')
    return [asdict(x) for x in repo.list() if x.priority == priority]


@app.get('/tasks/{task_id}')
def get_task(task_id: int):
    return asdict(service.get(task_id))


@app.post('/tasks', status_code=201)
def create_task(task: TaskIn):
    return asdict(service.add(task))


@app.put('/tasks/{task_id}')
def replace_task(task_id: int, task: TaskIn):
    return asdict(service.update(task_id, task.model_dump(exclude={'id'}), replace=True))


@app.patch('/tasks/{task_id}')
def patch_task(task_id: int, patch: TaskPatch):
    return asdict(service.update(task_id, patch.model_dump(exclude_unset=True)))


@app.delete('/tasks/{task_id}', status_code=204)
def delete_task(task_id: int):
    service.delete(task_id)
    return None


def demo():
    from fastapi.testclient import TestClient
    with TestClient(app) as client:
        cases = [
            ('GET', '/health', None),
            ('POST', '/tasks', {'id': 1, 'title': 'Отчёт', 'priority': 5, 'status': 'new', 'assignee': 'Иван'}),
            ('POST', '/tasks', {'id': 2, 'title': 'Тесты', 'priority': 3, 'status': 'in_progress', 'assignee': 'Анна'}),
            ('GET', '/tasks?sort=priority&desc=true', None),
            ('GET', '/tasks/by-priority/5', None),
            ('PATCH', '/tasks/1', {'status': 'done'}),
            ('GET', '/tasks/1', None),
            ('DELETE', '/tasks/2', None),
            ('GET', '/tasks/2', None),
        ]
        for method,path,data in cases:
            response=client.request(method,path,json=data)
            print(method,path,response.status_code,response.text[:150])


if __name__ == '__main__':
    if '--demo' in sys.argv:
        demo()
    else:
        import uvicorn
        uvicorn.run(app,host='127.0.0.1',port=8010)
