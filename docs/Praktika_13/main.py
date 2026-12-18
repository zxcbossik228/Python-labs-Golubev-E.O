"""Практика №13, вариант 5: номера отеля в MongoDB и Redis.
python main.py --demo: локальный демонстрационный сценарий.
python main.py --live: требует MongoDB, Redis (docker compose up -d) и pip install -r requirements.txt.
"""
from __future__ import annotations
import json
import os
import sys
import time
from dataclasses import dataclass
from typing import Any


def sample_rooms() -> list[dict]:
    return [dict(number=i,type=('standard','comfort','lux')[i%3], floor=1+(i-101)//8,
                 features={'area':18+(i%3)*12,'balcony':i%2==0},
                 amenities=['wifi','tv']+(['air_conditioning'] if i%2==0 else []),
                 price=2000+(i%3)*1500,status='free' if i%4 else 'occupied') for i in range(101,121)]


class RoomRepository:
    def __init__(self, collection):
        self.collection=collection

    def setup(self):
        self.collection.create_index('number',unique=True)
        self.collection.create_index([('type',1),('price',1)])

    def insert(self,room:dict):
        if room['price']<0 or room['status'] not in ('free','occupied'):
            raise ValueError('Некорректные данные номера')
        return self.collection.insert_one(room)

    def get(self,number:int):
        return self.collection.find_one({'number':number},{'_id':0})

    def update_status(self,number:int,status:str):
        if status not in ('free','occupied'):raise ValueError('Неизвестный статус')
        result=self.collection.update_one({'number':number},{'$set':{'status':status}})
        if result.matched_count==0:raise LookupError('Номер не найден')

    def remove(self,number:int):
        result=self.collection.delete_one({'number':number})
        if result.deleted_count==0:raise LookupError('Номер не найден')

    def queries(self):
        col=self.collection
        def clean(cursor):return [{k:v for k,v in row.items() if k!='_id'} for row in cursor]
        results={
            'free': clean(col.find({'status':'free'},{'_id':0})),
            'lux': clean(col.find({'type':'lux'},{'_id':0})),
            'cheap': clean(col.find({'price':{'$lte':3500}},{'_id':0})),
            'sort_price_asc': clean(col.find({}, {'_id':0}).sort('price',1)),
            'sort_floor_desc':clean(col.find({}, {'_id':0}).sort('floor',-1)),
            'limit_5':clean(col.find({}, {'_id':0}).limit(5)),
            'large_area':clean(col.find({'features.area':{'$gte':30}},{'_id':0})),
            'air_conditioning':clean(col.find({'amenities':'air_conditioning'},{'_id':0})),
            'floor_two':clean(col.find({'floor':2},{'_id':0})),
            'price_gt_2000':clean(col.find({'price':{'$gt':2000}},{'_id':0})),
        }
        results['group_by_type']=list(col.aggregate([{'$group':{'_id':'$type','count':{'$sum':1},'avg_price':{'$avg':'$price'}}}]))
        results['avg_price']=list(col.aggregate([{'$group':{'_id':None,'avg_price':{'$avg':'$price'}}}]))
        return results


class RoomService:
    def __init__(self,repo:RoomRepository,redis_client):
        self.repo=repo;self.redis=redis_client

    def get(self,number:int):
        key=f'room:{number}'
        value=self.redis.get(key)
        if value is not None:
            return json.loads(value)
        room=self.repo.get(number)
        if room is not None:self.redis.setex(key,60,json.dumps(room,ensure_ascii=False))
        return room

    def availability(self):
        key='rooms:free'
        value=self.redis.get(key)
        if value is not None:return json.loads(value)
        rooms=self.repo.queries()['free']
        self.redis.setex(key,30,json.dumps(rooms,ensure_ascii=False))
        return rooms

    def set_status(self,number:int,status:str):
        self.repo.update_status(number,status)
        self.redis.delete(f'room:{number}','rooms:free')


class MemoryRedis:
    def __init__(self):self.data={}
    def get(self,key):
        item=self.data.get(key)
        if item is None:return None
        expires,value=item
        if expires <= time.monotonic():
            self.data.pop(key,None)
            return None
        return value
    def setex(self,key,seconds,value):self.data[key]=(time.monotonic()+seconds,value)
    def delete(self,*keys):
        for k in keys:self.data.pop(k,None)


class MemoryCursor:
    def __init__(self,items):self.items=items
    def __iter__(self):return iter(self.items)
    def sort(self,key,direction):
        self.items.sort(key=lambda r:r.get(key),reverse=direction<0)
        return self
    def limit(self,count):self.items=self.items[:count];return self


class MemoryCollection:
    def __init__(self):self.items=[]
    def create_index(self,*args,**kwargs):pass
    def insert_one(self,room):
        if any(x['number']==room['number'] for x in self.items):raise ValueError('Номер уже существует')
        self.items.append(room.copy());return {'inserted':room['number']}
    @staticmethod
    def match(row,query):
        for key,need in query.items():
            value=row
            for part in key.split('.'):
                value=value.get(part) if isinstance(value,dict) else None
            if isinstance(need,dict):
                for op,n in need.items():
                    if op=='$lte' and not value<=n:return False
                    if op=='$gte' and not value>=n:return False
                    if op=='$gt' and not value>n:return False
            elif isinstance(value,list):
                if need not in value:return False
            elif value!=need:return False
        return True
    def find(self,query,projection=None):return MemoryCursor([r.copy() for r in self.items if self.match(r,query)])
    def find_one(self,query,projection=None):return next(iter(self.find(query)),None)
    def update_one(self,query,update):
        for r in self.items:
            if self.match(r,query):r.update(update['$set']);return type('Result',(),{'matched_count':1})()
        return type('Result',(),{'matched_count':0})()
    def delete_one(self,query):
        for i,r in enumerate(self.items):
            if self.match(r,query):self.items.pop(i);return type('Result',(),{'deleted_count':1})()
        return type('Result',(),{'deleted_count':0})()
    def aggregate(self,pipeline):
        group=pipeline[0]['$group'];key=group['_id']
        output=[]
        keys=sorted({r[key[1:]] for r in self.items}) if key is not None else [None]
        for k in keys:
            vals=[r for r in self.items if key is None or r[key[1:]]==k]
            row={'_id':k}
            if 'count' in group:row['count']=len(vals)
            if 'avg_price' in group:row['avg_price']=sum(x['price'] for x in vals)/len(vals)
            output.append(row)
        return output


def run_demo(repo,cache):
    repo.setup()
    if repo.collection.find_one({'number':101}) is None:
        for room in sample_rooms():repo.insert(room)
    service=RoomService(repo,cache)
    print('Документов:',len(repo.queries()['sort_price_asc']))
    print('Индексы: number (unique), type+price')
    for key,value in repo.queries().items():
        print(key, 'количество:',len(value), 'пример:',str(value[:1])[:115])
    print('Свободных номеров:',len(service.availability()))
    print('Номер 101:',service.get(101))
    service.set_status(101,'occupied')
    print('После бронирования 101:',service.get(101)['status'])
    print('Свободных после обновления кэша:',len(service.availability()))


def main():
    if '--live' in sys.argv:
        try:
            from pymongo import MongoClient
            import redis
        except ImportError as exc:
            print('Установите пакеты: pip install -r requirements.txt');raise SystemExit(2) from exc
        mongo=MongoClient(os.getenv('MONGO_URL','mongodb://localhost:27017'),serverSelectionTimeoutMS=2500)
        cache=redis.Redis.from_url(os.getenv('REDIS_URL','redis://localhost:6379/0'),decode_responses=True)
        try:
            mongo.admin.command('ping');cache.ping()
        except Exception as exc:
            print('Недоступны MongoDB/Redis. Запустите: docker compose up -d');raise SystemExit(2) from exc
        run_demo(RoomRepository(mongo['hotel_lab13']['rooms']),cache)
    else:
        run_demo(RoomRepository(MemoryCollection()),MemoryRedis())

if __name__=='__main__':main()
