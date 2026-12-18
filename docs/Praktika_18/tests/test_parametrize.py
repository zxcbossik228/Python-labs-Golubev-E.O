import pytest
from main import valid_room,valid_dates,overlapping
@pytest.mark.parametrize('num,price,result',[(1,0,True),(102,1000,True),(0,100,False),(-5,0,False),(1,-1,False)])
def test_room_params(num,price,result):assert valid_room(num,price)==result
@pytest.mark.parametrize('start,end,result',[('2027-01-01','2027-01-02',True),('2027-01-01','2027-01-01',False),('2027-02-01','bad',False)])
def test_dates_params(start,end,result):assert valid_dates(start,end)==result
@pytest.mark.parametrize('a,b,c,d,result',[
 ('2027-01-01','2027-01-05','2027-01-02','2027-01-06',True),
 ('2027-01-01','2027-01-05','2027-01-05','2027-01-07',False),
 ('2027-01-03','2027-01-06','2027-01-01','2027-01-07',True)])
def test_overlap_params(a,b,c,d,result):assert overlapping(a,b,c,d)==result
