from django import forms
from .models import Room,Guest,Booking
class RoomForm(forms.ModelForm):
 class Meta:
  model=Room
  fields=['number','room_type','floor','capacity','price','amenities']
class GuestForm(forms.ModelForm):
 class Meta:
  model=Guest
  fields=['name','email']
class BookingForm(forms.ModelForm):
 class Meta:
  model=Booking
  fields=['room','guest','check_in','check_out']
  widgets={'check_in':forms.DateInput(attrs={'type':'date'}),'check_out':forms.DateInput(attrs={'type':'date'})}
