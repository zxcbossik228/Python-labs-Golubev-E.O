import pytest
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from main import make_engine, RestaurantRepository, RestaurantService, Order, OrderItem

@pytest.fixture
def r():
 engine=make_engine(True)
 with Session(engine) as db:
  repo=RestaurantRepository(db)
  yield repo
 engine.dispose()

def test_create_customer(r):assert r.customer('Пётр').id==1
def test_create_dish(r):assert r.dish('Суп',100).price==100
def test_bad_price(r):
 with pytest.raises(ValueError):r.dish('Суп',-1)
def test_search(r):r.dish('Паста',350);assert len(r.search('аст'))==1
def test_sort(r):r.dish('А',300);r.dish('Б',100);assert r.dishes(sort='price')[0].name=='Б'
def test_update(r):d=r.dish('А',300);assert r.edit_dish(d.id,100).price==100
def test_delete(r):d=r.dish('А',300);r.delete_dish(d.id);r.db.flush();assert r.get_dish(d.id) is None
def test_order(r):
 c=r.customer('Иван');a=r.dish('Паста',350);b=r.dish('Суп',210)
 o=RestaurantService(r).create_order(c.id,[(a.id,2),(b.id,1)])
 assert RestaurantService.total(o)==910

def test_order_missing_dish_rolls_back(r):
 c=r.customer('Иван')
 with pytest.raises(LookupError):RestaurantService(r).create_order(c.id,[(999,1)])
 r.db.rollback()
 assert r.db.query(Order).count()==0

def test_order_empty(r):
 c=r.customer('Иван')
 with pytest.raises(ValueError):RestaurantService(r).create_order(c.id,[])
