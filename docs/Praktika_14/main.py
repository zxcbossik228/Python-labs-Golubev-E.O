"""Практика №14, вариант 5: FastAPI — гостиничные номера.
Запуск python main.py; автономная демонстрация python main.py --demo.
"""
from __future__ import annotations
import json
from pathlib import Path
import sqlite3
import sys
from threading import RLock
from fastapi import APIRouter, FastAPI, Depends, HTTPException, Query
from pydantic import BaseModel, Field, model_validator

DB=Path(__file__).with_name('hotel14.db')

class RoomInput(BaseModel):
    number:int=Field(gt=0)
    type:str=Field(min_length=2)
    floor:int=Field(ge=0,le=100)
    capacity:int=Field(ge=1,le=20)
    price:float=Field(ge=0)
    available:bool=True
    amenities:list[str]=Field(default_factory=list)

class RoomPatch(BaseModel):
    type:str|None=None
    floor:int|None=Field(default=None,ge=0,le=100)
    capacity:int|None=Field(default=None,ge=1,le=20)
    price:float|None=Field(default=None,ge=0)
    available:bool|None=None
    amenities:list[str]|None=None

class Repository:
    def __init__(self,path=':memory:'):
        self.conn=sqlite3.connect(path,check_same_thread=False)
        self.conn.row_factory=sqlite3.Row
        self.lock=RLock()
        self.conn.execute('CREATE TABLE IF NOT EXISTS rooms(number INTEGER PRIMARY KEY,type TEXT NOT NULL,floor INTEGER,capacity INTEGER,price REAL,available INTEGER,amenities TEXT)')
        self.conn.commit()
    @staticmethod
    def to_dict(row):
        if row is None:return None
        data=dict(row);data['available']=bool(data['available']);data['amenities']=json.loads(data['amenities']);return data
    def get(self,number):
        with self.lock:return self.to_dict(self.conn.execute('SELECT * FROM rooms WHERE number=?',(number,)).fetchone())
    def all(self):
        with self.lock:return [self.to_dict(x) for x in self.conn.execute('SELECT * FROM rooms').fetchall()]
    def add(self,data):
        with self.lock:
            try:
                self.conn.execute('INSERT INTO rooms VALUES(?,?,?,?,?,?,?)',(data['number'],data['type'],data['floor'],data['capacity'],data['price'],int(data['available']),json.dumps(data['amenities'])))
                self.conn.commit()
            except sqlite3.IntegrityError:
                raise HTTPException(409,'Номер уже существует')
            return self.get(data['number'])
    def put(self,number,data):
        with self.lock:
            if self.get(number) is None:raise HTTPException(404,'Номер не найден')
            self.conn.execute('UPDATE rooms SET type=?,floor=?,capacity=?,price=?,available=?,amenities=? WHERE number=?',(data['type'],data['floor'],data['capacity'],data['price'],int(data['available']),json.dumps(data['amenities']),number))
            self.conn.commit()
            return self.get(number)
    def delete(self,number):
        with self.lock:
            if self.get(number) is None:raise HTTPException(404,'Номер не найден')
            self.conn.execute('DELETE FROM rooms WHERE number=?',(number,));self.conn.commit()

class Service:
    def __init__(self,repo):self.repo=repo
    def get(self,number):
        obj=self.repo.get(number)
        if obj is None:raise HTTPException(404,'Номер не найден')
        return obj
    def filtered(self,type=None,min_price=None,max_price=None,skip=0,limit=20):
        results=[x for x in self.repo.all() if (type is None or x['type']==type)
                 and (min_price is None or x['price']>=min_price)
                 and (max_price is None or x['price']<=max_price)]
        return sorted(results,key=lambda x:x['number'])[skip:skip+limit]

repo=Repository(str(DB))
app=FastAPI(title='Отель — номера, вариант 5',version='1.0')
router=APIRouter(prefix='/rooms',tags=['rooms'])

def get_service():return Service(repo)

@app.get('/health')
def health():return {'status':'ok'}

@router.get('')
def list_rooms(type:str|None=None,min_price:float|None=Query(None,ge=0),max_price:float|None=Query(None,ge=0),
              skip:int=Query(0,ge=0),limit:int=Query(20,ge=1,le=100), service:Service=Depends(get_service)):
    return service.filtered(type,min_price,max_price,skip,limit)

@router.get('/available')
def available(service:Service=Depends(get_service)):
    return [x for x in service.repo.all() if x['available']]

@router.get('/{number}')
def get_room(number:int,service:Service=Depends(get_service)):
    return service.get(number)

@router.post('',status_code=201)
def create_room(room:RoomInput,service:Service=Depends(get_service)):
    return service.repo.add(room.model_dump())

@router.put('/{number}')
def put_room(number:int,room:RoomInput,service:Service=Depends(get_service)):
    return service.repo.put(number,{**room.model_dump(),'number':number})

@router.patch('/{number}')
def patch_room(number:int,patch:RoomPatch,service:Service=Depends(get_service)):
    data={**service.get(number),**patch.model_dump(exclude_unset=True)}
    data=RoomInput(**data).model_dump()
    return service.repo.put(number,data)

@router.delete('/{number}',status_code=204)
def delete_room(number:int,service:Service=Depends(get_service)):
    service.repo.delete(number)
    return None

app.include_router(router)


def demo():
    from fastapi.testclient import TestClient
    with TestClient(app) as c:
        # Используем отдельный набор ID, чтобы демонстрацию можно было повторять.
        for number in [901,902]:c.delete(f'/rooms/{number}') if repo.get(number) else None
        for number,type,price in [(901,'standard',2500),(902,'lux',7800)]:
            response=c.post('/rooms',json={'number':number,'type':type,'floor':2,'capacity':2,'price':price,'available':True,'amenities':['wifi','tv']})
            print('POST',number,response.status_code)
        for url in ['/rooms','/rooms?type=lux','/rooms?min_price=3000','/rooms/available']:
            response=c.get(url);print('GET',url,response.status_code,response.json())
        print('PATCH 901:',c.patch('/rooms/901',json={'available':False}).json())
        print('GET /rooms/901:',c.get('/rooms/901').status_code)
        print('DELETE 902:',c.delete('/rooms/902').status_code)
        print('GET deleted:',c.get('/rooms/902').status_code)

if __name__=='__main__':
    if '--demo' in sys.argv:demo()
    else:
        import uvicorn
        uvicorn.run(app,host='127.0.0.1',port=8014)
