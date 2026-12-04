# Руководство для участников

Спасибо за интерес к **Detex AI**. Ниже — как подготовить окружение, внести изменения и открыть pull request.

## Перед началом

- Ознакомьтесь с [README.md](README.md) — архитектура, сервисы и команды.
- Примите [Кодекс поведения](CODE_OF_CONDUCT.md).
- Для уязвимостей безопасности используйте [SECURITY.md](SECURITY.md), а не публичные issues.

## Как помочь проекту

- исправление багов и улучшение документации;
- тесты (backend, frontend, интеграционные сценарии);
- рефакторинг без изменения поведения;
- новые фичи — **сначала обсудите** в issue, если изменение затрагивает API, биллинг или ML-пайплайн.

## Локальная разработка

### Требования

- Docker Desktop (или Docker Engine + Compose v2)
- Git
- Node.js 22+ (если запускаете frontend вне Docker)
- Python 3.12+ (если работаете с backend/ML вне Docker)

### Быстрый старт

```bash
git clone https://github.com/NodirOdilov/Detex-AI.git
cd Detex-AI
cp .env.example .env
# заполните обязательные переменные в .env

make run
make migrate
make superadmin
# опционально: make seed && make seed-test
```

Полезные команды: `make help`, `make logs`, `make test-all`, `make lint`.

### Ветки

- `main` — стабильная ветка;
- `develop` — интеграционная (если используется в вашем процессе);
- feature/fix ветки: `feature/краткое-описание`, `fix/краткое-описание`.

## Стиль кода

### Backend (Django)

- Python 3.12+, Django 5, DRF.
- Форматирование: `make format` (Black, isort).
- Линтеры: `make lint` (flake8, mypy).
- Тесты: `make test` или `make test-cov`.
- Новые миграции: `make makemigrations` → проверьте, что `make migrate` проходит на чистой БД.

### Frontend (React)

```bash
cd frontend
npm install
npm run lint
npm run test
npm run build
```

Или из корня: `make test-frontend`, `make lint`.

### ML-сервисы

Изменения в `ml_services/` сопровождайте тестами/проверкой health endpoint и обновлением README при смене контрактов API.

## Pull request

1. Создайте ветку от актуальной `main` (или `develop`).
2. Делайте **атомарные** коммиты с понятными сообщениями.
3. Перед отправкой:
   - `make test-all` (или релевантные тесты для вашей области);
   - `make lint`;
   - не коммитьте секреты (`.env`, ключи API, токены).
4. В описании PR укажите:
   - **что** изменилось;
   - **зачем** (проблема / задача);
   - **как проверить** (шаги, скриншоты, curl-примеры);
   - связанный issue (`Fixes #123`), если есть.

## CI

При push/PR на `main` и `develop` запускается [CI](.github/workflows/ci.yml): backend-тесты, frontend lint/test, сборка. Убедитесь, что pipeline зелёный.

## Структура репозитория (кратко)

| Путь | Назначение |
|------|------------|
| `backend/` | Django API, доменные приложения, Celery |
| `frontend/` | React SPA |
| `ml_services/` | FastAPI ML-микросервисы |
| `telegram_bot/`, `telegram_webapp/` | Telegram-интеграции |
| `scripts/` | утилиты и ML training |
| `docker-compose.yml` | локальный стек |

## Вопросы

- Технические вопросы по коду — через GitHub Issues.
- Контакт maintainer: [Nodir Odilov](https://github.com/NodirOdilov).
