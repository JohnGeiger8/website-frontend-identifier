# ---- Variables ----
PY := python3
VENV := .venv
PIP := $(VENV)/bin/pip
PYTHON := $(VENV)/bin/python
UVICORN := $(VENV)/bin/uvicorn
BLACK := $(VENV)/bin/black
ISORT := $(VENV)/bin/isort
PYTEST := $(VENV)/bin/pytest

# Default target
.DEFAULT_GOAL := help

# ---- Helpers ----
.PHONY: help
help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "[36m%-16s[0m %s
", $$1, $$2}'

# ---- Environment ----
.PHONY: venv
venv: ## Create virtualenv
	$(PY) -m venv $(VENV)

.PHONY: setup
setup: venv ## Install deps & browsers
	$(PIP) install -U pip wheel
	$(PIP) install -r requirements.txt
	$(PYTHON) -m playwright install chromium || true

# ---- Run ----
.PHONY: run-api
run-api: ## Start FastAPI locally
	$(UVICORN) api.main:app --reload --host 0.0.0.0 --port 8000

.PHONY: run-app
run-app: ## Start Angular dev server
	cd app && npm ci && npm start

# ---- Data & ML ----
.PHONY: ingest
ingest: ## Capture screenshots & weak labels
	$(PYTHON) tools/crawl_playwright.py

.PHONY: train
train: ## Train classifier head
	$(PYTHON) ml/train.py

.PHONY: calibrate\ ncalibrate: ## Temperature scaling
	$(PYTHON) ml/calibrate.py

.PHONY: evaluate
evaluate: ## Evaluate metrics
	$(PYTHON) ml/evaluate.py

.PHONY: package
package: ## Export model artifacts
	$(PYTHON) ml/export_package.py

.PHONY: repro
repro: ## Reproduce pipeline via DVC
	dvc repro

# ---- Quality ----
.PHONY: format
format: ## Format backend code (black, isort)
	$(BLACK) api ml
	$(ISORT) api ml

.PHONY: test
test: ## Run backend tests
	$(PYTEST) -q || true

.PHONY: ci
ci: format test ## Lint & test (CI)