.PHONY: install test lint format check compose-up compose-down

install:
	python -m pip install -e '.[dev]'

test:
	python -m pytest

lint:
	ruff check .
	black --check .
	mypy config

format:
	ruff check --fix .
	black .

check: lint test

compose-up:
	docker compose up -d

compose-down:
	docker compose down
