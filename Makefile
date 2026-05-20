.PHONY: dev dev-backend dev-frontend test test-backend test-frontend build lint clean

# ── Development ───────────────────────────────────────────────────────────────

dev: ## Start backend + frontend in dev mode (separate terminals)
	@echo "Starting backend on http://localhost:8000"
	@echo "Starting frontend on http://localhost:3000"
	$(MAKE) -j2 dev-backend dev-frontend

dev-backend: ## Start FastAPI backend
	cd backend && uvicorn main:app --reload --host 0.0.0.0 --port 8000

dev-frontend: ## Start Next.js frontend
	cd frontend && npm run dev

# ── Testing ───────────────────────────────────────────────────────────────────

test: test-backend test-frontend ## Run all tests

test-backend: ## Run pytest (backend)
	cd backend && python -m pytest -v

test-frontend: ## Run Jest (frontend)
	cd frontend && npm test -- --passWithNoTests

test-coverage: ## Run tests with coverage reports
	cd backend && python -m pytest --cov --cov-report=html
	cd frontend && npm run test:coverage

# ── Linting ───────────────────────────────────────────────────────────────────

lint: ## Lint both backend and frontend
	cd backend && python -m ruff check . || true
	cd frontend && npm run lint

# ── Docker ────────────────────────────────────────────────────────────────────

build: ## Build Docker images
	docker compose build

up: ## Start Docker containers
	docker compose up

down: ## Stop Docker containers
	docker compose down

# ── Cleanup ───────────────────────────────────────────────────────────────────

clean: ## Remove build artifacts and cache
	find backend -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find backend -name "*.pyc" -delete 2>/dev/null || true
	rm -rf backend/forecasting_jobs.db backend/htmlcov backend/.coverage
	rm -rf frontend/.next frontend/node_modules/.cache

install: ## Install all dependencies
	cd backend && pip install -r requirements.txt
	cd frontend && npm install
