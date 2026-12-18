from django.contrib import admin
from .models import Room,RoomType,Amenity,Guest,Booking
@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
 list_display=['number','room_type','floor','capacity','price']
 list_filter=['room_type','floor']
 search_fields=['number','room_type__name']
 filter_horizontal=['amenities']
@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
 list_display=['room','guest','check_in','check_out','status']
 list_filter=['status','check_in']
 search_fields=['guest__name','room__number']
admin.site.register([RoomType,Amenity,Guest])
