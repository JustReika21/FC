# Образовательная платформа

## Локальный запуск

Для первого запуска скопируйте `.env.dev.example` в `.env.dev` и подготовьте ключи из раздела «Ключи JWT». Для тестов используйте `.env.test.example` и отдельное имя Compose-проекта. Запустите из корня проекта.

```sh
docker compose --env-file .env.dev -f compose.yaml -f compose.dev.yaml up -d --build
```

Шлюз принимает запросы на `http://127.0.0.1:8080`. Каталог доступен по `GET /api/v1/courses`, карточка по `GET /api/v1/courses/{id}`, список уроков по `GET /api/v1/courses/{id}/lessons`. Полный список внешних методов и путей находится в `gateway/Caddyfile`. Клиент получает access-токен через `POST /api/v1/auth/login` и передаёт его в `Authorization: Bearer <token>`. Для refresh и logout браузеру нужна cookie, полученная при входе.

Прямые dev-порты 8001–8005 поддерживают тот же Bearer JWT. На них также доступны внутренние маршруты сервисов, включая выдачу тест-кейсов runner. Используйте dev override в доверенной сети. Runner работает через RabbitMQ.

Для проверки Python-решений на Mac запустите `./scripts/dev-runner.sh` из корня репозитория. Скрипт запускает Microsandbox на хосте и использует Compose-проект `dev`. Если стек уже запущен под другим именем, передайте его через `COMPOSE_PROJECT_NAME`. При обычном запуске dev-стека контейнер runner не читает очередь, поэтому решения ждут запуска нативного worker.

## Фронтенд

В dev-стеке Caddy раздаёт `frontend/dist` на `http://127.0.0.1:8080/` из каталога `./frontend`, подключённого к контейнеру. Соберите фронтенд из корня проекта с Node.js 24 и npm:

```sh
cd frontend
npm ci
npm run build
```

Для автоматической пересборки запустите `npm run build -- --watch` из `frontend/`. После пересборки обновите страницу в браузере. Перезапуск шлюза при изменении фронтенда не требуется.

Проверки из каталога `frontend/` с Node.js 24 и npm:

```sh
npm run lint
npm run test
npm run build
```

## Production на FirstVDS

На FirstVDS работает один Compose-проект. Сайт и API обслуживает Caddy на TCP-портах 80 и 443. Укажите в DNS адрес VPS и разрешите входящий трафик на эти порты. Сайт обращается к API на том же домене, поэтому браузеру не нужен CORS. Управление сервером выполняется отдельно, например по SSH с ключом.

### Образы и окружение

Dockerfile Python-сервисов разделяют общие зависимости, разработку, тесты и production. В production API запускаются с одним процессом Uvicorn. Compose собирает фронтенд и сервисы на VPS из исходников, поэтому клонируйте репозиторий или перенесите весь checkout выбранной версии.

Для нового окружения создайте `.env.prod` из `.env.prod.example` с правами 0600. Задайте доменное имя без схемы. Сгенерируйте отдельные пароли для RabbitMQ и пяти БД командой `openssl rand -hex 32`. Шаблон подставляет пароли в AMQP URL и DSN. Для существующих томов используйте фактические имена баз, пользователей, пароли и имя узла RabbitMQ. Для замены этих значений на существующей установке меняйте сами учётные данные до пересоздания контейнеров.

Compose передаёт переменные только нужным сервисам. Пороги запросов, лимиты входа, регистрации и отправок, размер очереди, квота runner и параметры PostgreSQL находятся в шаблоне. Подбирайте их по замерам. Для другого адреса прокси auth поменяйте `AUTH_INGRESS_SUBNET` и `AUTH_PROXY_IPV4` вместе.

Caddy ограничивает частоту запросов за скользящую минуту. По умолчанию для входа разрешено 10 запросов на IP и 40 суммарно, для регистрации 5 и 20, для отправки решения 6 и 30. Одна сеть IPv6 /64 использует общий лимит. Caddy берёт IP из соединения и при превышении возвращает JSON с кодом `429` и заголовком `Retry-After`. Настройки действуют в production независимо от числа процессов API.

### Rootless Docker для проверки Python

Для проекта нужен Linux с systemd и cgroup v2. Проверьте поддержку gVisor на ядре и архитектуре VPS. Установите [Docker Engine и Compose](https://docs.docker.com/engine/install/) и [runsc из репозитория gVisor](https://gvisor.dev/docs/user_guide/install/). Подготовьте [rootless Docker](https://docs.docker.com/engine/security/rootless/) под отдельной учётной записью fc-runner с диапазонами `/etc/subuid` и `/etc/subgid`. У этой записи должны быть собственные данные и сокет Docker. Держите её вне группы docker и без sudo. Основной Compose использует системный Docker, а runner подключается к сокету отдельного демона.

На Debian или Ubuntu установите пакет `docker-ce-rootless-extras` из того же репозитория Docker и пакет `uidmap`. Подготовьте каталог сокета и делегирование ресурсов для учётной записи fc-runner:

```sh
fc_runner_uid=$(id -u fc-runner)
sudo install -d -m 0700 -o fc-runner -g "$(id -gn fc-runner)" /var/lib/fc-runner/engine
sudo install -d "/etc/systemd/system/user@$fc_runner_uid.service.d"
sudo tee "/etc/systemd/system/user@$fc_runner_uid.service.d/delegate.conf" >/dev/null <<'CONF'
[Service]
Delegate=cpu cpuset io memory pids
CONF
sudo systemctl daemon-reload
sudo loginctl enable-linger fc-runner
sudo systemctl restart "user@$fc_runner_uid.service"
sudo -u fc-runner -H env XDG_RUNTIME_DIR="/run/user/$fc_runner_uid" \
  DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$fc_runner_uid/bus" bash
```

В этой оболочке выполните установку пользовательского демона. Блоки ниже создают конфигурацию для новой учётной записи. На существующей установке объедините поля со своими настройками.

```bash
dockerd-rootless-setuptool.sh install --force
mkdir -p "$HOME/.config/docker" "$HOME/.config/systemd/user/docker.service.d"
cat > "$HOME/.config/docker/daemon.json" <<'JSON'
{
  "exec-opts": ["native.cgroupdriver=systemd"],
  "runtimes": {
    "runsc": {
      "path": "/usr/bin/runsc",
      "runtimeArgs": ["--platform=systrap", "--gvisor-marker-file=true"]
    }
  }
}
JSON
fc_rootless_exec=$(command -v dockerd-rootless.sh)
cat > "$HOME/.config/systemd/user/docker.service.d/socket.conf" <<UNIT
[Service]
ExecStart=
ExecStart=$fc_rootless_exec --host=unix:///var/lib/fc-runner/engine/docker.sock
UNIT
systemctl --user daemon-reload
systemctl --user enable docker.service
systemctl --user restart docker.service
```

Проверьте фактический путь из `command -v runsc` и при необходимости подставьте его в `daemon.json`. Docker настраивает пространство пользователей, а runsc запускает песочницу на Systrap. Маркер gVisor обязателен для проверки готовности runner.

В той же оболочке проверьте ресурсы rootless-демона и загрузите образ Python из `PYTHON_RUNNER_GVISOR_IMAGE`. Ниже указан digest по умолчанию. При смене digest подставьте то же значение, что в `.env.prod`.

```bash
fc_runner_socket=unix:///var/lib/fc-runner/engine/docker.sock
fc_guest_image=docker.io/library/python@sha256:d712121441a48a45f8452726ccc9fcf7094d8da24ccc2a588bea02fe18d3fb91
docker --host "$fc_runner_socket" info \
  --format '{{.CgroupDriver}} {{.CgroupVersion}} {{json .SecurityOptions}}'
docker --host "$fc_runner_socket" pull "$fc_guest_image"
docker --host "$fc_runner_socket" run --rm --pull=never --runtime=runsc \
  --network=none --cpus=0.5 --memory=256m --memory-swap=256m --pids-limit=64 \
  "$fc_guest_image" python -c "from pathlib import Path; assert Path('/proc/gvisor/kernel_is_gvisor').is_file()"
id -u
id -g
exit
```

В выводе `docker info` должны присутствовать systemd, 2 и rootless. Укажите полученные UID и GID в `RUNNER_DOCKER_UID` и `RUNNER_DOCKER_GID`. Права на каталог сокета остаются 0700 для fc-runner. Compose монтирует каталог только для чтения. Runner подключается к сокету от того же UID/GID. Системный сокет Docker и файлы платформы доступны только соответствующим учётным записям. VPS обслуживает одну Python-проверку одновременно. При недоступной песочнице новые отправки получают временную ошибку.

### Запуск и проверка

Подготовьте production-ключи JWT по инструкции ниже. Перед запуском на VPS проверьте, что в каталоге `RUNNER_DOCKER_SOCKET_DIR` существует сокет `docker.sock` отдельного демона. Если каталога нет, Compose остановится с ошибкой `bind source path does not exist` после сборки образов.

При обновлении старого стека проверьте владельца данных Caddy и каталога обложек. Новые production-образы выполняют запись от uid/gid 10001. Если существующие данные принадлежат прежнему пользователю, сохраните копию и смените владельца этих двух томов в период обслуживания.

Из корня проекта соберите образы и запустите стек одной командой. Для существующей установки подставьте прежнее имя проекта вместо `prod`, чтобы использовать её именованные тома.

```sh
docker compose -p prod --env-file .env.prod -f compose.yaml -f compose.prod.yaml up --build
```

Команда выводит логи в терминал. Для фонового запуска используйте `up -d --build`.

Убедитесь, что HTTPS отвечает на вашем домене. Проверьте каталог, вход, обновление сессии, урок и два решения с ожидаемыми вердиктами `accepted` и `wrong_answer`. Затем отправьте несколько решений подряд и сравните задержку API в простое и во время проверки. Следите за памятью, перезапусками, очередью и свободным местом по `docker stats`, `docker compose ps`, `free -h` и `df -h`. Перед открытием сайта проверьте восстановление после потери worker в контролируемый период.

При запуске контейнеров постоянных сервисов применяется `restart: always`. PostgreSQL проверяет готовность по TCP, после чего приложения применяют миграции. Сохраните именованные тома с PostgreSQL, RabbitMQ, состоянием TLS и обложками между развёртываниями.

### Локальная проверка production на Mac

На Mac с Docker Desktop можно проверить сборку, сайт и API, пропустив запуск production-runner. Используйте отдельное имя проекта и домен `localhost`.

```sh
API_DOMAIN=localhost docker compose -p prod-local --env-file .env.prod -f compose.yaml -f compose.prod.yaml up --build --scale python-runner=0
```

Сайт откроется на `https://localhost` с локальным сертификатом Caddy. Отправки решений вернут `503`. Для проверки решений на Mac используйте dev-стек и `./scripts/dev-runner.sh`.

### Обновление и откат

Перед обновлением остановите приём записей, дождитесь обработки очереди и сохраните дамп каждой из пяти БД через `pg_dump` от её владельца. Скопируйте тома с обложками и данными TLS. Сохраните конфигурацию окружения и ключи в защищённом месте вне VPS.

Для обновления перейдите на нужную версию исходников и повторите команду запуска с `--build`. Для отката верните прежнюю версию исходников и конфигурацию и запустите ту же команду. Проверьте совместимость схем с предыдущим приложением. Если релиз применил несовместимую миграцию, восстановите согласованный набор резервных копий в период обслуживания.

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

На Linux для production назначьте группе 10001 право чтения закрытого ключа. Открытый ключ должен быть читаем сервисами. При смене пары ключей повторите эти команды для нового каталога перед пересозданием контейнеров.

```sh
sudo chgrp 10001 jwt/prod/jwt-private.pem
chmod 0440 jwt/prod/jwt-private.pem
chmod 0644 jwt/prod/jwt-public.pem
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

Создайте новую пару, укажите её каталог в `JWT_KEYS_DIR` и пересоздайте `auth`, `course`, `lesson`, `submission` и `profile`. После замены пары нужно войти заново.
