# BookTrack

Система учёта домашней библиотеки на Django: каталог книг, локации, история перемещений и QR-коды на карточки книг.

## Что уже реализовано

- Django-проект `booktrack` и приложение `library`.
- Модели `Category`, `Location`, `Book`, `BookMovement`.
- Автоматическая нумерация книг в формате `prefix-0001`.
- QR-код через `post_save`, внутри QR хранится только URL карточки книги.
- История перемещений при создании книги и смене `current_location`.
- Django Admin с `list_display`, `search_fields`, `list_filter`.
- Bootstrap 5 шаблоны: дашборд, каталог, карточка, форма, локации, история, печать QR.
- Docker Compose с PostgreSQL 15 и Gunicorn.
- Начальная миграция с базовыми категориями.

## Локальный запуск без Docker

Нужен Python 3.11.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Для быстрого локального запуска на SQLite добавьте в `.env`:

```bash
DB_ENGINE=sqlite
```

Затем:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## Запуск через Docker

```bash
cp .env.example .env
docker compose up --build
```

После старта:

```bash
docker compose exec web python manage.py createsuperuser
```

## Проверки

```bash
python manage.py check
python manage.py test
```
