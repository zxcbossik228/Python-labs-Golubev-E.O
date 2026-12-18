# Практическая №16, вариант 5 — Отель (Django)
Установка: `pip install -r requirements.txt`.
В папке проекта: `python manage.py makemigrations rooms && python manage.py migrate`.
Создание 20 номеров: `python manage.py seed_demo`.
Администратор: `python manage.py createsuperuser`.
Запуск: `python main.py` или `python manage.py runserver 8016`.
Админка: http://127.0.0.1:8016/admin/; список номеров: http://127.0.0.1:8016/.
Без Django можно проверить логику пересечения периодов: `python main.py --demo`.
Бронирование, отмена, поиск свободных номеров по датам, категории, связи RoomType/Room/Guest/Booking/Amenity, Many-to-Many, Forms, CSRF, админка, SQLite, шаблоны, пагинация.
