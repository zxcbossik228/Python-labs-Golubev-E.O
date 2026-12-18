"""API Gateway: REST-маршрутизация, retry и Circuit Breaker."""
import os
import httpx
from fastapi import FastAPI,HTTPException,Request,Response
from .shared import CircuitBreaker,CircuitOpen,retry_request

app=FastAPI(title='Restaurant Gateway')
URLS={'menu':os.getenv('MENU_URL','http://127.0.0.1:8111'),
      'orders':os.getenv('ORDERS_URL','http://127.0.0.1:8112'),
      'delivery':os.getenv('DELIVERY_URL','http://127.0.0.1:8113')}
BREAKERS={name:CircuitBreaker() for name in URLS}

@app.get('/health')
def health():return {'status':'ok','gateway':True}

@app.api_route('/{service}/{rest:path}',methods=['GET','POST','PUT','PATCH','DELETE'])
async def proxy(service:str,rest:str,request:Request):
 if service not in URLS:raise HTTPException(404,'Неизвестный сервис')
 prefix={'menu':'/dishes','orders':'/orders','delivery':'/deliveries'}[service]
 path=prefix+('/'+rest if rest else '')
 data=await request.body()
 try:
  with httpx.Client(timeout=4) as client:
   def call():
    # Retry-семантика только для безопасных GET (чтобы не создать двойной заказ).
    if request.method=='GET':return retry_request('GET',URLS[service]+path)
    return client.request(request.method,URLS[service]+path,content=data,headers={'content-type':request.headers.get('content-type','application/json')})
   res=BREAKERS[service].call(call)
  return Response(content=res.content,status_code=res.status_code,media_type=res.headers.get('content-type','application/json'))
 except CircuitOpen as exc:raise HTTPException(503,str(exc)) from exc
 except (httpx.RequestError,httpx.HTTPStatusError) as exc:raise HTTPException(503,'Микросервис временно недоступен') from exc
