from django.core.management.base import BaseCommand
from rooms.models import RoomType,Room,Amenity
class Command(BaseCommand):
 help='Создать 20 демонстрационных гостиничных номеров'
 def handle(self,*args,**kwargs):
  for name in ['Стандарт','Комфорт','Люкс']:RoomType.objects.get_or_create(name=name)
  wifi,_=Amenity.objects.get_or_create(name='Wi-Fi')
  types=list(RoomType.objects.order_by('name'))
  for i in range(101,121):
   room,_=Room.objects.get_or_create(number=i,defaults={'room_type':types[i%3],'floor':1+(i-101)//8,'capacity':2,'price':2500+(i%3)*1500})
   room.amenities.add(wifi)
  self.stdout.write(self.style.SUCCESS('Демонстрационные номера созданы'))
