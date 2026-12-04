<div align="center">

# Detex AI

*Комплексная платформа для детекции AI-контента, анализа медиа, анти-плагиата, генерации отчетов и управления подписками.*

<br />

[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)](#)
[![Django](https://img.shields.io/badge/Django-5.x-092E20?logo=django&logoColor=white)](#)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](#)
[![Docker Compose](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](#)
[![FastAPI](https://img.shields.io/badge/FastAPI-ML%20Services-009688?logo=fastapi&logoColor=white)](#)

</div>

---

## Автор

- **Nodir Odilov**
- GitHub: [https://github.com/NodirOdilov](https://github.com/NodirOdilov)

---

## Содержание

- [1. О проекте](#1-о-проекте)
- [2. Ключевые возможности](#2-ключевые-возможности)
- [3. Технологический стек](#3-технологический-стек)
- [4. Структура репозитория](#4-структура-репозитория)
- [5. Архитектура и как это работает](#5-архитектура-и-как-это-работает)
- [6. Доменная модель (крупными блоками)](#6-доменная-модель-крупными-блоками)
- [7. Сервисы в Docker Compose](#7-сервисы-в-docker-compose)
- [8. Быстрый старт (локально, Docker)](#8-быстрый-старт-локально-docker)
- [9. Основные команды Makefile](#9-основные-команды-makefile)
- [10. Ручной запуск frontend и Telegram WebApp](#10-ручной-запуск-frontend-и-telegram-webapp)
- [11. Конфигурация и переменные окружения](#11-конфигурация-и-переменные-окружения)
- [12. API, очереди и интеграции](#12-api-очереди-и-интеграции)
- [13. Мониторинг и эксплуатация](#13-мониторинг-и-эксплуатация)
- [14. CI/CD](#14-cicd)
- [15. ML training pipeline](#15-ml-training-pipeline)
- [16. Роли компонентов в продакшене](#16-роли-компонентов-в-продакшене)
- [17. Лицензия](#17-лицензия)
- [18. Поддержка](#18-поддержка)

---

## 1. О проекте

**Detex AI** — это **продуктовая SaaS-платформа** для проверки цифрового контента: определения AI-генерации в тексте и медиа, сопутствующего анализа (плагиат, фактчекинг, humanizer) и выдачи формализованных отчётов. Система рассчитана на конечных пользователей (веб и Telegram), интеграторов (REST API) и эксплуатацию в Docker — от локальной разработки до production.

### Что это за тип системы

По архитектуре Detex AI — **многосервисная распределённая платформа** (не монолит «в одном процессе»):

| Аспект | Описание |
|--------|----------|
| **Продукт** | B2C/B2B-сервис проверки контента с тарифами, лимитами и подписками |
| **Backend** | Django/DRF как единый API и доменная логика (пользователи, проверки, биллинг, отчёты) |
| **AI-слой** | Отдельные FastAPI-микросервисы для ML-инференса (детекция, humanizer, медиа) |
| **Асинхронность** | Celery + Redis для длительных задач без блокировки HTTP-запросов |
| **Real-time** | Django Channels (ASGI/Daphne) для прогресса и WebSocket-уведомлений |
| **Данные** | PostgreSQL (основное хранилище), Redis (кэш/очереди), Elasticsearch (поиск), MinIO (файлы) |
| **Клиенты** | React SPA, Telegram WebApp, Telegram-бот, Chrome-расширение |
| **Инфраструктура** | Docker Compose, Nginx, Prometheus + Grafana, CI/CD (GitHub Actions) |

Центральный сценарий: пользователь загружает **текст, файл или URL** → платформа ставит задачу в очередь → ML-сервисы и воркеры обрабатывают контент → результат сохраняется в БД → клиент получает **оценку, детали и отчёт** (PDF/сертификат при необходимости), списывая лимиты по тарифу.

### Для кого и зачем

- **Авторы и редакции** — проверить, не сгенерирован ли материал ИИ, перед публикацией.
- **Образование и HR** — оценить работы, резюме, эссе на предмет AI-контента.
- **Бизнес и API-клиенты** — встроить детекцию в свои продукты через REST API.
- **Пользователи Telegram** — быстрая проверка через бота или mini app без отдельного сайта.

### Из чего состоит платформа

**Detex AI** объединяет следующие части в одном репозитории и одном `docker-compose`:

- **веб-приложение (React)** — личный кабинет, загрузка контента, история проверок, тарифы;
- **API-бэкенд (Django/DRF)** — авторизация, бизнес-правила, REST API, интеграция с ML и очередями;
- **асинхронные воркеры (Celery + Redis)** — фоновая обработка проверок, медиа и тяжёлых операций;
- **ML-микросервисы (FastAPI)** — модели детекции AI-текста, humanizer, анализ медиа;
- **Telegram-бот и Telegram WebApp** — альтернативный канал доступа к тем же возможностям;
- **мониторинг (Prometheus + Grafana)** — метрики API, воркеров и инфраструктуры;
- **инфраструктура (Docker Compose, Nginx)** — единый способ поднять всё локально или в production.

Проект спроектирован как **единая продуктовая платформа**: один домен данных и биллинга, несколько точек входа (веб, Telegram, API, расширение) и общий пайплайн обработки контента. Бизнес-ядро — **проверка на AI-генерацию**; вокруг него — аналитика, подписки, отчёты и экспорт результатов для аудита и передачи третьим лицам.

---

## 2. Ключевые возможности

- Детекция AI-текста (основной продуктовый сценарий).
- Проверка файлов и URL-контента.
- Асинхронная обработка с прогрессом (включая WebSocket-канал).
- Биллинг, тарифы, лимиты использования, подписки.
- Генерация отчетов и сертификатов.
- Дополнительные вертикали: humanizer, media analysis, plagiarism/fact-check.
- Telegram-канал взаимодействия (бот + webapp).
- API-first архитектура для интеграций.

---

## 3. Технологический стек

### Backend
- Python, Django 5, Django REST Framework
- Gunicorn (WSGI), Daphne (ASGI/WebSocket)
- Celery + Django Celery Beat
- PostgreSQL, Redis, Elasticsearch
- MinIO (S3-compatible object storage)

### Frontend
- React 19, TypeScript, Vite
- Zustand, TanStack React Query
- Tailwind CSS
- Vitest + Testing Library

### ML и сервисы
- FastAPI-микросервисы (детекция, humanizer, media)

### Инфраструктура и Observability
- Docker / Docker Compose
- Nginx (reverse proxy)
- Prometheus + Grafana
- GitHub Actions (CI/CD)

---

## 4. Структура репозитория

```text
.
├── backend/                # Django API, доменные приложения, Celery
├── frontend/               # Основной React frontend
├── telegram_webapp/        # Отдельный React webapp для Telegram
├── telegram_bot/           # Telegram-бот (Python)
├── ml_services/            # FastAPI ML-микросервисы
├── chrome_extension/       # Расширение браузера
├── monitoring/             # Prometheus/Grafana конфигурации
├── nginx/                  # Nginx конфиги
├── scripts/                # Вспомогательные и ML training scripts
├── .github/                # CI/CD workflows
├── docker-compose.yml
├── docker-compose.prod.yml
├── Makefile
└── .env.example
```

---

## 5. Архитектура и как это работает

### 5.1 Архитектура системы (высокий уровень)

```text
                        +----------------------+
                        |        Users         |
                        +----------+-----------+
                                   |
          +------------------------+------------------------+
          |                        |                        |
 +--------v--------+      +--------v---------+     +--------v---------+
 | Frontend React  |      | Telegram WebApp  |     | Telegram Bot /   |
 | (web client)    |      | (mini app)       |     | Chrome Extension |
 +--------+--------+      +--------+---------+     +--------+---------+
          \________________________|________________________/
                                   |
                             +-----v-----+
                             |   Nginx   |
                             +--+-----+--+
                                |     |
                 +--------------+     +------------------+
                 |                                     |
        +--------v---------+                 +---------v--------+
        | Django API (WSGI)|                 | Django ASGI      |
        | Gunicorn :8000   |                 | Daphne :8001     |
        +---+----+----+----+                 +------------------+
            |    |    |
            |    |    +-----------------------------+
            |    |                                  |
   +--------v+ +--v---------+ +---------------------v------------------+
   |PostgreSQL| |Redis/Queue| | Celery workers: default / ml / media   |
   +---------++ +-----+-----+ +---------------------+------------------+
                          |                         |
                          |                         +-----> ML Detection (FastAPI)
                          |                         +-----> ML Humanizer (FastAPI)
                          |                         +-----> ML Media (FastAPI)
                          |
                +---------v---------+      +--------------------+
                | Elasticsearch     |      | MinIO (S3 storage) |
                +-------------------+      +--------------------+

        +-------------------- Metrics / Monitoring ---------------------+
        | Django API --> Prometheus --> Grafana                         |
        +---------------------------------------------------------------+
```

Коротко по роли уровней:

- Клиентские приложения отправляют HTTP/WebSocket-трафик через `nginx`.
- `web` обрабатывает REST API и бизнес-логику.
- `asgi` обслуживает real-time каналы и WebSocket.
- Celery-воркеры выносят тяжелые операции в фон.
- Хранилища (`PostgreSQL`, `Redis`, `Elasticsearch`, `MinIO`) обеспечивают data layer.
- Мониторинг строится на `Prometheus` + `Grafana`.

### 5.2 Архитектура сервисов (по слоям)

```text
LAYER 1: CLIENTS
  - frontend
  - telegram_webapp
  - telegram_bot
  - chrome_extension
            |
            v
LAYER 2: EDGE
  - nginx (routing, reverse proxy)
            |
            v
LAYER 3: APPLICATION
  - Django DRF (Views / Serializers)
  - Channels (WebSocket Consumers)
  - Permissions / Throttling
  - Domain apps (detection, billing, reports, ...)
            |
            +------------------------+
            |                        |
            v                        v
LAYER 4A: DATA                 LAYER 4B: ASYNC
  - PostgreSQL                   - Celery default
  - Redis                        - Celery ml
  - Elasticsearch                - Celery media
  - MinIO/S3                     - Celery Beat
                                          |
                                          v
LAYER 5: AI SERVICES
  - ml-detection
  - ml-humanizer
  - ml-media

OBSERVABILITY (cross-layer):
  Django/ASGI -> Prometheus -> Grafana
```

Принцип построения:

- Контур API отделен от фоновой обработки.
- Очереди разделены по типу нагрузки (`default`, `ml`, `media`).
- ML-функционал вынесен в отдельные сервисы для масштабирования и изоляции.
- Доменные приложения в backend отвечают за бизнес-правила, а не за инфраструктуру.

### 5.3 Как работает система (основной поток AI-детекции)

```text
[Client]
   |
   | 1) POST /detection/text
   v
[Django API]
   |
   | 2) Create Scan(status=pending) in PostgreSQL
   | 3) Push run_detection_pipeline to Celery queue (Redis)
   | 4) Return 201 + scan_id
   v
[Client polls result endpoint]

[Celery Worker]
   |
   | 5) Take task from queue
   | 6) Update Scan(status=processing)
   | 7) Call ML Detection service (infer)
   | 8) Save ScanResult + set status=completed
   | 9) (Optional) publish progress to WebSocket channel
   v
[Django API / ASGI]
   |
   | 10) GET /detection/scans/{id}/result -> final payload
   v
[Client gets final result]
```

Дополнительные потоки:

- **Billing/limits**: перед запуском обработки проверяются права тарифа и лимиты.
- **Reports**: по итогам сканов формируются отчеты/сертификаты и сохраняются в object storage.
- **Analytics**: фоновые задачи агрегируют метрики и заполняют дашборды.

---

## 6. Доменная модель (крупными блоками)

- **Accounts**: пользователи, профили, верификация, OAuth.
- **Detection**: сканы, результаты, батчи, прогресс.
- **Billing**: планы, подписки, платежи, usage-лимиты.
- **Reports**: отчеты, сертификаты, share-links.
- **Humanizer**: запросы/результаты humanization.
- **Plagiarism/Fact-check**: сопоставление источников и claims.
- **Media analysis**: анализ изображений/аудио/видео.
- **Analytics**: метрики, агрегаты, продуктовая статистика.
- **API keys**: программный доступ и учет использования API.

---

## 7. Сервисы в Docker Compose

Основные сервисы:

- `web` — Django API (HTTP, Gunicorn)
- `asgi` — Django ASGI/WebSocket (Daphne)
- `db` — PostgreSQL
- `redis` — broker/cache
- `elasticsearch` — полнотекстовый индекс/поиск
- `minio` — S3-compatible хранилище
- `celery_default`, `celery_ml`, `celery_media`, `celery_beat`
- `ml-detection` — ML сервис детекции
- `telegram_bot`
- `frontend`
- `nginx`
- `prometheus`, `grafana`

---

## 8. Быстрый старт (локально, Docker)

### 8.1 Требования

- Docker Desktop (или Docker Engine + Compose v2)
- Git
- Свободные порты: `80`, `3000`, `3001`, `5432`, `6379`, `8000`, `8001`, `8010`, `9000`, `9001`, `9090`, `9200`

### 8.2 Настройка

1. Создайте `.env` на основе `.env.example`.
2. Заполните обязательные значения (особенно пароли/ключи).
3. Запустите инфраструктуру:

```bash
make run
```

4. Примените миграции (если нужно вручную):

```bash
make migrate
```

5. Создайте суперпользователя:

```bash
make superadmin
```

6. (Опционально) Заполните планы/тестовые данные:

```bash
make seed
make seed-test
```

### 8.3 Остановка

```bash
make stop
```

---

## 9. Основные команды Makefile

### Docker и runtime
- `make run` — запуск всех сервисов
- `make stop` — остановка
- `make build` / `make rebuild`
- `make logs`, `make logs-web`, `make logs-celery`, `make logs-bot`, `make logs-ml`
- `make status`

### Django
- `make migrate`, `make makemigrations`
- `make superadmin`
- `make shell`, `make dbshell`
- `make collectstatic`

### Тесты и качество
- `make test` — backend tests
- `make test-cov` — backend coverage
- `make test-frontend`
- `make test-all`
- `make lint`
- `make format`

### Утилиты
- `make clean`
- `make backup`
- `make restore FILE=backup.sql`
- `make redis-cli`

---

## 10. Ручной запуск frontend и Telegram WebApp

### Frontend (`frontend/`)

```bash
npm install
npm run dev
```

Скрипты:
- `npm run build`
- `npm run preview`
- `npm run lint`
- `npm run type-check`
- `npm run test`

### Telegram WebApp (`telegram_webapp/`)

```bash
npm install
npm run dev
```

Скрипты:
- `npm run build`
- `npm run preview`

---

## 11. Конфигурация и переменные окружения

Базовый шаблон переменных: `.env.example`.

Критичные группы переменных:

- Django (`DJANGO_SECRET_KEY`, `DEBUG`, `DJANGO_SETTINGS_MODULE`)
- DB (`DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`)
- Redis/Elasticsearch/MinIO
- Платежные провайдеры (Stripe / Payme / Click)
- OAuth
- Telegram
- Monitoring / Sentry
- URL-адреса ML-сервисов

> Рекомендуется хранить реальные секреты только в защищенных vault/secret manager системах, а не в репозитории.

---

## 12. API, очереди и интеграции

- API роутинг собран через единый gateway в Django (`/api/v1/...`).
- Асинхронные задачи разделены по очередям (`default`, `ml`, `media`).
- Внешние интеграции: платежные шлюзы, Telegram, S3/MinIO, search/indexing.
- WebSocket используется для стриминга прогресса обработки.

---

## 13. Мониторинг и эксплуатация

- **Prometheus** собирает метрики сервисов.
- **Grafana** визуализирует дашборды.
- Health-check endpoints используются в Docker healthcheck.
- Логи сервисов доступны через `make logs*` команды.

---

## 14. CI/CD

В `.github/workflows` настроены пайплайны для:

- проверки backend (lint/type/tests),
- проверки frontend (type-check/lint/tests/build),
- сборки контейнеров,
- деплой-процессов.

---

## 15. ML training pipeline

В `scripts/training` реализован цикл:

1. генерация/сбор датасета,
2. train/val/test split,
3. fine-tuning детектора,
4. benchmark,
5. деплой модели в сервис.

Ключевые команды:
- `make train-setup`
- `make train-data-full`
- `make train-detector`
- `make train-benchmark`
- `make train-deploy`
- `make train-all`

---

## 16. Роли компонентов в продакшене

- `web + asgi` — API + real-time.
- `celery_*` — фоновые вычисления.
- `ml-*` — инференс и специализированные модели.
- `db/redis/elasticsearch/minio` — data layer.
- `nginx` — входная точка и reverse proxy.
- `frontend/telegram_*` — клиентские каналы.
- `monitoring` — observability.

---

## 17. Лицензия и документация проекта

Исходный код распространяется под лицензией **[MIT](LICENSE)**.

| Документ | Описание |
|----------|----------|
| [README.md](README.md) | Обзор проекта, архитектура, быстрый старт |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Как участвовать в разработке и открывать PR |
| [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) | Кодекс поведения участников |
| [SECURITY.md](SECURITY.md) | Сообщение об уязвимостях |
| [LICENSE](LICENSE) | MIT License |

После push в GitHub на главной странице репозитория появятся вкладки **README**, **Code of conduct**, **Contributing**, **MIT license**, **Security**.

---

## 18. Поддержка

- **Issues:** [GitHub Issues](https://github.com/NodirOdilov/Detex-AI/issues) — баги и предложения по функционалу.
- **Уязвимости:** см. [SECURITY.md](SECURITY.md) (не публикуйте в открытых issues).
- **Участие в разработке:** см. [CONTRIBUTING.md](CONTRIBUTING.md).
- **Автор:** [Nodir Odilov](https://github.com/NodirOdilov).