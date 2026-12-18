"""Схема межсервисного взаимодействия, повторных попыток и Circuit Breaker."""
from __future__ import annotations
import os
import time
import httpx

class CircuitOpen(Exception):pass

class CircuitBreaker:
    def __init__(self,failures=3,cooldown=10):
        self.failures=failures;self.cooldown=cooldown
        self.count=0;self.blocked_until=0.0

    def call(self,request_callable):
        if time.monotonic()<self.blocked_until:raise CircuitOpen('Цепь разомкнута, сервис временно недоступен')
        try:
            result=request_callable()
            self.count=0;self.blocked_until=0
            return result
        except (httpx.RequestError, httpx.HTTPStatusError) as error:
            self.count+=1
            if self.count>=self.failures:self.blocked_until=time.monotonic()+self.cooldown
            raise


def retry_request(method,url,json_data=None,retries=3):
    error=None
    for attempt in range(retries):
        try:
            with httpx.Client(timeout=3) as client:
                resp=client.request(method,url,json=json_data)
                resp.raise_for_status()
                return resp
        except (httpx.RequestError,httpx.HTTPStatusError) as exc:
            error=exc
            if attempt+1<retries:time.sleep(0.15*(attempt+1))
    raise error


def publish_event(payload:dict):
    import pika
    url=os.getenv('RABBITMQ_URL','amqp://guest:guest@localhost:5672/')
    connection=pika.BlockingConnection(pika.URLParameters(url))
    try:
        channel=connection.channel();channel.queue_declare(queue='restaurant_orders',durable=True)
        import json
        channel.basic_publish(exchange='',routing_key='restaurant_orders',body=json.dumps(payload,ensure_ascii=False).encode(),properties=pika.BasicProperties(delivery_mode=2))
    finally:connection.close()
