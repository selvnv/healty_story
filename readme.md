# Health Tracker

Персональный дневник настроения и физического самочувствия. Проект — модульный монолит: Vue-клиент, FastAPI REST API, PostgreSQL и Nginx запускаются через Docker Compose.

## Состав проекта

- `frontend/` — Vue 3 + TypeScript + Vite. В production собирается в статические файлы и раздаётся Nginx.
- `backend/` — FastAPI, SQLAlchemy 2, Alembic и функциональные модули.
- `backend/app/modules/auth/` — регистрация, вход, серверные сессии и CSRF-защита.
- `nginx/` — SPA fallback и reverse proxy для `/api/`.
- `db` — PostgreSQL с постоянным Docker volume.
- `migrate` — одноразовый контейнер, который выполняет `alembic upgrade head` перед запуском API.

## Требования

- Docker Engine;
- Docker Compose plugin.

Для запуска через Compose Node.js и Python на хосте не требуются — сборка происходит внутри контейнеров.

## Первый запуск

```bash
cp .env.example .env
```

Сгенерируй два независимых секрета:

```bash
openssl rand -hex 32
openssl rand -hex 32
```

Первое значение вставь в `DB_PASSWORD`, второе — в `SECRET_KEY`. Не используй один и тот же секрет для обеих переменных. Hex-строки удобны тем, что не требуют URL-кодирования при формировании строки подключения.

Затем запусти проект:

```bash
docker compose up --build -d
```

Compose поднимет PostgreSQL, дождётся его готовности, выполнит миграции и только после этого запустит API и Nginx.

Открой <http://localhost:8080>.

Полезные адреса:

- UI: <http://localhost:8080>
- Регистрация: <http://localhost:8080/register>
- API liveness: <http://localhost:8080/api/v1/health/live>
- API readiness + проверка БД: <http://localhost:8080/api/v1/health/ready>
- OpenAPI UI: <http://localhost:8080/api/docs>

## Первый аккаунт и регистрация семьи

Первый аккаунт можно создать даже при `REGISTRATION_ENABLED=false`. Это позволяет безопасно выполнить первичную настройку без открытой регистрации для всех посетителей.

Чтобы разрешить создание аккаунтов для родных:

1. Установи `REGISTRATION_ENABLED=true` в `.env`.
2. Выполни `docker compose up -d`.
3. Создай нужные аккаунты через `/register`.
4. Верни `REGISTRATION_ENABLED=false` и снова выполни `docker compose up -d`.

Пароль должен содержать не менее 12 символов. Email нормализуется к нижнему регистру. Подтверждение email и восстановление забытого пароля пока не реализованы.

## Авторизация и безопасность

- Используются серверные сессии, а не JWT.
- Браузер получает случайный session token в cookie `HttpOnly`, `SameSite=Lax`.
- В PostgreSQL хранится только SHA-256-хеш session token, а не исходный токен.
- Пароли хешируются Argon2id.
- Изменяющие состояние запросы требуют подписанный double-submit CSRF token в cookie и заголовке `X-CSRF-Token`.
- Срок сессии по умолчанию — 14 дней.
- Пользователь определяется по серверной сессии; клиент не передаёт `user_id` для выбора владельца данных.

В production обязательно:

- Установи `APP_ENVIRONMENT=production`.
- Установи уникальный `SECRET_KEY` длиной не менее 32 символов.
- Установи `SECURE_COOKIES=true`, когда HTTPS завершается на публичном Nginx.
- Настрой HTTPS и заголовки `X-Forwarded-Proto` / `Host` на внешнем Nginx.
- Не публикуй PostgreSQL наружу.
- Ограничь доступ к серверу и регулярно делай резервные копии базы данных за пределами основного Docker volume.

Пример для существующего host-level Nginx: проксируй внешний HTTPS-трафик на `http://127.0.0.1:8080` и передавай `proxy_set_header Host $http_host;` и `proxy_set_header X-Forwarded-Proto $scheme;`. Используй именно `$http_host`, а не `$host`: `$host` может убрать нестандартный порт, из-за чего CSRF-проверка сравнит, например, `localhost:8080` из заголовка браузера `Origin` с `localhost` и вернёт `403 Недопустимый источник запроса`. В `.env` при этом должны быть `APP_ENVIRONMENT=production` и `SECURE_COOKIES=true`.

## Обновление уже запущенного экземпляра

Если ты обновляешь предыдущую версию стартового каркаса:

1. Сделай резервную копию БД.
2. Обнови файлы проекта, сохранив свой `.env`.
3. Добавь в `.env` переменные `SECRET_KEY` и `SECURE_COOKIES` (для локального тестирования `SECURE_COOKIES=false`; для production за HTTPS — `true`).
4. Убедись, что `SECRET_KEY` сгенерирован отдельно и не совпадает с `DB_PASSWORD`.
5. Выполни:

```bash
docker compose up --build -d
```

Новый контейнер `migrate` автоматически применит ревизию `0002_auth`. Существующие данные PostgreSQL сохраняются в volume `postgres_data`.

**Не используй `docker compose down -v`, если не собираешься удалить volume базы данных.**

## API авторизации

Базовый префикс: `/api/v1/auth`.

| Метод | Путь | Назначение |
|---|---|---|
| `GET` | `/csrf` | Получить CSRF token и установить cookie |
| `GET` | `/registration-status` | Проверить, доступна ли регистрация |
| `POST` | `/register` | Создать аккаунт и войти |
| `POST` | `/login` | Войти в аккаунт |
| `GET` | `/me` | Получить текущего пользователя |
| `POST` | `/logout` | Завершить текущую сессию |

Для `POST /register`, `POST /login` и `POST /logout` передавай `X-CSRF-Token`, полученный через `/csrf`. При регистрации и входе сервер создаёт сессию и возвращает пользователя вместе с обновлённым CSRF token.

Пример регистрации:

```bash
# Получить token и cookie
curl -c cookies.txt http://localhost:8080/api/v1/auth/csrf

# Подставить token из JSON-ответа
curl -b cookies.txt -c cookies.txt \\
  -H 'Content-Type: application/json' \\
  -H 'X-CSRF-Token: <csrf_token>' \\
  -d '{"email":"you@example.com","password":"a-long-unique-password"}' \\
  http://localhost:8080/api/v1/auth/register
```

## Миграции и тесты backend

В Compose миграции запускаются автоматически. Вручную их можно выполнить так:

```bash
docker compose run --rm migrate
```

Локальный запуск тестов:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
pytest
```

## Разработка frontend локально

```bash
cd frontend
npm install
npm run dev
```

Для локальной разработки proxy `/api` настроен в `vite.config.ts` на `http://127.0.0.1:8000`. При отдельном запуске Vite backend и PostgreSQL должны быть доступны на этих адресах. Перед локальным запуском backend один раз примени миграции из каталога `backend`: `alembic upgrade head`. Для первого знакомства проще использовать полный запуск через Docker Compose.


## Исправление 403 «Недопустимый источник запроса» при локальной регистрации

Если приложение открыто по адресу `http://localhost:8080`, заголовок браузера `Origin` содержит `http://localhost:8080`. Внутренний Nginx должен передавать backend исходный `Host` вместе с портом. В `nginx/default.conf` для этого используется `proxy_set_header Host $http_host;` (не `$host`). После обновления конфигурации пересобери/перезапусти Nginx: `docker compose up -d --build nginx`.

Ответ `401` от `GET /api/v1/auth/me` до входа ожидаем: frontend проверяет, есть ли действующая сессия, и получает `401`, когда пользователь ещё не авторизован. Это не причина ошибки регистрации. Ошибка регистрации `403 Недопустимый источник запроса` связана с проверкой `Origin` и портом в `Host`.

## Текущее состояние

- Auth: регистрация первого аккаунта, управляемая регистрация последующих аккаунтов, вход, выход, проверка текущей сессии.
- Дневник: главный экран пока остаётся UI-прототипом; сохранение записи ещё не реализовано.
- Профиль, история веса, аналитика и AI-отчёты будут добавлены отдельными этапами.
- Восстановление пароля, подтверждение email и rate limiting авторизации пока не реализованы; перед публичным запуском следует добавить ограничение частоты попыток входа на Nginx или уровне приложения.

## Принципы проекта

- Один backend-монолит, разделённый на функциональные модули.
- Frontend общается с backend только через REST/JSON API.
- Backend определяет пользователя по сессии, а не по `user_id` из клиентского запроса.
- Отсутствие ежедневной записи не трактуется как плохое состояние.
- Не добавлять дополнительные инфраструктурные компоненты без реальной необходимости.
