"""Практика №19, вариант 5. python main.py --demo; production: docker compose up --build."""
from __future__ import annotations
import os,subprocess,sys
from contextlib import closing
from pathlib import Path

def demo():
 from tempfile import TemporaryDirectory
 from fastapi.testclient import TestClient
 from services import menu,delivery
 with TemporaryDirectory() as path:
  menu.DB=str(Path(path)/'menu.db')
  delivery.DB=str(Path(path)/'delivery.db')
  with TestClient(menu.app) as c:
   print('Создание блюда:',c.post('/dishes',json={'name':'Паста','price':350}).json())
   print('Меню:',c.get('/dishes').json())
  event={'event':'OrderCreated','order_id':1,'address':'ул. Ленина, 10','total':700}
  print('Отправка события:',event)
  delivery.process_event(event)
  # Доставка проверяется напрямую, без запуска RabbitMQ (демонстрация).
  with closing(delivery.conn()) as conn:
   print('Доставка:',[dict(r) for r in conn.execute('SELECT * FROM deliveries')])
  from services.shared import CircuitBreaker
  breaker=CircuitBreaker();print('Circuit Breaker (успешный запрос):',breaker.call(lambda:'ok'))
  print('Docker Compose: сервисы gateway, menu, orders, delivery, rabbitmq')

if __name__=='__main__':
 if '--demo' in sys.argv:demo()
 else:print('Для полной системы запустите: docker compose up --build\nДемо: python main.py --demo')
