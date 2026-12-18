import pytest
from main import CartItem,cart_total

def test_total():assert cart_total([CartItem('Паста',350,2),CartItem('Суп',210,1)])==910
def test_empty():
 with pytest.raises(ValueError):cart_total([])
def test_negative():
 with pytest.raises(ValueError):cart_total([CartItem('Паста',-1,2)])
def test_bad_qty():
 with pytest.raises(ValueError):cart_total([CartItem('Паста',300,0)])

def test_flask_health():
 pytest.importorskip('flask')
 from main import create_app
 client=create_app('sqlite:///:memory:').test_client()
 assert client.get('/health').json['status']=='ok'

def test_flask_menu():
 pytest.importorskip('flask')
 from main import create_app
 client=create_app('sqlite:///:memory:').test_client()
 assert client.get('/').status_code==200
