"""Практика №11, вариант 5: SQL/NoSQL/cache/CDN, предметная область 'Учебные задачи'.
python main.py --demo; python main.py --server — HTTP API с Cache-Control.
"""
from __future__ import annotations
from dataclasses import dataclass
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import sqlite3
import sys
import time
from typing import Any

DB_PATH=Path(__file__).with_name('tasks.db')

@dataclass
class Task:
    id: int
    title: str
    priority: int
    status: str
    assignee_id: int

class Repository:
    def __init__(self,path: str | Path = DB_PATH):
        self.conn=sqlite3.connect(str(path),check_same_thread=False)
        self.conn.row_factory=sqlite3.Row
        self.conn.execute('PRAGMA foreign_keys=ON')

    def setup(self):
        self.conn.executescript('''
            CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY, title TEXT NOT NULL, priority INTEGER NOT NULL CHECK(priority BETWEEN 1 AND 5),
                status TEXT NOT NULL, assignee_id INTEGER NOT NULL REFERENCES users(id));
            CREATE TABLE IF NOT EXISTS tags (id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL);
            CREATE TABLE IF NOT EXISTS task_tags (
                task_id INTEGER REFERENCES tasks(id) ON DELETE CASCADE,
                tag_id INTEGER REFERENCES tags(id) ON DELETE CASCADE, PRIMARY KEY(task_id,tag_id));
            CREATE INDEX IF NOT EXISTS idx_priority ON tasks(priority);
            CREATE INDEX IF NOT EXISTS idx_assignee ON tasks(assignee_id);
        ''')
        self.conn.commit()

    def seed(self):
        if self.conn.execute('SELECT COUNT(*) FROM users').fetchone()[0]:return
        with self.conn:
            self.conn.executemany('INSERT INTO users(name) VALUES (?)',[(n,) for n in ('Иван','Анна','Пётр','Мария','Игорь','Ольга')])
            self.conn.executemany('INSERT INTO tags(name) VALUES (?)',[(x,) for x in ('python','db','api','tests','report')])
            self.conn.executemany('INSERT INTO tasks(title,priority,status,assignee_id) VALUES (?,?,?,?)',[
                (f'Задача {i}',1+i%5,('new','in_progress','done')[i%3],1+i%6) for i in range(1,21)])
            self.conn.executemany('INSERT INTO task_tags(task_id,tag_id) VALUES (?,?)',[(i,1+i%5) for i in range(1,21)])

    def run(self,sql: str, args: tuple = ()) -> list[dict]:
        return [dict(row) for row in self.conn.execute(sql,args).fetchall()]

    def add(self,title:str,priority:int,status:str,assignee_id:int) -> int:
        if not title.strip() or not 1<=priority<=5:raise ValueError('Некорректная задача')
        with self.conn:
            cur=self.conn.execute('INSERT INTO tasks(title,priority,status,assignee_id) VALUES (?,?,?,?)',(title,priority,status,assignee_id))
        return int(cur.lastrowid)

    def update_status(self,task_id:int,status:str):
        with self.conn:
            result=self.conn.execute('UPDATE tasks SET status=? WHERE id=?',(status,task_id))
            if result.rowcount==0:raise LookupError('Задача не найдена')

    def delete(self,task_id:int):
        with self.conn:self.conn.execute('DELETE FROM tasks WHERE id=?',(task_id,))

    def transfer_task(self,task_id:int,new_assignee:int):
        # Два изменения в одной транзакции: перенос исполнителя и журнал изменения.
        with self.conn:
            self.conn.execute('CREATE TABLE IF NOT EXISTS audit (task_id INTEGER, event TEXT)')
            result=self.conn.execute('UPDATE tasks SET assignee_id=? WHERE id=?',(new_assignee,task_id))
            if result.rowcount!=1:raise LookupError('Задача не найдена')
            self.conn.execute('INSERT INTO audit(task_id,event) VALUES (?,?)',(task_id,'смена исполнителя'))

    def close(self):self.conn.close()


class Service:
    def __init__(self,repo:Repository):self.repo=repo

    def queries(self):
        # 15 SQL-запросов: простые, с JOIN/LEFT JOIN, GROUP BY/HAVING и параметрами.
        statements=[
            ('01 Все задачи','SELECT * FROM tasks ORDER BY id LIMIT 3',()),
            ('02 По ID','SELECT * FROM tasks WHERE id=?',(1,)),
            ('03 По статусу','SELECT * FROM tasks WHERE status=? LIMIT 3',('new',)),
            ('04 По приоритету','SELECT * FROM tasks WHERE priority>=? LIMIT 3',(4,)),
            ('05 Сортировка','SELECT * FROM tasks ORDER BY priority DESC LIMIT 3',()),
            ('06 JOIN','SELECT t.title,u.name FROM tasks t JOIN users u ON u.id=t.assignee_id LIMIT 3',()),
            ('07 LEFT JOIN','SELECT u.name, t.title FROM users u LEFT JOIN tasks t ON t.assignee_id=u.id LIMIT 3',()),
            ('08 GROUP BY','SELECT status, COUNT(*) n FROM tasks GROUP BY status',()),
            ('09 HAVING','SELECT assignee_id, COUNT(*) n FROM tasks GROUP BY assignee_id HAVING COUNT(*)>?',(2,)),
            ('10 COUNT','SELECT COUNT(*) n FROM tasks',()),
            ('11 AVG','SELECT ROUND(AVG(priority),2) avg_priority FROM tasks',()),
            ('12 MAX','SELECT MAX(priority) max_priority FROM tasks',()),
            ('13 MIN','SELECT MIN(priority) min_priority FROM tasks',()),
            ('14 N:M','SELECT t.title,g.name tag FROM tasks t JOIN task_tags tt ON tt.task_id=t.id JOIN tags g ON g.id=tt.tag_id LIMIT 3',()),
            ('15 Поиск','SELECT * FROM tasks WHERE title LIKE ? LIMIT 3',('%1%',)),
        ]
        return [(name,self.repo.run(sql,args)) for name,sql,args in statements]

class DocumentCache:
    """Автономный TTL-кэш с тем же интерфейсом, что и RedisCache."""
    def __init__(self,ttl=30):self.cache:dict[str,tuple[float,Any]]={};self.ttl=ttl
    def get(self,key):
        item=self.cache.get(key)
        if not item or item[0]<time.monotonic():return None
        return item[1]
    def set(self,key,value):self.cache[key]=(time.monotonic()+self.ttl,value)
    def invalidate(self,key):self.cache.pop(key,None)


class RedisCache:
    """Redis-адаптер для cache-aside; значения хранятся как JSON-документы."""
    def __init__(self,client,ttl=30):self.client=client;self.ttl=ttl
    def get(self,key):
        value=self.client.get(key)
        return json.loads(value) if value is not None else None
    def set(self,key,value):
        self.client.setex(key,self.ttl,json.dumps(value,ensure_ascii=False))
    def invalidate(self,key):self.client.delete(key)


def make_cache():
    """Use Redis when REDIS_URL is configured, otherwise use the local fallback."""
    url=os.getenv('REDIS_URL')
    if not url:return DocumentCache()
    try:
        import redis
        client=redis.Redis.from_url(url,decode_responses=True)
        client.ping()
        return RedisCache(client)
    except Exception as exc:
        print(f'Redis недоступен, используется локальный TTL-кэш: {exc}')
        return DocumentCache()


def demo():
    repo=Repository(':memory:');repo.setup();repo.seed()
    service=Service(repo)
    for name,value in service.queries():
        print(name,':',json.dumps(value[:2],ensure_ascii=False))
    task_id=repo.add('Проверить API',5,'new',1)
    repo.update_status(task_id,'done');repo.transfer_task(task_id,2)
    print('Транзакция:',repo.run('SELECT * FROM audit WHERE task_id=?',(task_id,)))
    cache=DocumentCache();cache.set('task',repo.run('SELECT * FROM tasks WHERE id=?',(task_id,))[0]);print('Кэш:',cache.get('task'))
    repo.delete(task_id);cache.invalidate('task');print('Кэш после удаления:',cache.get('task'))
    repo.close()


def serve():
    repo=Repository();repo.setup();repo.seed()
    cache=make_cache()
    static_dir=Path(__file__).with_name('static').resolve()
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path=='/tasks':
                data=cache.get('tasks:list')
                if data is None:
                    data=repo.run('SELECT * FROM tasks ORDER BY id')
                    cache.set('tasks:list',data)
            elif self.path=='/health':data={'status':'ok'}
            elif self.path.startswith('/static/'):
                name=self.path.removeprefix('/static/').split('?',1)[0]
                resource=(static_dir/name).resolve()
                if static_dir not in resource.parents or not resource.is_file():
                    self.send_error(404);return
                raw=resource.read_bytes()
                self.send_response(200)
                self.send_header('Content-Type',{'css':'text/css','js':'text/javascript','svg':'image/svg+xml'}.get(resource.suffix.removeprefix('.'),'application/octet-stream'))
                self.send_header('Cache-Control','public, max-age=3600')
                self.send_header('Content-Length',str(len(raw)))
                self.end_headers();self.wfile.write(raw);return
            else:self.send_error(404);return
            raw=json.dumps(data,ensure_ascii=False).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type','application/json; charset=utf-8')
            self.send_header('Cache-Control','public, max-age=60')
            self.send_header('Content-Length',str(len(raw)))
            self.end_headers();self.wfile.write(raw)
    print('HTTP сервер: http://127.0.0.1:8011/tasks')
    try:ThreadingHTTPServer(('127.0.0.1',8011),Handler).serve_forever()
    except KeyboardInterrupt:print('Завершено')
    finally:repo.close()

if __name__=='__main__':
    if '--server' in sys.argv:serve()
    else:demo()
