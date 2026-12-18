"""HTTP-клиент практики №10 (использует requests)."""
import json
import requests
BASE='http://127.0.0.1:8010'


def main():
    while True:
        print('1 Список, 2 По ID, 3 Добавить, 4 PUT, 5 PATCH, 6 Удалить, 7 Фильтр, 8 Сортировка, 9 По приоритету, 0 Выход')
        choice=input('Выбор: ').strip()
        if choice=='0':break
        try:
            if choice=='1':r=requests.get(BASE+'/tasks',timeout=5)
            elif choice=='2':r=requests.get(BASE+'/tasks/'+input('ID: '),timeout=5)
            elif choice=='3':r=requests.post(BASE+'/tasks',json={'id':int(input('ID: ')),'title':input('Название: '),'priority':int(input('Приоритет: ')),'status':'new','assignee':input('Исполнитель: ')},timeout=5)
            elif choice=='4':
                task_id=input('ID: ')
                r=requests.put(BASE+'/tasks/'+task_id,json={'id':int(task_id),'title':input('Название: '),'priority':int(input('Приоритет: ')),'status':'new','assignee':input('Исполнитель: ')},timeout=5)
            elif choice=='5':r=requests.patch(BASE+'/tasks/'+input('ID: '),json={'status':input('Статус: ')},timeout=5)
            elif choice=='6':r=requests.delete(BASE+'/tasks/'+input('ID: '),timeout=5)
            elif choice=='7':r=requests.get(BASE+'/tasks',params={'status':input('Статус: ')},timeout=5)
            elif choice=='8':r=requests.get(BASE+'/tasks',params={'sort':'priority','desc':'true'},timeout=5)
            elif choice=='9':r=requests.get(BASE+'/tasks/by-priority/'+input('Приоритет: '),timeout=5)
            else:continue
            print(r.status_code, json.dumps(r.json(),ensure_ascii=False,indent=2) if r.content else 'Операция выполнена')
        except (requests.RequestException, ValueError) as exc:print('Ошибка:',exc)

if __name__=='__main__':main()
