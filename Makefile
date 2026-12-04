.PHONY: help run stop build test migrate superadmin seed logs shell lint format clean

# ═══════════════════════════════
# DETEX — Makefile
# ═══════════════════════════════

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# ═══════════════════════════════
# DOCKER
# ═══════════════════════════════

run: ## Start all services (development)
	docker compose up -d

stop: ## Stop all services
	docker compose down

build: ## Build all Docker images
	docker compose build

rebuild: ## Rebuild all Docker images (no cache)
	docker compose build --no-cache

logs: ## Show logs for all services
	docker compose logs -f

logs-web: ## Show Django backend logs
	docker compose logs -f web

logs-celery: ## Show Celery worker logs
	docker compose logs -f celery_default celery_ml celery_media

logs-bot: ## Show Telegram bot logs
	docker compose logs -f telegram_bot

logs-ml: ## Show ML service logs
	docker compose logs -f ml-detection

# ═══════════════════════════════
# DJANGO
# ═══════════════════════════════

migrate: ## Run Django migrations
	docker compose exec web python manage.py migrate

makemigrations: ## Create new Django migrations
	docker compose exec web python manage.py makemigrations

superadmin: ## Create superadmin user
	docker compose exec web python scripts/init_superadmin.py

seed: ## Seed billing plans and test data
	docker compose exec web python scripts/seed_plans.py

seed-test: ## Seed test data for development
	docker compose exec web python scripts/seed_test_data.py

shell: ## Open Django shell
	docker compose exec web python manage.py shell

dbshell: ## Open PostgreSQL shell
	docker compose exec db psql -U $${DB_USER:-detex} -d $${DB_NAME:-detex}

collectstatic: ## Collect static files
	docker compose exec web python manage.py collectstatic --noinput

# ═══════════════════════════════
# TESTING
# ═══════════════════════════════

test: ## Run all backend tests
	docker compose exec web python manage.py test --settings=config.settings.testing --parallel

test-cov: ## Run backend tests with coverage
	docker compose exec web pytest --cov=apps --cov=core --cov-report=html --cov-report=term-missing

test-frontend: ## Run frontend tests
	cd frontend && npm run test

test-all: test test-frontend ## Run all tests (backend + frontend)

# ═══════════════════════════════
# LINTING & FORMATTING
# ═══════════════════════════════

lint: ## Run all linters
	docker compose exec web flake8 apps/ core/ --max-line-length=120
	docker compose exec web mypy apps/ core/ --ignore-missing-imports
	cd frontend && npm run lint

format: ## Format all code
	docker compose exec web black apps/ core/ --line-length=120
	docker compose exec web isort apps/ core/
	cd frontend && npm run format

# ═══════════════════════════════
# UTILITIES
# ═══════════════════════════════

clean: ## Remove all containers, volumes, and build artifacts
	docker compose down -v --remove-orphans
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true

backup: ## Backup PostgreSQL database
	docker compose exec db pg_dump -U $${DB_USER:-detex} $${DB_NAME:-detex} > backup_$$(date +%Y%m%d_%H%M%S).sql

restore: ## Restore PostgreSQL database (usage: make restore FILE=backup.sql)
	cat $(FILE) | docker compose exec -T db psql -U $${DB_USER:-detex} -d $${DB_NAME:-detex}

redis-cli: ## Open Redis CLI
	docker compose exec redis redis-cli

status: ## Show status of all services
	docker compose ps

# ═══════════════════════════════
# ML TRAINING PIPELINE
# ═══════════════════════════════

train-setup: ## Install ML training dependencies
	pip install -r scripts/training/requirements.txt

train-data-ai: ## Generate AI text samples (needs API keys: OPENAI_API_KEY, ANTHROPIC_API_KEY, GOOGLE_AI_API_KEY)
	python scripts/training/generate_dataset.py --mode ai --count $${COUNT:-10000} --output data/raw

train-data-human: ## Collect human text from Wikipedia & news RSS
	python scripts/training/generate_dataset.py --mode human --count $${COUNT:-10000} --output data/raw

train-data-full: ## Generate full balanced dataset + splits (50K default)
	python scripts/training/generate_dataset.py --mode full --count $${COUNT:-50000}

train-data-split: ## Create train/val/test splits from raw data
	python scripts/training/generate_dataset.py --mode split --input data/raw --splits-dir data/splits

train-detector: ## Fine-tune XLM-RoBERTa AI detector (needs GPU)
	python scripts/training/finetune_detector.py \
		--train_file data/splits/train.jsonl \
		--val_file data/splits/val.jsonl \
		--output_dir models/xlm-roberta-ai-detector \
		--epochs $${EPOCHS:-5} \
		--batch_size $${BATCH_SIZE:-16} \
		--learning_rate $${LR:-2e-5}

train-benchmark: ## Run benchmark on fine-tuned model
	python scripts/training/benchmark.py \
		--model_path models/xlm-roberta-ai-detector/best \
		--test_file data/splits/test.jsonl

train-deploy: ## Deploy fine-tuned detector to ML service
	python scripts/training/deploy_model.py \
		--model_path models/xlm-roberta-ai-detector/best \
		--target detection \
		--restart

train-all: train-setup train-data-full train-detector train-benchmark ## Full pipeline: data → train → benchmark
	@echo "════════════════════════════════════════════"
	@echo " Training pipeline complete!"
	@echo " Run 'make train-deploy' to deploy to production"
	@echo "════════════════════════════════════════════"
