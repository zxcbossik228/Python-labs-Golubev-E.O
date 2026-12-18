import pytest
from fastapi.testclient import TestClient
from main import app, repo

@pytest.fixture
def c():
    repo.items.clear()
    with TestClient(app) as client:
        yield client

@pytest.fixture
def created(c):
    r=c.post('/tasks',json={'id':1,'title':'Отчёт','priority':5,'status':'new','assignee':'Иван'})
    assert r.status_code==201
    return c

def test_health(c):assert c.get('/health').json()['status']=='ok'
def test_empty(c):assert c.get('/tasks').json()==[]
def test_create(c):assert c.post('/tasks',json={'id':1,'title':'Тест','priority':2,'status':'new','assignee':'Иван'}).status_code==201
def test_get(created):assert created.get('/tasks/1').json()['title']=='Отчёт'
def test_missing(c):assert c.get('/tasks/999').status_code==404
def test_duplicate(created):assert created.post('/tasks',json={'id':1,'title':'Тест','priority':2,'status':'new','assignee':'Иван'}).status_code==409
def test_bad_priority(c):assert c.post('/tasks',json={'id':1,'title':'Тест','priority':9,'status':'new','assignee':'Иван'}).status_code==422
def test_put(created):assert created.put('/tasks/1',json={'id':1,'title':'Новый','priority':1,'status':'done','assignee':'Пётр'}).json()['title']=='Новый'
def test_patch(created):assert created.patch('/tasks/1',json={'status':'done'}).json()['status']=='done'
def test_delete(created):assert created.delete('/tasks/1').status_code==204
def test_filter(created):assert len(created.get('/tasks?priority=5').json())==1
def test_special(created):assert len(created.get('/tasks/by-priority/5').json())==1
def test_bad_sort(c):assert c.get('/tasks?sort=invalid').status_code==422
