.PHONY: frontend-install frontend-dev frontend-build frontend-test frontend-e2e backend-install backend-dev backend-test backend-lint backend-format-check backend-typecheck backend-migrate backend-migration

frontend-install:
	cd frontend && npm.cmd install

frontend-dev:
	cd frontend && npm.cmd run dev

frontend-build:
	cd frontend && npm.cmd run build

frontend-test:
	cd frontend && npm.cmd test

frontend-e2e:
	cd frontend && npm.cmd run test:e2e

backend-install:
	cd backend && python -m pip install -r requirements.txt

backend-dev:
	cd backend && python -m alembic upgrade head && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

backend-test:
	cd backend && python -m pytest -q

backend-lint:
	cd backend && python -m ruff check app/core/observability.py tests/unit tests/contracts

backend-format-check:
	cd backend && python -m ruff format --check app/core/observability.py tests/unit tests/contracts

backend-typecheck:
	cd backend && python -m mypy --ignore-missing-imports --follow-imports=silent app/core/observability.py tests/unit tests/contracts

backend-migrate:
	cd backend && python -m alembic upgrade head

backend-migration:
	cd backend && python -m alembic revision --autogenerate -m "$(name)"
