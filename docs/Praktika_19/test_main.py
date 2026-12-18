import pytest,httpx
from contextlib import closing
from tempfile import TemporaryDirectory
from pathlib import Path
from fastapi.testclient import TestClient
from services.shared import CircuitBreaker,CircuitOpen
from services import menu,delivery

def test_breaker_success():assert CircuitBreaker().call(lambda:42)==42

def test_breaker_opens():
 b=CircuitBreaker(failures=2)
 def fail():raise httpx.ConnectError('down')
 with pytest.raises(httpx.ConnectError):b.call(fail)
 with pytest.raises(httpx.ConnectError):b.call(fail)
 with pytest.raises(CircuitOpen):b.call(lambda:1)

def test_breaker_resets():
 b=CircuitBreaker();b.count=1;assert b.call(lambda:'ok')=='ok';assert b.count==0

def test_menu_create(tmp_path,monkeypatch):
 monkeypatch.setattr(menu,'DB',str(tmp_path/'menu.db'))
 with TestClient(menu.app) as c:
  assert c.post('/dishes',json={'name':'Паста','price':350}).status_code==201
  assert len(c.get('/dishes').json())==1

def test_menu_missing(tmp_path,monkeypatch):
 monkeypatch.setattr(menu,'DB',str(tmp_path/'menu.db'))
 with TestClient(menu.app) as c:assert c.get('/dishes/999').status_code==404

def test_delivery_event(tmp_path,monkeypatch):
 monkeypatch.setattr(delivery,'DB',str(tmp_path/'delivery.db'))
 assert delivery.process_event({'event':'OrderCreated','order_id':123,'address':'Тест'})
 with closing(delivery.conn()) as c:assert c.execute('SELECT COUNT(*) FROM deliveries').fetchone()[0]==1

def test_idempotent_event(tmp_path,monkeypatch):
 monkeypatch.setattr(delivery,'DB',str(tmp_path/'delivery.db'))
 event={'event':'OrderCreated','order_id':123,'address':'Тест'}
 delivery.process_event(event);delivery.process_event(event)
 with closing(delivery.conn()) as c:assert c.execute('SELECT COUNT(*) FROM deliveries').fetchone()[0]==1

def test_ignore_event(tmp_path,monkeypatch):
 monkeypatch.setattr(delivery,'DB',str(tmp_path/'delivery.db'))
 assert not delivery.process_event({'event':'WrongEvent'})
