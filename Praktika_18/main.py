"""Практика №18, вариант 5: тестируемая система бронирования гостиницы.
Запуск python main.py; тесты python -m pytest -v.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import date
import sqlite3

@dataclass(frozen=True)
class Room:
    number:int
    price:float

@dataclass(frozen=True)
class Booking:
    id:int
    room:int
    start:str
    end:str
    status:str

class HotelError(Exception):pass
class NotFound(HotelError):pass
class AlreadyBooked(HotelError):pass


def valid_room(number:int,price:float)->bool:
    return isinstance(number,int) and not isinstance(number,bool) and number>0 and price>=0


def valid_dates(start:str,end:str)->bool:
    try:return date.fromisoformat(start)<date.fromisoformat(end)
    except (ValueError,TypeError):return False


def overlapping(a:str,b:str,c:str,d:str)->bool:
    if not valid_dates(a,b) or not valid_dates(c,d):raise ValueError('Некорректные даты')
    return a<d and c<b

class HotelRepository:
    def __init__(self,path=':memory:'):
        self.conn=sqlite3.connect(path)
        self.conn.execute('PRAGMA foreign_keys=ON')
        self.conn.executescript('''
            CREATE TABLE IF NOT EXISTS rooms(number INTEGER PRIMARY KEY,price REAL NOT NULL);
            CREATE TABLE IF NOT EXISTS bookings(id INTEGER PRIMARY KEY,room INTEGER NOT NULL REFERENCES rooms(number),start TEXT NOT NULL,end TEXT NOT NULL,status TEXT NOT NULL);''')
    def create_room(self,room:Room):
        try:
            with self.conn:self.conn.execute('INSERT INTO rooms VALUES (?,?)',(room.number,room.price))
        except sqlite3.IntegrityError as exc:raise ValueError('Номер существует') from exc
    def get_room(self,number:int)->Room|None:
        row=self.conn.execute('SELECT number,price FROM rooms WHERE number=?',(number,)).fetchone()
        return Room(*row) if row else None
    def list_rooms(self)->list[Room]:return [Room(*r) for r in self.conn.execute('SELECT number,price FROM rooms').fetchall()]
    def active_bookings(self,room:int)->list[Booking]:return [Booking(*r) for r in self.conn.execute("SELECT id,room,start,end,status FROM bookings WHERE room=? AND status='active'",(room,)).fetchall()]
    def create_booking(self,room:int,start:str,end:str)->Booking:
        with self.conn:
            cur=self.conn.execute("INSERT INTO bookings(room,start,end,status) VALUES (?,?,?,'active')",(room,start,end))
        return Booking(cur.lastrowid,room,start,end,'active')
    def get_booking(self,booking_id:int)->Booking|None:
        row=self.conn.execute('SELECT id,room,start,end,status FROM bookings WHERE id=?',(booking_id,)).fetchone()
        return Booking(*row) if row else None
    def cancel(self,booking_id:int):
        with self.conn:
            changed=self.conn.execute("UPDATE bookings SET status='cancelled' WHERE id=? AND status='active'",(booking_id,))
        return changed.rowcount
    def close(self):self.conn.close()

class HotelService:
    def __init__(self,repo:HotelRepository):self.repo=repo
    def create_room(self,number:int,price:float):
        if not valid_room(number,price):raise ValueError('Некорректные параметры номера')
        room=Room(number,price);self.repo.create_room(room);return room
    def get_room(self,number:int):
        room=self.repo.get_room(number)
        if room is None:raise NotFound('Номер не найден')
        return room
    def available(self,start:str,end:str)->list[Room]:
        if not valid_dates(start,end):raise ValueError('Некорректные даты')
        return [r for r in self.repo.list_rooms() if not any(overlapping(b.start,b.end,start,end) for b in self.repo.active_bookings(r.number))]
    def book(self,number:int,start:str,end:str):
        self.get_room(number)
        if not valid_dates(start,end):raise ValueError('Некорректные даты')
        if not any(r.number==number for r in self.available(start,end)):
            raise AlreadyBooked('Номер занят')
        return self.repo.create_booking(number,start,end)
    def cancel(self,booking_id:int):
        if booking_id<=0:raise ValueError('Некорректный ID')
        if not self.repo.cancel(booking_id):raise NotFound('Активная бронь не найдена')
        return True
    def price(self,number:int,start:str,end:str):
        if not valid_dates(start,end):raise ValueError('Некорректные даты')
        return round((date.fromisoformat(end)-date.fromisoformat(start)).days*self.get_room(number).price,2)


def demo():
    repo=HotelRepository();service=HotelService(repo)
    for number,price in [(101,2500),(102,3500),(103,5000)]:service.create_room(number,price)
    booking=service.book(101,'2027-01-10','2027-01-13')
    print('Бронь:',booking)
    print('Стоимость:',service.price(101,'2027-01-10','2027-01-13'))
    print('Свободные:',[x.number for x in service.available('2027-01-11','2027-01-12')])
    try:service.book(101,'2027-01-11','2027-01-14')
    except AlreadyBooked as exc:print('Защита от пересечения:',exc)
    service.cancel(booking.id)
    print('После отмены доступны:',[x.number for x in service.available('2027-01-11','2027-01-12')])
    repo.close()

if __name__=='__main__':demo()
