import tempfile
from pathlib import Path
from main import HotelRepository,HotelService

def test_integration_file_persistence(tmp_path):
 path=tmp_path/'hotel.db';repo=HotelRepository(str(path));s=HotelService(repo)
 s.create_room(101,1000);booking=s.book(101,'2027-01-01','2027-01-02');repo.close()
 repo2=HotelRepository(str(path));s2=HotelService(repo2)
 assert s2.get_room(101).price==1000
 assert len(s2.available('2027-01-01','2027-01-02'))==0
 repo2.close()

def test_integration_cancel_releases_room(tmp_path):
 repo=HotelRepository(str(tmp_path/'hotel2.db'));s=HotelService(repo)
 s.create_room(201,2000);b=s.book(201,'2027-01-01','2027-01-10')
 assert not s.available('2027-01-03','2027-01-04')
 s.cancel(b.id)
 assert len(s.available('2027-01-03','2027-01-04'))==1
 repo.close()
