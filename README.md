# Образовательная платформа

## Локальный запуск

Из корня проекта с настроенным `.env.dev` и ключами из раздела «Ключи JWT»:

```sh
docker compose --env-file .env.dev -f compose.yaml -f compose.dev.yaml up -d --build
```

Шлюз принимает запросы на `http://127.0.0.1:8080`. Каталог доступен по `GET /api/v1/courses`, карточка по `GET /api/v1/courses/{id}`, список уроков по `GET /api/v1/courses/{id}/lessons`. Полный список внешних методов и путей находится в `gateway/Caddyfile`. Клиент получает access-токен через `POST /api/v1/auth/login` и передаёт его в `Authorization: Bearer <token>`. Для refresh и logout браузеру нужна cookie, полученная при входе.

Прямые dev-порты 8001–8004 поддерживают тот же Bearer JWT. На них также доступны внутренние маршруты сервисов, включая выдачу тест-кейсов runner. Используйте dev override в доверенной сети. Runner работает через RabbitMQ.

Для проверки Python-решений на Mac запустите `./scripts/dev-runner.sh` из корня репозитория. Скрипт запускает Microsandbox на хосте и использует Compose-проект `dev`. Если стек уже запущен под другим именем, передайте его через `COMPOSE_PROJECT_NAME`. При обычном запуске dev-стека контейнер runner не читает очередь, поэтому решения ждут запуска нативного worker.

## Фронтенд

После запуска dev-стека откройте каталог на `http://127.0.0.1:8080/`. Caddy раздаёт сборку React и проксирует запросы к `/api/v1`. Карточка курса и список уроков доступны гостям. После входа имя в меню восстанавливается при обновлении страницы через refresh-cookie.

Для разработки с горячей перезагрузкой оставьте dev-стек запущенным и выполните из корня проекта с Node.js 24 и npm:

```sh
cd frontend
npm ci
npm run dev
```

Откройте адрес, напечатанный Vite (по умолчанию `http://127.0.0.1:5173`). Vite передаёт запросы `/api` локальному Caddy. Проверки из каталога `frontend/`:

```sh
npm run lint
npm run test
npm run build
```

Чтобы обновить сборку на порту 8080, выполните из корня проекта `docker compose --env-file .env.dev -f compose.yaml -f compose.dev.yaml up -d --build gateway`. Используйте то же имя Compose-проекта, с которым запущен dev-стек.

## Production на одном доверенном Compose-хосте

Подготовьте отдельный файл окружения с правами доступа только у оператора. Помимо переменных `*_DB_ADMIN_NAME`, `*_DB_ADMIN_USER`, `*_DB_ADMIN_PASSWORD` и `*_DB_ADMIN_URL` для каждой из четырёх БД, задайте:

| Переменная | Значение |
| --- | --- |
| `API_DOMAIN` | Публичное DNS-имя API с записью на этот хост. Для выпуска TLS-сертификата обеспечьте входящий доступ к 80 и 443 и исходящий доступ к центру сертификации. |
| `RABBITMQ_USER`, `RABBITMQ_PASSWORD`, `RABBITMQ_URL` | Учётные данные брокера и соответствующий AMQP URL внутри сети Compose. Для существующего тома используйте уже настроенную учётную запись. |

```sh
docker compose --env-file .env.prod -f compose.yaml -f compose.prod.yaml config --quiet
docker compose --env-file .env.prod -f compose.yaml -f compose.prod.yaml up -d --build
```

Prod-конфигурация публикует только TCP 80/443 шлюза. Caddy хранит состояние HTTPS в томе `caddy-data`. Сохраняйте этот том между развёртываниями. Refresh-cookie имеет флаги `Secure`, `HttpOnly`, `SameSite=Lax` и область `/api/v1/auth`. Параметры выполнения runner требуют Linux-хост с доступным `/dev/kvm`.

## Ключи JWT

Храните пары в `jwt/dev` и `jwt/prod`. Для dev и test задайте `JWT_KEYS_DIR=./jwt/dev` в `.env.dev` и `.env.test`. Для production задайте `JWT_KEYS_DIR=./jwt/prod` в `.env.prod`. Compose передаёт закрытый ключ только в `auth` как секрет. Проверяющие сервисы получают открытый ключ только для чтения.

Из корня проекта выполните этот блок один раз для каждой пары, подставив `jwt/dev` или `jwt/prod` в первую строку:

```sh
key_dir=jwt/dev
(
  set -eu
  umask 077
  mkdir -p "$key_dir"
  test ! -e "$key_dir/jwt-private.pem"
  test ! -e "$key_dir/jwt-public.pem"
  openssl genrsa -out "$key_dir/jwt-private.pem" 3072
  openssl rsa -in "$key_dir/jwt-private.pem" -pubout -out "$key_dir/jwt-public.pem"
)
```

В production идентификатор ключа в токене — `primary`. В dev и test можно задать `JWT_SIGNING_KID` в файле окружения сервиса.

## Как назначить администратора

Сначала зарегистрируйте пользователя через `POST /api/v1/auth/register`. Затем выполните команду в проекте, к которому относится этот пользователь. Для dev-проекта с именем `dev`:

```sh
docker compose -p dev --env-file .env.dev -f compose.yaml -f compose.dev.yaml \
  exec auth python -m auth.grant_admin 'имя-пользователя'
```

Команда применяет роль к существующей учётной записи. После этого войдите заново или обновите access-токен через `POST /api/v1/auth/refresh`, чтобы получить JWT с ролью `admin`.

## Замена пары JWT

Создайте новую пару, укажите её каталог в `JWT_KEYS_DIR` и пересоздайте `auth`, `course`, `lesson` и `submission`. После замены пары нужно войти заново.
