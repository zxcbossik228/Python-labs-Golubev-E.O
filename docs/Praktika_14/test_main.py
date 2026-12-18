import pytest
from fastapi.testclient import TestClient
from main import app,repo
@pytest.fixture
def c():
 with repo.lock:repo.conn.execute('DELETE FROM rooms');repo.conn.commit()
 with TestClient(app) as client:yield client
@pytest.fixture
def room(c):
 data={'number':101,'type':'standard','floor':2,'capacity':2,'price':2500,'available':True,'amenities':['wifi']}
 assert c.post('/rooms',json=data).status_code==201
 return c

def test_health(c):assert c.get('/health').json()['status']=='ok'
def test_empty(c):assert c.get('/rooms').json()==[]
def test_create(room):assert room.get('/rooms/101').json()['type']=='standard'
def test_duplicate(room):assert room.post('/rooms',json=room.get('/rooms/101').json()).status_code==409
def test_filter(room):assert room.get('/rooms?type=standard').status_code==200
def test_price_filter(room):assert room.get('/rooms?min_price=3000').json()==[]
def test_available(room):assert len(room.get('/rooms/available').json())==1
def test_put(room):assert room.put('/rooms/101',json={**room.get('/rooms/101').json(),'price':3000}).json()['price']==3000
def test_patch(room):assert room.patch('/rooms/101',json={'available':False}).json()['available'] is False
def test_delete(room):assert room.delete('/rooms/101').status_code==204
def test_missing(c):assert c.get('/rooms/123').status_code==404
def test_validation(c):assert c.post('/rooms',json={'number':1,'type':'lux','floor':1,'capacity':0,'price':-1}).status_code==422
