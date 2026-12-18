"""Микросервис меню (собственная SQLite)."""
import os,sqlite3
from contextlib import closing
from fastapi import FastAPI,HTTPException
from pydantic import BaseModel,Field
DB=os.getenv('MENU_DB','data/menu.db')
app=FastAPI(title='Menu Service')

class Dish(BaseModel):
 name:str=Field(min_length=1)
 price:float=Field(gt=0)

def conn():
 os.makedirs(os.path.dirname(DB) or '.',exist_ok=True)
 c=sqlite3.connect(DB)
 c.row_factory=sqlite3.Row
 c.execute('CREATE TABLE IF NOT EXISTS dishes(id INTEGER PRIMARY KEY,name TEXT NOT NULL,price REAL NOT NULL)')
 c.commit();return c

@app.get('/health')
def health():return {'status':'ok','service':'menu'}

@app.get('/dishes')
def list_dishes():
 with closing(conn()) as c:return [dict(r) for r in c.execute('SELECT * FROM dishes ORDER BY id')]

@app.post('/dishes',status_code=201)
def add_dish(dish:Dish):
 with closing(conn()) as c:
  cur=c.execute('INSERT INTO dishes(name,price) VALUES (?,?)',(dish.name,dish.price))
  c.commit();return {'id':cur.lastrowid,**dish.model_dump()}

@app.get('/dishes/{dish_id}')
def get_dish(dish_id:int):
 with closing(conn()) as c:
  r=c.execute('SELECT * FROM dishes WHERE id=?',(dish_id,)).fetchone()
  if not r:raise HTTPException(404,'Блюдо не найдено')
  return dict(r)
