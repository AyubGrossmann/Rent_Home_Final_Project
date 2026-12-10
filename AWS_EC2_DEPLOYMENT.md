# Развёртывание Rent Home на AWS EC2

Это инструкция для самостоятельного развёртывания. Для выполнения нужен собственный AWS аккаунт.

## Подготовка EC2

1. Откройте AWS Console → EC2 → Launch instance.
2. Выберите Ubuntu Server LTS.
3. Выберите подходящий тип инстанса и диск с учётом бюджета.
4. Создайте или выберите SSH key pair.
5. В Security Group:
   - SSH TCP 22 — только ваш IP;
   - HTTP TCP 80 — при настройке сайта;
   - HTTPS TCP 443 — при настройке TLS.
   - Не открывайте TCP 8000 и MySQL TCP 3306 в Security Group.
6. Порты приложения 8000 и MySQL 3307 привязаны к localhost на EC2; внешний доступ должен идти через Nginx по 80/443. Не открывайте MySQL порт 3306 для всего интернета.

## Установка Docker

Подключитесь по SSH к серверу и следуйте актуальной официальной инструкции Docker для Ubuntu:
https://docs.docker.com/engine/install/ubuntu/

Установите Docker Compose Plugin согласно этой же инструкции.

## Загрузка проекта

Загрузите архив/репозиторий на сервер, распакуйте его и перейдите в папку проекта.

Создайте `.env` из `.env.example` (если `.env` уже существует, не перезаписывайте его автоматически). Для сервера установите:
- `DEBUG=False`
- `ALLOWED_HOSTS` — доменное имя или публичный DNS EC2
- `MYSQL_PASSWORD` и `MYSQL_ROOT_PASSWORD` — разные длинные уникальные пароли
- длинный уникальный `SECRET_KEY`
- уникальные пароли MySQL

Не отправляйте `.env` в GitHub.

Запуск:

```bash
docker compose up --build -d
docker compose ps
docker compose logs -f web
```

Создание администратора:

```bash
docker compose exec web python manage.py createsuperuser
```

## Настройка Nginx (пример)

После запуска Docker установите Nginx на EC2. В конфигурации сайта используйте:

```nginx
server {
    listen 80;
    server_name YOUR_DOMAIN_OR_EC2_DNS;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Замените `YOUR_DOMAIN_OR_EC2_DNS` на реальное доменное имя или публичный DNS EC2, затем проверьте конфигурацию Nginx. Для HTTPS подключите сертификат.

## Перед публичным запуском

- Настройте Nginx как reverse proxy.
- Подключите HTTPS сертификат.
- Настройте регулярные резервные копии базы данных.
- Ограничьте доступ к SSH и обновляйте систему.
- Настройте мониторинг логов и доступности.
- Рассмотрите AWS RDS для управляемой базы MySQL.

Пока эти действия не выполнены в вашем AWS аккаунте, нельзя говорить, что приложение уже развёрнуто на AWS.
