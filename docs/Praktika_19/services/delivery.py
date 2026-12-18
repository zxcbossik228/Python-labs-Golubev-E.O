"""Сервис доставки, потребляет OrderCreated из RabbitMQ."""
from __future__ import annotations
import json,os,sqlite3,threading,time
from contextlib import closing
from fastapi import FastAPI
DB=os.getenv('DELIVERY_DB','data/delivery.db')
app=FastAPI(title='Delivery Service')

def conn():
 os.makedirs(os.path.dirname(DB) or '.',exist_ok=True)
 c=sqlite3.connect(DB);c.row_factory=sqlite3.Row
 c.execute('CREATE TABLE IF NOT EXISTS deliveries(order_id INTEGER PRIMARY KEY,address TEXT,status TEXT)');c.commit();return c

def process_event(event):
 if event.get('event')!='OrderCreated':return False
 with closing(conn()) as c:
  c.execute('INSERT OR IGNORE INTO deliveries(order_id,address,status) VALUES (?,?,?)',(event['order_id'],event['address'],'created'))
  c.commit()
 return True

def consume_loop():
 while True:
  try:
   import pika
   connection=pika.BlockingConnection(pika.URLParameters(os.getenv('RABBITMQ_URL','amqp://guest:guest@localhost:5672/')))
   channel=connection.channel();channel.queue_declare(queue='restaurant_orders',durable=True)
   def on_message(ch,method,properties,body):
    try:process_event(json.loads(body));ch.basic_ack(method.delivery_tag)
    except Exception:ch.basic_nack(method.delivery_tag,requeue=True)
   channel.basic_consume(queue='restaurant_orders',on_message_callback=on_message)
   channel.start_consuming()
  except Exception as error:
   print('Ошибка брокера, повторное подключение:',error,flush=True)
   time.sleep(3)

@app.on_event('startup')
def startup():
 conn().close()
 threading.Thread(target=consume_loop,daemon=True).start()

@app.get('/health')
def health():return {'status':'ok','service':'delivery'}

@app.get('/deliveries')
def deliveries():
 with closing(conn()) as c:return [dict(row) for row in c.execute('SELECT * FROM deliveries')]
