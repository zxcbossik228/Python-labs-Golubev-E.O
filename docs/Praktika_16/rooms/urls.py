from django.urls import path
from . import views
urlpatterns=[
 path('',views.rooms_list,name='rooms_list'),path('rooms/new/',views.room_form,name='room_create'),
 path('rooms/<int:pk>/edit/',views.room_form,name='room_edit'),path('rooms/<int:pk>/delete/',views.room_delete,name='room_delete'),
 path('guests/new/',views.guest_form,name='guest_create'),path('bookings/',views.bookings_list,name='bookings_list'),
 path('bookings/new/',views.booking_form,name='booking_create'),path('bookings/<int:pk>/cancel/',views.cancel_booking,name='booking_cancel'),
 path('health/',views.health,name='health')]
