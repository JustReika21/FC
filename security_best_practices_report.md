# Аудит безопасности Python runner

Python-код запускается в отдельной microVM под непривилегированным пользователем. В проверенном гостевом образе нет allowlist импортов. Перед публичной нагрузкой приоритетны проверка границы gateway и брокера, ограничения на приём заданий и проверка конфигурации выделенного Linux-хоста.

Аудит охватывает приём решения, доставку в runner, подготовку тестов, исполнение, вычисление вердикта и очистку VM. Гостевая среда проверена на Mac M1 с Microsandbox 0.7.16. Конфигурация production gateway, права реального production-брокера и запуск на Linux/KVM не проверены.

## Высокий приоритет

### 1. Защита скрытых тестов и идентификации зависит от gateway

Маршрут выдачи тестов доступен внутри сети без проверки вызывающего. Он возвращает входы и ожидаемые выходы, а выборка использует только `lesson_content_id`. `include_in_schema=False` скрывает маршрут из OpenAPI. `submission` доверяет заголовкам `X-User-ID` и `X-User-Role`. Это соответствует заявленной модели закрытого backend, если gateway всегда переписывает эти заголовки после аутентификации, исключает маршрут из публичной маршрутизации и недоступен обходной доступ к backend. Проверить это по правилам реального gateway, а также добавить проверку принадлежности задания указанному уроку. [Маршрут](services/lesson/src/lesson/api/lesson_test_case.py#L106) · [Выборка тестов](services/lesson/src/lesson/services/lesson_test_case_service.py#L123) · [Идентификация](services/submission/src/submission/dependencies.py#L53)

### 2. До VM можно исчерпать ресурсы API, брокера и worker

API принимает код без верхней границы длины и сохраняет его до публикации. Runner загружает ответ lesson целиком и лишь затем проверяет лимиты. Локальный lock ограничивает число VM одной, а fetch тестов и накопление сообщений перед lock этим лимитом не ограничены. У канала нет явного prefetch. Ограничить тело на gateway, размер исходника на входе API в байтах, скорость и число ожидающих заданий на пользователя. Вернуть ограниченный prefetch или другой конечный лимит доставок. Ограничить размер ответа lesson до загрузки всей выдачи. Отклонять языки без обработчика до создания записи. [Схема API](services/submission/src/submission/schemas/schemas.py#L12) · [Публикация](services/submission/src/submission/services/submission_service.py#L33) · [Загрузка тестов](services/python_runner/src/python_runner/clients/lesson_client.py#L13) · [Канал RabbitMQ](services/python_runner/src/python_runner/rabbitmq/rabbitmq_connect.py#L25) · [Лимиты runner](services/python_runner/src/python_runner/execution/code_runner.py#L65)

### 3. RabbitMQ относится к доверенной границе вердикта

Runner отправляет готовый результат в `runner.events`, который потребляет `submission`. Приложение доверяет этому каналу для обновления записи. Репозиторий не подтверждает реальные ACL брокера. Проверить отдельные учётные записи на сервис и разделить права публикации заданий, чтения очереди и публикации результатов. Для production проверить, что управление брокером и гостевые VM не имеют доступа к этим правам. [Exchange runner](services/python_runner/src/python_runner/rabbitmq/rabbitmq_connect.py#L37) · [Обновление результата](services/submission/src/submission/rabbitmq/event_service.py#L17)

### 4. Хост и гостевой supervisor требуют раздельной защиты

Базовый Compose передаёт `/dev/kvm` контейнеру без отдельного пользователя в Dockerfile. Внутри гостя доверенный supervisor запускается от root для получения `wait4`, а решение работает от `nobody`. Для публичного сервиса использовать выделенный Linux-хост, непривилегированного пользователя runner с доступом к KVM, ограничения ресурсов хоста и автоматическое обновление runtime, гостевого образа и ядра. Проверить у production-процесса отдельный каталог состояния, изоляцию от БД и ограничение исходящей сети. `--reload` оставить в dev, а production запускать без него. Образ гостя закреплён digest, SDK закреплён в зависимостях. Публичные advisories Microsandbox проверены как источник для мониторинга, полный аудит зависимостей не выполнялся. [Compose](compose.yaml#L49) · [Dockerfile](services/python_runner/Dockerfile) · [Unit systemd](services/python_runner/deploy/python-runner.service) · [Supervisor](services/python_runner/src/python_runner/execution/microsandbox_backend.py#L28) · [Advisories Microsandbox](https://github.com/superradcompany/microsandbox/security)

## Средний приоритет

### 5. Разрешённые импорты не ограничены приложением

Код компилируется и исполняется обычным CPython. `-I` меняет правила поиска модулей и обработки окружения Python. В текущем образе успешно импортируются `math`, `collections`, `itertools`, `functools`, `heapq`, `bisect`, `re`, `statistics`, а также `os`, `sys`, `socket`, `subprocess`, `ctypes`, `multiprocessing`, `resource`, `pathlib`, `urllib.request` и `pip`. Из установленных Python-дистрибутивов обнаружен `pip`. `numpy` и `requests` отсутствуют. Если задача требует разрешать лишь алгоритмические библиотеки, ввести отдельную политику совместимости и минимальный образ. Для ограничения операций использовать границу VM и ограничения ОС. Запрет имён импортов сам по себе не ограничивает системные вызовы. [Исполнение](services/python_runner/src/python_runner/execution/microsandbox_backend.py#L106) · [Флаг Python -I](https://docs.python.org/3/using/cmdline.html#cmdoption-I)

### 6. Тесты одного решения делят файловую систему

У каждого теста свой Python-процесс, а VM и её 32 МиБ writable-слой общие на весь submission. Состояние в доступных на запись гостевых файлах может влиять на следующий тест. Это вопрос корректности сравнения решений. При требовании независимых тестов нужна отдельная файловая изоляция на тест или восстановление чистого гостевого состояния. [Жизненный цикл VM](services/python_runner/src/python_runner/execution/code_runner.py#L69) · [Writable-слой](services/python_runner/src/python_runner/execution/microsandbox_backend.py#L60)

### 7. Измерение ресурсов зависит от протокола stdout/stderr

Ожидаемые ответы остаются в runner, а метрики процесса берутся из `wait4` после завершения дочернего процесса. В текущей реализации бинарный отчёт доверенного supervisor идёт в том же stderr после пользовательского вывода. Парсер полагается на успешное завершение supervisor и последние 12 байт stderr. Для дальнейшего усиления выделить отдельный канал для метрик или явно отделить потоки на стороне доверенного supervisor. Проверять точную границу общего лимита вывода и поведение при обрыве потока. [Формат метрик и парсер](services/python_runner/src/python_runner/execution/microsandbox_backend.py#L112)

## Что подтвердилось в microVM на M1

- Пользовательская программа работает от UID/GID 65534, без дополнительных групп и эффективных capabilities. В `/proc/self/status` видны `NoNewPrivs=1` и `Seccomp=0` для гостевого Python. Последнее относится к процессу внутри VM. Профиль `restricted` включает дополнительные ограничения гостя. [Настройки гостя](services/python_runner/src/python_runner/execution/microsandbox_backend.py#L28) · [Профиль restricted](https://github.com/superradcompany/microsandbox/blob/main/docs/sandboxes/volumes.mdx)
- Подтверждены `RLIMIT_NPROC=1`, `RLIMIT_NOFILE=64` и `RLIMIT_CPU=30` секунд. Программные лимиты по умолчанию составляют 2 секунды на тест, 60 секунд на проверку и 64 КиБ суммарного вывода на тест. Ресурсы VM ограничены 1 vCPU, 256 МиБ RAM и 32 МиБ writable-слоем. [Настройки](services/python_runner/src/python_runner/settings.py#L11) · [Ограничения процесса](services/python_runner/src/python_runner/execution/microsandbox_backend.py#L118)
- Конфигурация запрещает гостевой трафик, отключает nested virtualization и не передаёт VM произвольные bind-mounts и секреты. Тесты проверяют недоступность контрольного файла хоста, отсутствие гостевого состояния между решениями, одну неуспешную сетевую попытку, таймаут, превышение вывода и удаление VM при отмене. Одна сетевая проба не подтверждает все сценарии фильтрации. [Конфигурация](services/python_runner/src/python_runner/execution/microsandbox_backend.py#L66) · [Тесты](services/python_runner/tests/integration/test_microsandbox.py)
