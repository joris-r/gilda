export DATABASE_URL ?= postgresql+asyncpg://gilda:gilda@localhost:5432/gilda
TEST_DATABASE_URL ?= postgresql+asyncpg://gilda:gilda@localhost:15432/gilda_test
export SMTP_HOST ?= localhost
export SMTP_PORT ?= 11025

LITESTAR = uv run --directory backend litestar --app gilda.app:create_app

.DEFAULT_GOAL := help
.PHONY: help install services-up services-down migrate dev \
	test test-backend test-e2e test-e2e-browsers lint format check

help: ## List the targets
	@grep -E '^[a-z0-9-]+:.*## ' $(MAKEFILE_LIST) | awk -F ':.*## ' '{printf "  %-18s %s\n", $$1, $$2}'

install: ## Install the dependencies of every part
	cd backend && uv sync
	cd e2e && npm install && npx playwright install chromium firefox

services-up: ## Start PostgreSQL (development and tests) and Mailpit
	docker compose up -d --wait

services-down: ## Stop PostgreSQL (development and tests), Mailpit and the WebKit server
	docker compose --profile webkit down

migrate: services-up ## Apply the database migrations
	$(LITESTAR) database upgrade --no-prompt

dev: migrate ## Run the backend with reload, on port 8000
	$(LITESTAR) run --reload

test: test-backend test-e2e ## Run every test suite

test-backend: export DATABASE_URL = $(TEST_DATABASE_URL)
test-backend: services-up ## Run the backend tests
	cd backend && uv run pytest

test-e2e: export DATABASE_URL = $(TEST_DATABASE_URL)
test-e2e: services-up ## Run the end-to-end tests; E2E_ARGS passes options to Playwright
	cd e2e && npm test -- $(E2E_ARGS)

test-e2e-browsers: export DATABASE_URL = $(TEST_DATABASE_URL)
test-e2e-browsers: export E2E_OTHER_BROWSERS = 1
test-e2e-browsers: services-up ## Run the end-to-end tests on Firefox and WebKit, before a release; E2E_ARGS as above
	@want=$$(cd e2e && node -p "require('./node_modules/@playwright/test/package.json').version"); \
	pins=$$(grep -oE 'playwright(:v|@)[0-9.]+' compose.yaml | grep -oE '[0-9.]+$$'); \
	[ $$(echo $$pins | wc -w) -eq 2 ] || { echo "compose.yaml must pin Playwright $$want in the image and the command of playwright-webkit." >&2; exit 1; }; \
	for got in $$pins; do \
		[ "$$got" = "$$want" ] || { echo "compose.yaml runs Playwright $$got, the end-to-end tests $$want: set compose.yaml to $$want." >&2; exit 1; }; \
	done
	docker compose --profile webkit up -d --wait playwright-webkit
	cd e2e && npm test -- $(E2E_ARGS)

lint: ## Run every quality check, changing nothing
	cd backend && uv run ruff check && uv run ruff format --check && uv run mypy && uv run python scripts/check_datastar_once.py && uv run python scripts/check_datastar_js.py && uv run python scripts/check_form_action.py
	cd e2e && npm run lint

format: ## Fix lint and formatting where possible
	cd backend && uv run ruff check --fix && uv run ruff format
	cd e2e && npm run format

check: lint test ## Run every quality check and test suite
