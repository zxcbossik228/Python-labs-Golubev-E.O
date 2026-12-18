from django.db import models
from django.core.exceptions import ValidationError
from django.db.models import Q

class RoomType(models.Model):
    name=models.CharField(max_length=60,unique=True)
    def __str__(self):return self.name

class Amenity(models.Model):
    name=models.CharField(max_length=60,unique=True)
    def __str__(self):return self.name

class Room(models.Model):
    number=models.PositiveIntegerField(unique=True)
    room_type=models.ForeignKey(RoomType,on_delete=models.PROTECT,related_name='rooms')
    floor=models.PositiveSmallIntegerField()
    capacity=models.PositiveSmallIntegerField()
    price=models.DecimalField(max_digits=10,decimal_places=2)
    amenities=models.ManyToManyField(Amenity,blank=True)
    def __str__(self):return f'№{self.number} ({self.room_type.name})'

class Guest(models.Model):
    name=models.CharField(max_length=100)
    email=models.EmailField(unique=True)
    def __str__(self):return self.name

class Booking(models.Model):
    STATUS=[('active','Активна'),('cancelled','Отменена')]
    room=models.ForeignKey(Room,on_delete=models.PROTECT,related_name='bookings')
    guest=models.ForeignKey(Guest,on_delete=models.PROTECT,related_name='bookings')
    check_in=models.DateField()
    check_out=models.DateField()
    status=models.CharField(max_length=12,choices=STATUS,default='active')
    def clean(self):
        if self.check_in and self.check_out and self.check_in>=self.check_out:
            raise ValidationError('Выезд должен быть позже заезда')
        if self.room_id and self.check_in and self.check_out and self.status=='active':
            overlapping=Booking.objects.filter(room_id=self.room_id,status='active',check_in__lt=self.check_out,check_out__gt=self.check_in)
            if self.pk:overlapping=overlapping.exclude(pk=self.pk)
            if overlapping.exists():raise ValidationError('Номер уже забронирован на выбранные даты')
    def save(self,*args,**kwargs):
        self.full_clean()
        super().save(*args,**kwargs)
    def __str__(self):return f'{self.room} {self.check_in}—{self.check_out}'
