import pytest
from main import MemoryCollection,MemoryRedis,RoomRepository,RoomService,sample_rooms
@pytest.fixture
def r():
 repo=RoomRepository(MemoryCollection());repo.setup()
 for room in sample_rooms():repo.insert(room)
 return repo

def test_20(r):assert len(r.queries()['free'])+len([x for x in r.queries()['sort_price_asc'] if x['status']=='occupied'])==20
def test_filter(r):assert all(x['price']<=3500 for x in r.queries()['cheap'])
def test_nested(r):assert all(x['features']['area']>=30 for x in r.queries()['large_area'])
def test_array(r):assert all('air_conditioning' in x['amenities'] for x in r.queries()['air_conditioning'])
def test_aggr(r):assert sum(x['count'] for x in r.queries()['group_by_type'])==20
def test_cache(r):
 s=RoomService(r,MemoryRedis());assert s.get(101)['number']==101;s.set_status(101,'occupied');assert s.get(101)['status']=='occupied'
def test_remove(r):r.remove(101);assert r.get(101) is None
def test_wrong(r):
 with pytest.raises(ValueError):r.update_status(101,'broken')
