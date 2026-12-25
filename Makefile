.PHONY: up down logs build test migrate

build:
	docker compose build

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f --tail=100

migrate:
	docker compose exec app alembic upgrade head

test:
	cd backend && pytest
