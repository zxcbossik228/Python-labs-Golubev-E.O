from datetime import date
from django.db.models import Q
from django.core.paginator import Paginator
from django.shortcuts import render,redirect,get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from .models import Room,Guest,Booking
from .forms import RoomForm,GuestForm,BookingForm


def rooms_list(request):
    qs=Room.objects.select_related('room_type').prefetch_related('amenities').order_by('number')
    if request.GET.get('type'):qs=qs.filter(room_type__name__icontains=request.GET['type'])
    if request.GET.get('date_from') and request.GET.get('date_to'):
        start=request.GET['date_from'];end=request.GET['date_to']
        occupied=Booking.objects.filter(status='active',check_in__lt=end,check_out__gt=start).values_list('room_id',flat=True)
        qs=qs.exclude(id__in=occupied)
    if request.GET.get('sort')=='price':qs=qs.order_by('price')
    page=Paginator(qs,10).get_page(request.GET.get('page'))
    return render(request,'rooms/list.html',{'page':page})

@login_required
def room_form(request,pk=None):
    room=get_object_or_404(Room,pk=pk) if pk else None
    form=RoomForm(request.POST or None,instance=room)
    if request.method=='POST' and form.is_valid():form.save();return redirect('rooms_list')
    return render(request,'rooms/form.html',{'form':form})

@login_required
def room_delete(request,pk):
    room=get_object_or_404(Room,pk=pk)
    if request.method=='POST':room.delete();return redirect('rooms_list')
    return render(request,'rooms/delete.html',{'room':room})


def guest_form(request):
    form=GuestForm(request.POST or None)
    if request.method=='POST' and form.is_valid():form.save();return redirect('rooms_list')
    return render(request,'rooms/form.html',{'form':form})


def booking_form(request):
    form=BookingForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        try:form.save();return redirect('bookings_list')
        except Exception as exc:form.add_error(None,str(exc))
    return render(request,'rooms/form.html',{'form':form})


def bookings_list(request):
    bookings=Booking.objects.select_related('room','guest').order_by('-id')
    return render(request,'rooms/bookings.html',{'bookings':bookings})


def cancel_booking(request,pk):
    booking=get_object_or_404(Booking,pk=pk)
    if request.method=='POST':booking.status='cancelled';booking.save();return redirect('bookings_list')
    return render(request,'rooms/delete.html',{'room':booking})


def health(request):return JsonResponse({'status':'ok'})
