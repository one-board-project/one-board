.PHONY: setup dev backend frontend migrate test test-backend test-frontend lint format

PY := .venv/bin/python

setup:
	cd backend && python3 -m venv .venv && $(PY) -m pip install -r requirements/dev.txt
	cd backend && { [ -f .env ] || cp .env.example .env; }
	psql -d postgres -Atc "SELECT 1 FROM pg_database WHERE datname = 'one_board'" | grep -q 1 || createdb one_board
	cd backend && $(PY) manage.py migrate
	cd frontend && npm install

dev:
	$(MAKE) -j2 backend frontend

backend:
	cd backend && $(PY) manage.py runserver

frontend:
	cd frontend && npm run dev

migrate:
	cd backend && $(PY) manage.py migrate

test: test-backend test-frontend

test-backend:
	cd backend && $(PY) -m pytest

test-frontend:
	cd frontend && npm run test:unit -- --run

lint:
	cd backend && $(PY) -m ruff check . && $(PY) -m ruff format --check .
	cd frontend && npx oxlint . && npx eslint . && npm run type-check

format:
	cd backend && $(PY) -m ruff check --fix . && $(PY) -m ruff format .
	cd frontend && npm run lint && npm run format
