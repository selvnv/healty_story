# Health Tracker

Персональный дневник настроения и физического самочувствия. Текущий репозиторий — инфраструктурный каркас MVP: Vue frontend, FastAPI backend, PostgreSQL и Nginx в Docker Compose.

## Состав

- `frontend/` — Vue 3 + TypeScript + Vite. В production собирается в статические файлы и раздаётся Nginx.
- `backend/` — FastAPI, SQLAlchemy 2, Alembic.
- `nginx/` — SPA fallback и reverse proxy для `/api/`.
- `db` — PostgreSQL с постоянным Docker volume.

## Требования

- Docker Engine;
- Docker Compose plugin.

Для локального запуска Node.js и Python на хосте не требуются — сборка происходит внутри Docker.

## Первый запуск

```bash
cp .env.example .env
```

Сгенерируй пароль командой `openssl rand -hex 32` и вставь его в `DB_PASSWORD` в `.env`. Hex-строка удобна тем, что не требует URL-кодирования при формировании строки подключения. Затем:

```bash
docker compose up --build -d
```

Открой <http://localhost:8080>.

Полезные адреса:

- UI: <http://localhost:8080>
- API liveness: <http://localhost:8080/api/v1/health/live>
- API readiness + проверка БД: <http://localhost:8080/api/v1/health/ready>
- OpenAPI UI: <http://localhost:8080/api/docs>

Остановка без удаления данных:

```bash
docker compose down
```

**Не используй `docker compose down -v`, если не собираешься удалить volume базы данных.**

## Миграции

В текущем каркасе есть Alembic и пустая базовая ревизия. Доменные таблицы появятся на следующем этапе. После добавления миграций их запускать явно:

```bash
docker compose exec app alembic upgrade head
```

## Проверки backend локально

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

Для локальной разработки proxy `/api` уже настроен в `vite.config.ts` на `http://127.0.0.1:8000`. При запуске Vite отдельно backend должен быть доступен на этом адресе, а PostgreSQL — доступен backend через `DATABASE_URL`. Для первого знакомства проще использовать полный запуск через Docker Compose.

## Важные ограничения текущего этапа

- Авторизация ещё не реализована.
- Форма главной страницы пока является интерактивным UI-прототипом; её значения не сохраняются.
- Таблицы пользовательских данных ещё не созданы.
- Не публикуй приложение в интернет до реализации авторизации, разграничения доступа, CSRF-защиты и HTTPS.
- В production за host-level Nginx направляй запросы на `127.0.0.1:8080`; TLS завершается на host-level Nginx. Если используешь контейнерный Nginx как публичный вход, отдельно добавь TLS-конфигурацию и сертификаты.

## Принципы проекта

- Один backend-монолит, разделённый на функциональные модули.
- Frontend общается с backend только через REST/JSON API.
- Backend определяет пользователя по сессии, а не по `user_id` из клиентского запроса.
- Отсутствие ежедневной записи не трактуется как плохое состояние.
- Не добавлять дополнительные инфраструктурные компоненты без реальной необходимости.
