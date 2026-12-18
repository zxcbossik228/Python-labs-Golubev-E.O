"""Интерактивный TCP-клиент для практики №9."""
import json
import socket


def send(request: dict) -> dict:
    with socket.create_connection(('127.0.0.1', 9095), timeout=5) as conn:
        conn.settimeout(10)
        with conn.makefile('rwb') as stream:
            stream.write((json.dumps(request, ensure_ascii=False) + '\n').encode('utf-8'))
            stream.flush()
            return json.loads(stream.readline())


def main() -> None:
    options = {'1': 'LIST', '2': 'GET', '3': 'CREATE', '4': 'UPDATE', '5': 'DELETE', '6': 'FILTER_BY_PRIORITY'}
    while True:
        print('\n1 Список | 2 По ID | 3 Добавить | 4 Изменить | 5 Удалить | 6 По приоритету | 0 Выход')
        command = input('Действие: ').strip()
        if command == '0':
            break
        if command not in options:
            print('Нет такого пункта')
            continue
        request = {'command': options[command]}
        try:
            if command in ('2', '4', '5'):
                request['id'] = int(input('ID: '))
            if command == '3':
                request['data'] = {'id': int(input('ID: ')), 'title': input('Название: '), 'priority': int(input('Приоритет 1–5: ')), 'status': input('Статус new/in_progress/done: '), 'assignee': input('Исполнитель: ')}
            if command == '4':
                request['data'] = {'status': input('Новый статус: ')}
            if command == '6':
                request['priority'] = int(input('Приоритет 1–5: '))
            print(json.dumps(send(request), ensure_ascii=False, indent=2))
        except (ValueError, OSError, json.JSONDecodeError) as error:
            print('Ошибка:', error)


if __name__ == '__main__':
    main()
