# Rent Home — финальный проект Python Advanced

Учебный Backend API для аренды жилья на Django REST Framework.

Проект сделан в стиле начинающего Python-разработчика: понятные имена переменных,
небольшие функции и разделение кода по приложениям.

## Реализованные функции

1. Регистрация пользователя по email и паролю.
2. Вход по email и паролю через JWT (access/refresh token).
3. Роли реализованы через Django Groups: `Tenant` и `Landlord`; пользователь может состоять в обеих группах.
4. Создание, просмотр, изменение и удаление объявлений.
5. Управление доступностью объявления через `is_active`.
6. Мягкое удаление объявлений через `is_deleted` и восстановление владельцем.
7. Поиск по заголовку и описанию.
8. Фильтры по городу, району, цене, диапазону комнат и типу жилья.
9. Сортировка по цене, дате, просмотрам, количеству отзывов и рейтингу.
10. Создание и просмотр бронирований.
11. Проверка дат и пересечения бронирований.
12. Подтверждение, отклонение и отмена бронирований.
13. Автоматическое завершение истёкших бронирований через административный API.
14. Отзывы от арендаторов после завершённого бронирования; один отзыв на бронирование.
15. История поиска и просмотров для авторизованного пользователя.
16. Популярные поисковые запросы и объявления.
17. Django Admin, Docker Compose, MySQL и инструкция по AWS EC2.

## 1. Запуск через Docker

Нужен установленный Docker Desktop.

1. Распакуйте архив.
2. Скопируйте `.env.example` и назовите копию `.env`.
3. Замените `SECRET_KEY`, `MYSQL_PASSWORD` и `MYSQL_ROOT_PASSWORD` на свои значения.
4. Запустите Docker Desktop.
5. В терминале из папки проекта выполните:

```bash
docker compose up --build
```

При первом старте контейнер применяет готовые миграции к MySQL, собирает статические файлы и запускает сервер. Миграции уже включены в ZIP-архив.

API: http://127.0.0.1:8000/api/  
Админ-панель: http://127.0.0.1:8000/admin/

Создать администратора:

```bash
docker compose exec web python manage.py createsuperuser
```

Остановить:

```bash
docker compose down
```

Остановить и удалить данные MySQL (ОСТОРОЖНО, база будет удалена):

```bash
docker compose down -v
```

## 2. Локальный запуск с SQLite для учебной проверки

1. Установите Python 3.12.
2. Создайте виртуальное окружение.
3. Установите пакеты:

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

4. В `.env` установите `USE_SQLITE=True` и `DEBUG=True`.
5. Выполните:

```bash
python manage.py migrate
python manage.py runserver
```

Для локального SQLite `mysqlclient` не используется, но остаётся в списке зависимостей для Docker/MySQL. Если установка `mysqlclient` в Windows не проходит, можно временно удалить эту строку из `requirements.txt` для локального SQLite запуска.

## 3. Проверка

В проект уже включены начальные миграции для всех пяти приложений. Если вы измените модели в будущем, создайте новые миграции командой `python manage.py makemigrations`, затем примените их через `python manage.py migrate`.

```bash
python manage.py check
python manage.py test
```

В Docker:

```bash
docker compose exec web python manage.py check
docker compose exec web python manage.py test
```

## Миграция ролей на Django Groups

В проекте роли хранятся не в поле `role`, а в стандартных группах Django:
`Tenant` и `Landlord`. Миграция `0002_groups_for_user_roles` создаёт эти группы,
переносит существующих пользователей в соответствующую группу по старому значению
поля `role`, а затем удаляет поле. Пользователи и их пароли сохраняются.

После обновления проекта выполните обычные миграции:

```powershell
docker compose exec web python manage.py migrate
```

Не удаляйте Docker volume базы данных и не запускайте `docker compose down -v`.

## 4. API

### Регистрация и вход

| Метод | URL | Описание |
|---|---|---|
| POST | `/api/auth/register/` | Регистрация |
| POST | `/api/auth/login/` | Войти по email и паролю, получить JWT |
| POST | `/api/auth/logout/` | Выйти: добавить refresh-токен в чёрный список |
| POST | `/api/auth/refresh/` | Обновить access-токен |

Пример регистрации:

```json
{
  "email": "student@example.com",
  "password": "StrongStudentPass123!",
  "groups": ["Tenant", "Landlord"]
}
```

Для входа отправьте email и пароль в `/api/auth/login/`. По умолчанию при регистрации назначается группа `Tenant`, если поле `groups` не передано. Для выхода отправьте refresh-токен в `/api/auth/logout/`; для обновления access-токена используйте `/api/auth/refresh/`.

Для защищённых маршрутов передавайте заголовок:

```text
Authorization: Bearer YOUR_ACCESS_TOKEN
```

### Объявления

| Метод | URL | Описание |
|---|---|---|
| GET | `/api/listings/` | Список объявлений |
| POST | `/api/listings/` | Создать объявление (landlord) |
| GET | `/api/listings/1/` | Детали объявления |
| PATCH | `/api/listings/1/` | Изменить своё объявление |
| DELETE | `/api/listings/1/` | Мягко удалить своё объявление (Soft Delete) |
| POST | `/api/listings/1/restore/` | Восстановить своё объявление |
| GET | `/api/listings/popular/` | Популярные объявления |
| GET | `/api/listings/1/` | Просмотр деталей; просмотр записывается автоматически |

Пример фильтрации:

```text
/api/listings/?city=Leipzig&min_price=400&max_price=1200&min_rooms=2&max_rooms=4&property_type=apartment
```

Поиск:

```text
/api/listings/?search=центр
```

Сортировка:

```text
/api/listings/?ordering=price
/api/listings/?ordering=-created_at
/api/listings/?ordering=-views_count
```

### Бронирования

| Метод | URL | Описание |
|---|---|---|
| GET | `/api/reservations/` | Мои бронирования и заявки на мои объявления |
| POST | `/api/reservations/` | Создать бронирование (tenant) |
| POST | `/api/reservations/1/change-status/` | Подтвердить или отклонить (landlord-владелец) |
| POST | `/api/reservations/1/cancel/` | Отменить (арендатор) |
| POST | `/api/reservations/update-finished/` | Завершить истёкшие (администратор) |

Создание:

```json
{
  "listing": 1,
  "start_date": "2027-03-10",
  "end_date": "2027-03-15"
}
```

Подтверждение или отклонение:

```json
{
  "status": "confirmed"
}
```

Возможные статусы: `pending`, `confirmed`, `rejected`, `cancelled`, `completed`.

По умолчанию отмена доступна до дня заезда. Параметр `CANCELLATION_LIMIT_DAYS` в `.env` позволяет установить срок заранее, например `2` — отмена не позднее чем за два дня до заезда.

### Отзывы

| Метод | URL | Описание |
|---|---|---|
| GET | `/api/reviews/?listing=1` | Отзывы конкретного объявления |
| POST | `/api/reviews/` | Оставить отзыв после завершённого бронирования |

Пример:

```json
{
  "reservation": 1,
  "rating": 5,
  "comment": "Чистая квартира, всё понравилось."
}
```

### История

| Метод | URL | Описание |
|---|---|---|
| GET | `/api/history/searches/` | Моя история поиска |
| GET | `/api/history/views/` | Моя история просмотров |
| GET | `/api/history/popular-searches/` | Популярные запросы |

## 5. Структура проекта

```text
Rent_Home_Final_Project/
├── apps/
│   ├── accounts/       # Пользователи и регистрация
│   ├── listings/       # Объявления, фильтры, просмотры
│   ├── reservations/   # Бронирования
│   ├── reviews/        # Отзывы и рейтинги
│   └── history/        # История поиска и просмотров
├── config/             # Настройки Django и URL
├── docker/             # Скрипт запуска контейнера
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── manage.py
```

В приложениях бизнес-логика находится в `services`, доступ к данным — в `repositories`,
API-представления — в `views`, сериализаторы — в `serializers`.

## 6. Развёртывание на AWS EC2

AWS требует личного аккаунта и платных/бесплатных ресурсов в зависимости от тарифа.
Архив содержит инструкцию, но не может создать ресурсы в вашем AWS аккаунте.

Краткий порядок:

1. Создайте EC2 instance с Ubuntu LTS.
2. В Security Group разрешите SSH (22) только со своего IP и HTTP/HTTPS (80/443).
3. Подключитесь по SSH и установите Docker Engine и Docker Compose Plugin по официальной инструкции Docker.
4. Загрузите проект на сервер через Git.
5. Создайте `.env` с production значениями: `DEBUG=False`, сильный `SECRET_KEY`, безопасные пароли и публичный адрес в `ALLOWED_HOSTS`.
6. Выполните `docker compose up --build -d`.
7. Настройте домен, HTTPS reverse proxy (например, Nginx + Let's Encrypt), резервное копирование MySQL и firewall.
8. Не открывайте порт MySQL в интернет.

Перед реальным публичным использованием нужно дополнительно настроить production-секреты,
HTTPS, резервные копии, мониторинг и безопасное хранение базы данных.

## 7. Ограничения учебной версии

- Интерфейс пользователя (frontend) не входит в задание: это Backend API.
- Автоматическая обработка выполняется сервисом `scheduler` в Docker Compose каждые 5 минут: просроченные PENDING-заявки отменяются, а бронирования завершаются на следующий день после даты выезда. Команда: `python manage.py process_reservations`.
- В Docker entrypoint миграции создаются при старте. Для командной production-разработки рекомендуется создавать миграции локально и хранить их в Git.


## Мягкое удаление (Soft Delete)

Удаление объявления не стирает строку из MySQL. Вместо этого поле `is_deleted`
становится `True`, а `is_active` — `False`. Обычные пользователи больше не видят
такое объявление в списках и поиске. Владелец может найти своё удалённое объявление
и восстановить его запросом `POST /api/listings/<id>/restore/`.
При восстановлении `is_deleted=False` и `deleted_at=NULL`. Значение `is_active` не меняется: мягкое удаление и временная деактивация — разные операции. Таким образом, `is_deleted` отвечает за удаление из публичной выдачи, а `is_active` — за доступность объявления.

История бронирований и отзывы остаются связанными с объявлением. Обычные списки, поиск, просмотр деталей и бронирование исключают удалённые объявления. Восстановить объявление может только его владелец. Удаление через Django Admin также выполняется мягко.
## Автоматическая обработка бронирований

В Docker Compose предусмотрен отдельный сервис `scheduler`. Каждые 5 минут он запускает команду `python manage.py process_reservations`, которая отменяет PENDING-заявки старше 24 часов и переводит подтверждённые бронирования в COMPLETED на следующий день после даты выезда. Для локального запуска команду можно выполнить вручную.

Пересекающиеся ожидающие заявки допускаются максимум в количестве 3 на одно объявление и временной интервал. После подтверждения одной заявки остальные пересекающиеся PENDING-заявки отменяются. Повторные просмотры одного объявления от одного посетителя не увеличивают счётчик повторно; отдельного публичного `POST /listings/<id>/view/` больше нет.

Правила можно настроить через `.env`: `PENDING_RESERVATION_TTL_HOURS`, `MAX_OVERLAPPING_PENDING_RESERVATIONS`, `MAX_BOOKING_ADVANCE_DAYS`, `MAX_STAY_DAYS`, `REVIEW_SUBMISSION_WINDOW_DAYS`.
