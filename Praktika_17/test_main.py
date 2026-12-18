import pytest
from datetime import date
from main import HotelRepository,parse_date
@pytest.fixture
def r():return HotelRepository()
def test_dates():assert parse_date('2027-01-03')==date(2027,1,3)
def test_bad_date():
 with pytest.raises(ValueError):parse_date('sunday')
def test_available(r):assert len(r.available(date(2027,1,1),date(2027,1,3)))==3
def test_booking(r):
 r.book(1,'Иван',101,date(2027,1,1),date(2027,1,3));assert len(r.available(date(2027,1,1),date(2027,1,3)))==2
def test_overlap(r):
 r.book(1,'Иван',101,date(2027,1,1),date(2027,1,3))
 with pytest.raises(ValueError):r.book(2,'Анна',101,date(2027,1,2),date(2027,1,4))
def test_cancel(r):
 bid=r.book(1,'Иван',101,date(2027,1,1),date(2027,1,3));r.cancel(1,bid)
 assert r.history(1)[0]['status']=='cancelled'
def test_wrong_owner(r):
 bid=r.book(1,'Иван',101,date(2027,1,1),date(2027,1,3))
 with pytest.raises(LookupError):r.cancel(2,bid)
def test_invalid_interval(r):
 with pytest.raises(ValueError):r.available(date(2027,1,3),date(2027,1,1))
