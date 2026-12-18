import pytest
from datetime import date
from main import periods_overlap

def test_overlap():assert periods_overlap(date(2026,1,1),date(2026,1,4),date(2026,1,3),date(2026,1,5))
def test_no_overlap():assert not periods_overlap(date(2026,1,1),date(2026,1,4),date(2026,1,4),date(2026,1,5))
def test_invalid_date():
 with pytest.raises(ValueError):periods_overlap(date(2026,1,2),date(2026,1,1),date(2026,1,3),date(2026,1,4))
def test_django_installed():
 django=pytest.importorskip('django')
 assert int(django.VERSION[0])>=5
