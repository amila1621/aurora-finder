.PHONY: dev down build logs ps migrate health

# Build images and start the full stack (postgres, backend, frontend) in the background.
dev:
	docker compose up -d --build

down:
	docker compose down

build:
	docker compose build

logs:
	docker compose logs -f

ps:
	docker compose ps

# Run migrations manually against a running stack (the backend container also runs
# this automatically on every boot via its `command:` in docker-compose.yml).
migrate:
	docker compose exec backend alembic upgrade head

health:
	curl -sf http://localhost:8000/api/health && echo
	curl -sf http://localhost:3000 > /dev/null && echo "frontend: ok"
