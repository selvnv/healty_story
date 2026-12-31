# Health Tracker

Личный дневник физического и ментального состояния: ежедневные записи, история веса, аналитика, экспорт CSV/JSON и AI-отчёты

**Стек:** Vue 3 + TypeScript + Vite, Python + FastAPI + SQLAlchemy + Alembic, PostgreSQL, Nginx, Docker Compose.

## Запуск в локальной среде

Требования: Docker и Docker Compose.

Из корня проекта:

```bash
cp -n .env.local.example .env
```

При первой установке задай в `.env` разные случайные значения `DB_PASSWORD` и `SECRET_KEY` (для генерации можно использовать `openssl rand -hex 32`).

```bash
docker compose -f docker-compose.local.yml up -d --build
```

Открой <http://localhost:10002>. Для обновления local используй ту же команду после обновления файлов проекта.

```mermaid
flowchart TD
    B["Браузер"] -->|"HTTP localhost:10002"| N
    subgraph C["Docker Compose — local"]
        N["nginx:80 + Vue-статика"] -->|"/api/ → app:10002"| A["app — FastAPI"]
        A --> D[("db — PostgreSQL:5432")]
        M["migrate — Alembic"] --> D
        D --- V[("postgres_data")]
    end
```

## Запуск в производственной среде

Требования: Docker, Docker Compose, существующий Nginx с HTTPS.

```mermaid
flowchart TD
    B["Браузер"] -->|"HTTPS :443"| N
    subgraph H["Сервер"]
        N["Внешний Nginx"] --> S["Webroot — Vue-статика"]
        N -->|"/api/ → 127.0.0.1:10002"| A
        subgraph C["Docker Compose — prod"]
            A["app — FastAPI:10002"] --> D[("db — PostgreSQL:5432")]
            M["migrate — Alembic"] --> D
            D --- V[("postgres_data")]
        end
    end
    F["Сборка frontend (Node.js)"] -.->|"dist/"| S
```

### 1. Подготовка

- В каталог приложения доставь `backend/`, `docker-compose.common.yml`, `docker-compose.prod.yml` и шаблон `.env.prod.example`.
- Создай отдельный webroot для статики. Пути произвольные; например, `/srv/health-tracker` и `/var/www/health-tracker`.
- При первой установке выполни `cp -n .env.prod.example .env`, задай независимые `DB_PASSWORD`, `SECRET_KEY` (два вызова `openssl rand -hex 32`) и публичный `APP_PUBLIC_URL=https://tracker.example.com` (свой домен). Ограничь права на `.env` до 0600.
- Настрой HTTPS и перенаправление HTTP на HTTPS. Используй [пример Nginx](nginx/host.prod.conf.example) для размещения в server-блоке: укажи webroot и upstream, проверь `nginx -t`, примени конфигурацию. Nginx должен иметь доступ к webroot и loopback хоста.

### 2. Запуск Backend

Из каталога приложения:

```bash
docker compose -f docker-compose.prod.yml config --quiet
docker compose -f docker-compose.prod.yml build app
docker compose -f docker-compose.prod.yml up -d --no-build
```

Проверь `docker compose -f docker-compose.prod.yml ps -a` и `curl -fsS http://127.0.0.1:10002/api/v1/health/ready`.

### 3. Сборка и размещение Frontend

Из корня той же версии проекта, в среде сборки:

```bash
cd frontend
npm install
npm run build
```

Доставь результат сборки (**содержимое**) `frontend/dist/` в webroot Nginx (сначала ресурсы, затем `index.html`). Проверь сайт по HTTPS и `/api/v1/health/ready`. Исходники и секреты в webroot не копируются.

Все шаги можно выполнить вручную или через любую систему CI/CD.

### Обновление production

Сделай резервную копию БД. Подготовь новые файлы backend и сборку frontend той же версии, сохрани `.env` и имя Compose-проекта.

```bash
# Сборка общего образа для сервисов приложения и миграций
docker compose -f docker-compose.prod.yml build app

# Запуск сервиса базы данных
# --wait ожидает запуска контейнера и успешного прохождения healthcheck, если он предусмотрен
docker compose -f docker-compose.prod.yml up -d --no-build --wait db

# Остановка сервиса приложения. С этого момента приложение становится недоступным
# Это необходимо, чтобы старая версия backend не обращалась к БД во время изменения её структуры
docker compose -f docker-compose.prod.yml stop app

# Запуск сервиса для применения миграций. Удаляет контейнер сервиса после завершения
# Если миграция завершилась с ошибкой, переходить к следующему шагу нельзя
docker compose -f docker-compose.prod.yml run --rm --no-deps migrate

# Запуск сервиса приложения
# --no-deps не пытается пересоздавать и запускать контейнеры других сервисов
# --no-build использовать ранее собранный образ
docker compose -f docker-compose.prod.yml up -d --no-deps --no-build --wait app
```

Команды выполняются последовательно с коротким простоем API. При ошибке остановись; публикуй новую статику только после успешных миграций и проверки API.

## Настройки

Оба окружения используют собственный `.env` и общую конфигурацию
`docker-compose.common.yml` (отдельно не запускается).

В таблице приведены значения по умолчанию или рекомендуемые значения.
`—` означает, что параметр не используется в данном окружении.

| Параметр | Local | Production | Назначение |
|---|---|---|---|
| `DB_PASSWORD` | Задаётся самостоятельно | Задаётся самостоятельно | Пароль PostgreSQL |
| `SECRET_KEY` | Задаётся самостоятельно | Задаётся самостоятельно | Секретный ключ для механизмов безопасности приложения |
| `HTTP_BIND` | `127.0.0.1` | — | Адрес прослушивания локального Nginx |
| `HTTP_PORT` | `10002` | — | Порт локального Nginx |
| `API_PORT` | — | `10002` | Порт backend на loopback-интерфейсе сервера |
| `APP_ENVIRONMENT` | `development` | `production` | Режим работы приложения |
| `APP_PUBLIC_URL` | `http://localhost:10002` | Публичный HTTPS-адрес | Базовый адрес приложения, в том числе для ссылок в email |
| `REGISTRATION_ENABLED` | `false` | `false` | Разрешение регистрации новых аккаунтов. Первый аккаунт в неинициализированной БД можно создать независимо от значения |
| `SECURE_COOKIES` | `false` | `true` | Передача защищённых cookies только через HTTPS |
| `LOG_LEVEL` | `INFO` | `INFO` | Уровень логирования backend |
| `AI_API_KEY` | Пусто | Пусто | Ключ доступа к AI-провайдеру |
| `AI_API_BASE_URL` | `https://api.openai.com/v1` | `https://api.openai.com/v1` | Базовый URL OpenAI-compatible API |
| `AI_MODEL` | Пусто | Пусто | Идентификатор модели для генерации отчётов |
| `AI_TIMEOUT_SECONDS` | `60` | `60` | Тайм-аут запроса к AI-провайдеру, секунды |
| `AI_MAX_COMMENT_CHARS` | `300` | `300` | Максимальная длина комментария, передаваемого AI |
| `SMTP_HOST` | Пусто | Пусто | Адрес SMTP-сервера |
| `SMTP_PORT` | `587` | `587` | Порт SMTP-сервера |
| `SMTP_TRANSPORT` | `starttls` | `starttls` | Режим шифрования SMTP: `starttls` или `ssl` |
| `SMTP_USERNAME` | Пусто | Пусто | Имя пользователя SMTP |
| `SMTP_PASSWORD` | Пусто | Пусто | Пароль SMTP |
| `SMTP_FROM` | Пусто | Пусто | Email отправителя |
| `SMTP_TIMEOUT_SECONDS` | `15` | `15` | Тайм-аут SMTP-соединения и операций, секунды |

### Особенности настройки

| Настройка | Особенности |
|---|---|
| Секреты | Для `DB_PASSWORD` и `SECRET_KEY` рекомендуется использовать разные случайные значения, созданные через `openssl rand -hex 32` |
| Порты | При изменении `HTTP_PORT` обнови `APP_PUBLIC_URL` и `frontend/vite.config.ts`. При изменении `API_PORT` обнови upstream Nginx |
| Production | `APP_ENVIRONMENT=production` и `SECURE_COOKIES=true` принудительно заданы в Compose. `APP_PUBLIC_URL` обязателен. API и PostgreSQL не публикуются во внешнюю сеть |
| Регистрация | Для возможности создания новых аккаунтов установи `REGISTRATION_ENABLED=true`. При `REGISTRATION_ENABLED=false` удаление последнего аккаунта не открывает регистрацию автоматически |
| AI-отчёты | Генерация доступна при заполненных `AI_API_KEY` и `AI_MODEL`. [Правила передачи данных](specification.md#ai-отчёты) |
| SMTP | Для подключения необходимы `SMTP_HOST`, `SMTP_FROM` и `APP_PUBLIC_URL`. Если требуется авторизация, `SMTP_USERNAME` и `SMTP_PASSWORD` заполняются вместе |
| Восстановление пароля | Требует настроенного SMTP и предварительного подтверждения email в профиле в рамках активной сессии своего аккаунта |

После изменения параметров API в `.env` пересоздай контейнер `app`.

## Эксплуатация

Local:

```bash
docker compose -f docker-compose.local.yml logs -f --tail=100
docker compose -f docker-compose.local.yml up -d --no-deps --force-recreate app
docker compose -f docker-compose.local.yml down
```

Production:

```bash
docker compose -f docker-compose.prod.yml logs -f --tail=100
docker compose -f docker-compose.prod.yml up -d --no-deps --no-build --force-recreate app
docker compose -f docker-compose.prod.yml down
```

Команды по отдельности: просмотр логов, применение настроек API, остановка.

При первом запуске Compose ждёт готовности БД и завершения `migrate` (Exited 0), затем запускает API; local Nginx ждёт API. AI и SMTP — необязательные внешние подключения backend.

**Данные:** сохраняй `.env`, пароль существующей БД, имя Compose-проекта и том `postgres_data`. Перед обновлением делай защищённую резервную копию БД вне тома и репозитория. Не публикуй `.env` и не используй `down -v` для обычной остановки.

## Разработка

- `backend/app/modules/` — функциональные модули; `backend/migrations/` — схема БД.
- `frontend/src/` — Vue; `frontend/public/` — изображения и шрифт.
- Тесты: из `backend/` в Python virtualenv — `pip install -r requirements.txt`, затем `pytest`.
- [OpenAPI / Swagger](http://localhost:10002/api/docs) — актуальные endpoints и схемы.
- [Спецификация](specification.md) · [Визуальный стиль](docs/VISUAL_DESIGN.md).
