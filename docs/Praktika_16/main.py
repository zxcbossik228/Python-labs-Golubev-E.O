"""Практика №16, вариант 5: Django — гостиница.
python main.py --demo: локальная демонстрация логики дат.
python main.py: запуск Django (после установки зависимостей и миграций).
"""
from datetime import date
import subprocess
import sys


def periods_overlap(start1:date,end1:date,start2:date,end2:date)->bool:
    if start1>=end1 or start2>=end2:raise ValueError('Дата выезда должна быть позже даты заезда')
    return start1<end2 and start2<end1


def demo():
    print('Практика 16 — Отель, вариант 5')
    old=(date(2026,12,10),date(2026,12,15))
    cases=[(date(2026,12,12),date(2026,12,17)),(date(2026,12,15),date(2026,12,18)),(date(2026,12,5),date(2026,12,9))]
    for first,last in cases:
        print(f'Новая бронь {first}—{last}; пересечение: {periods_overlap(*old,first,last)}')
    print('Доступные команды: python manage.py migrate; python manage.py seed_demo; python manage.py runserver 8016')

if __name__=='__main__':
    if '--demo' in sys.argv:demo()
    else:
        try:import django
        except ImportError as exc:
            print('Установите Django: pip install -r requirements.txt');raise SystemExit(2) from exc
        subprocess.run([sys.executable,'manage.py','runserver','8016'],check=True)
