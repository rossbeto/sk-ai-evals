# sk-ai-evals: the skeleton contract (masterplan §4.1) for an eval project. `make help` lists the targets.
.DEFAULT_GOAL := help
.PHONY: help setup fmt lint typecheck test config-check audit docs eval eval-live compare ci

help: ## List targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

UV ?= uv
APP_ENV ?= local
export APP_ENV

setup: ## Install dependencies (creates uv.lock: commit it) and the git hooks
	$(UV) sync
	-$(UV) run pre-commit install --hook-type pre-commit --hook-type commit-msg

fmt: ## Format and auto-fix
	$(UV) run ruff format .
	$(UV) run ruff check --fix .

lint: ## ruff, import-linter (layers), deptry (dependencies)
	$(UV) run ruff check .
	$(UV) run ruff format --check .
	$(UV) run lint-imports
	$(UV) run deptry src

typecheck: ## mypy --strict and basedpyright
	$(UV) run mypy
	$(UV) run basedpyright

test: ## Unit + architecture tests with branch coverage (fails under 85 %)
	$(UV) run pytest -m "not integration" --cov --cov-report=term --cov-report=xml

config-check: ## Validate config/{local,ci,stg,prod} (parity, secrets, invariants) and load each one
	$(UV) run python scripts/config_check.py
	@for env in local ci stg prod; do APP_ENV=$$env $(UV) run python -c "from sk_ai_evals.config.settings import get_settings; s = get_settings(); print('settings ok:', s.app_env)" || exit 1; done

audit: ## Known vulnerabilities in dependencies (needs network)
	$(UV) run pip-audit --progress-spinner off --skip-editable

docs: ## Build the docs (mkdocs-material + mkdocstrings)
	$(UV) run mkdocs build --strict


eval: ## Run the eval for APP_ENV and apply its gate (ci: recorded answers + recorded judge, no spend)
	$(UV) run python -m sk_ai_evals.cli

eval-live: ## (spends tokens) APP_ENV=stg: a live sample against the target with a live judge, within BUDGET_USD
	APP_ENV=stg $(UV) run python -m sk_ai_evals.cli

compare: ## How the same checks look in promptfoo (needs node; spends tokens on llm-rubric asserts)
	npx --yes promptfoo@0.126.0 eval -c compare/promptfoo.yaml

ci: setup lint typecheck test config-check ## What the PR pipeline runs (make eval runs inside make test via the CLI test)
