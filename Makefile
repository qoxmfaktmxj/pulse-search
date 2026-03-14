up:
	docker compose up --build -d

down:
	docker compose down -v --remove-orphans

test:
	docker compose run --no-deps --rm app python -m pytest


seed:
	docker compose run --rm app python scripts/seed.py

demo:
	docker compose run --rm app python scripts/demo.py
