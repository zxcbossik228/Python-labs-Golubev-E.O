"""Практика №17, вариант 5: aiogram 3 Telegram-бот для бронирования гостиницы.
python main.py --demo: локальный запуск логики; python main.py: бот с BOT_TOKEN.
"""
from __future__ import annotations
import asyncio
from datetime import date
import logging
import os
from pathlib import Path
import sqlite3
import sys

logging.basicConfig(level=logging.INFO)
DB=Path(__file__).with_name('bot_hotel.db')


def parse_date(text:str)->date:
    try:return date.fromisoformat(text)
    except ValueError as exc:raise ValueError('Введите дату в формате ГГГГ-ММ-ДД') from exc

class HotelRepository:
    def __init__(self,path=':memory:'):
        self.conn=sqlite3.connect(path,check_same_thread=False)
        self.conn.row_factory=sqlite3.Row
        self.conn.executescript('''
          CREATE TABLE IF NOT EXISTS rooms(number INTEGER PRIMARY KEY,type TEXT,price INTEGER);
          CREATE TABLE IF NOT EXISTS guests(id INTEGER PRIMARY KEY,name TEXT);
          CREATE TABLE IF NOT EXISTS bookings(id INTEGER PRIMARY KEY,room INTEGER NOT NULL REFERENCES rooms(number),guest INTEGER,checkin TEXT,checkout TEXT,status TEXT);
        ''')
        if self.conn.execute('SELECT COUNT(*) FROM rooms').fetchone()[0]==0:
            self.conn.executemany('INSERT INTO rooms VALUES(?,?,?)',[(101,'standard',2500),(102,'comfort',3800),(103,'lux',6500)])
            self.conn.commit()
    def available(self,start:date,end:date):
        if start>=end:raise ValueError('Дата выезда позже даты заезда')
        rows=self.conn.execute('''SELECT r.* FROM rooms r WHERE NOT EXISTS (
              SELECT 1 FROM bookings b WHERE b.room=r.number AND b.status='active'
              AND b.checkin<? AND b.checkout>?) ORDER BY r.number''',(end.isoformat(),start.isoformat()))
        return [dict(x) for x in rows]
    def book(self,telegram_id:int,name:str,number:int,start:date,end:date):
        if not name.strip():raise ValueError('Имя обязательно')
        if not any(x['number']==number for x in self.available(start,end)):
            raise ValueError('Номер занят или не существует')
        with self.conn:
            self.conn.execute('INSERT OR REPLACE INTO guests(id,name) VALUES (?,?)',(telegram_id,name))
            result=self.conn.execute('INSERT INTO bookings(room,guest,checkin,checkout,status) VALUES (?,?,?,?,?)',(number,telegram_id,start.isoformat(),end.isoformat(),'active'))
        return result.lastrowid
    def history(self,telegram_id:int):
        return [dict(x) for x in self.conn.execute('SELECT * FROM bookings WHERE guest=? ORDER BY id DESC',(telegram_id,))]
    def cancel(self,telegram_id:int,booking_id:int):
        with self.conn:
            result=self.conn.execute("UPDATE bookings SET status='cancelled' WHERE guest=? AND id=? AND status='active'",(telegram_id,booking_id))
        if result.rowcount==0:raise LookupError('Активная бронь не найдена')


def demo():
    h=HotelRepository()
    print('Номера:',h.available(date(2027,1,1),date(2027,1,5)))
    bid=h.book(123,'Иван',101,date(2027,1,1),date(2027,1,5))
    print('Создана бронь:',bid)
    print('Свободные:',[x['number'] for x in h.available(date(2027,1,3),date(2027,1,6))])
    print('История:',h.history(123))
    h.cancel(123,bid)
    print('После отмены:',h.history(123))


async def start_bot():
    from aiogram import Bot, Dispatcher, Router, F, BaseMiddleware
    from aiogram.filters import Command, CommandStart
    from aiogram.fsm.context import FSMContext
    from aiogram.fsm.state import State, StatesGroup
    from aiogram.types import Message, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
    from aiogram.types import TelegramObject
    from typing import Callable, Awaitable, Any
    token=os.getenv('BOT_TOKEN')
    if not token:
        print('Укажите BOT_TOKEN в переменных окружения. Получить токен можно в @BotFather.')
        return
    repo=HotelRepository(str(DB))
    bot=Bot(token=token)
    dp=Dispatcher()
    router=Router()

    class BookingForm(StatesGroup):
        name=State()
        date_start=State()
        date_end=State()
        room=State()

    class LoggingMiddleware(BaseMiddleware):
        async def __call__(self,handler:Callable,event:TelegramObject,data:dict[str,Any]):
            logging.info('Событие Telegram: %s',type(event).__name__)
            return await handler(event,data)

    router.message.middleware(LoggingMiddleware())
    menu=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text='/rooms'),KeyboardButton(text='/book')],[KeyboardButton(text='/history')]],resize_keyboard=True)

    @router.message(CommandStart())
    async def start(message:Message):
        await message.answer('Отель. /rooms — номера, /book — бронирование, /history — история, /cancel_booking ID — отмена.',reply_markup=menu)

    @router.message(Command('rooms'))
    async def rooms(message:Message):
        keyboard=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=f"№{r['number']} — {r['type']}",callback_data=f"room:{r['number']}")] for r in repo.available(date(2000,1,1),date(2000,1,2))])
        await message.answer('Наши номера (для выбора свободных на даты используйте /book):',reply_markup=keyboard)

    @router.callback_query(F.data.startswith('room:'))
    async def room_info(callback:CallbackQuery):
        number=int(callback.data.split(':')[1])
        row=repo.conn.execute('SELECT * FROM rooms WHERE number=?',(number,)).fetchone()
        await callback.answer()
        await callback.message.answer(f"№{row['number']}, {row['type']}, {row['price']} руб./ночь")

    @router.message(Command('book'))
    async def book_begin(message:Message,state:FSMContext):
        await state.set_state(BookingForm.name)
        await message.answer('Имя гостя:')

    @router.message(BookingForm.name)
    async def book_name(message:Message,state:FSMContext):
        if not message.text or not message.text.strip():await message.answer('Введите имя');return
        await state.update_data(name=message.text.strip())
        await state.set_state(BookingForm.date_start)
        await message.answer('Дата заезда (ГГГГ-ММ-ДД):')

    @router.message(BookingForm.date_start)
    async def book_start(message:Message,state:FSMContext):
        try:start=parse_date(message.text or '')
        except ValueError as exc:await message.answer(str(exc));return
        await state.update_data(start=start.isoformat())
        await state.set_state(BookingForm.date_end)
        await message.answer('Дата выезда (ГГГГ-ММ-ДД):')

    @router.message(BookingForm.date_end)
    async def book_end(message:Message,state:FSMContext):
        data=await state.get_data()
        try:
            end=parse_date(message.text or '')
            rooms=repo.available(parse_date(data['start']),end)
        except ValueError as exc:await message.answer(str(exc));return
        if not rooms:await message.answer('Свободных номеров нет. Начните заново: /book');await state.clear();return
        await state.update_data(end=end.isoformat())
        await state.set_state(BookingForm.room)
        await message.answer('Свободные номера: '+', '.join(str(x['number']) for x in rooms)+'\nВведите номер:')

    @router.message(BookingForm.room)
    async def book_room(message:Message,state:FSMContext):
        data=await state.get_data()
        try:
            number=int(message.text or '')
            bid=repo.book(message.from_user.id,data['name'],number,parse_date(data['start']),parse_date(data['end']))
        except (ValueError,TypeError) as exc:await message.answer('Ошибка: '+str(exc));return
        await state.clear()
        await message.answer(f'Бронирование №{bid} подтверждено')

    @router.message(Command('history'))
    async def history(message:Message):
        rows=repo.history(message.from_user.id)
        await message.answer('\n'.join(f"Бронь {x['id']}, номер {x['room']}, {x['checkin']}—{x['checkout']}: {x['status']}" for x in rows) or 'Броней нет')

    @router.message(Command('cancel_booking'))
    async def cancel_booking(message:Message):
        try:
            bid=int((message.text or '').split()[1])
            repo.cancel(message.from_user.id,bid)
            await message.answer('Бронь отменена')
        except (ValueError,IndexError,LookupError) as exc:await message.answer('Ошибка: '+str(exc))

    dp.include_router(router)
    await dp.start_polling(bot)

if __name__=='__main__':
    if '--demo' in sys.argv:demo()
    else:
        try:asyncio.run(start_bot())
        except ImportError as exc:
            print('Установите зависимости: pip install -r requirements.txt');raise SystemExit(2) from exc
