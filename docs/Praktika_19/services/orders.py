"""Микросервис заказов (своя SQLite и событие RabbitMQ OrderCreated)."""
import os,sqlite3
from contextlib import closing
import httpx
from fastapi import FastAPI,HTTPException
from pydantic import BaseModel,Field
from .shared import retry_request,publish_event
DB=os.getenv('ORDERS_DB','data/orders.db')
MENU_URL=os.getenv('MENU_URL','http://127.0.0.1:8111')
app=FastAPI(title='Orders Service')

class OrderIn(BaseModel):
 customer:str=Field(min_length=1)
 dish_id:int=Field(gt=0)
 quantity:int=Field(ge=1)
 address:str=Field(min_length=1)

def conn():
 os.makedirs(os.path.dirname(DB) or '.',exist_ok=True)
 c=sqlite3.connect(DB);c.row_factory=sqlite3.Row
 c.execute('CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY,customer TEXT,dish_id INTEGER,quantity INTEGER,total REAL,address TEXT,status TEXT)')
 c.commit();return c

@app.get('/health')
def health():return {'status':'ok','service':'orders'}

@app.get('/orders')
def list_orders():
 with closing(conn()) as c:return [dict(x) for x in c.execute('SELECT * FROM orders')]

@app.post('/orders',status_code=201)
def create_order(data:OrderIn):
 try:
  dish=retry_request('GET',f'{MENU_URL}/dishes/{data.dish_id}').json()
 except httpx.HTTPStatusError as exc:
  raise HTTPException(400,'Блюдо отсутствует') from exc
 except httpx.RequestError as exc:
  raise HTTPException(503,'Сервис меню недоступен') from exc
 total=round(dish['price']*data.quantity,2)
 with closing(conn()) as c:
  try:
   c.execute('BEGIN')
   cur=c.execute('INSERT INTO orders(customer,dish_id,quantity,total,address,status) VALUES (?,?,?,?,?,?)',(data.customer,data.dish_id,data.quantity,total,data.address,'new'))
   order_id=cur.lastrowid
   # При недоступности брокера транзакция заказов откатывается.
   publish_event({'event':'OrderCreated','order_id':order_id,'address':data.address,'total':total})
   c.commit()
  except Exception as exc:
   c.rollback();raise HTTPException(503,f'Брокер сообщений недоступен: {exc}') from exc
 return {'id':order_id,'total':total,'status':'new'}
