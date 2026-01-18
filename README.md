# AssetGuard

Кратко: модульный Python‑сервис для отслеживания биржевых активов с интеграцией MOEX ISS. Реализованы регистрация/авторизация, поиск бумаг, личный список отслеживания, периодический сбор цен и формирование алертов.

## Архитектура
- `app/api`: REST‑эндпоинты (FastAPI)
- `app/core`: конфигурация и база данных
- `app/domain`: модели БД и Pydantic‑схемы
- `app/services`: бизнес‑логика и интеграции (MOEX)
- `alembic`: миграции базы данных

## Стек и требования
- Python 3.11+
- FastAPI, SQLAlchemy (async), Alembic
- PostgreSQL, Redis, Celery
- Docker + Docker Compose (для полного запуска)

## Функциональность
- Регистрация и вход (JWT)
- Поиск по MOEX: `GET /api/v1/assets/search?query=GAZP`
- Текущая цена: `GET /api/v1/assets/price/GAZP`
- Список отслеживания: добавление/чтение
- Периодические задачи: Celery запрашивает цены, порог алерта ≥ 0.01%

## Запуск локально (без Docker)
1. Создать виртуальное окружение:
   ```bash
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
2. Установить зависимости:
   ```bash
   pip install -r requirements.txt
   ```
3. Настроить окружение (.env) и запустить PostgreSQL/Redis.
4. Накатить миграции:
   ```bash
   alembic upgrade head
   ```
5. Запустить сервер:
   ```bash
   uvicorn app.main:app --reload
   ```
6. Swagger: http://127.0.0.1:8000/docs

## Запуск в Docker
1. Собрать и стартовать:
   ```bash
   docker-compose up --build
   ```
2. API: http://localhost:8000/docs  
   Миграции БД выполняются автоматически при старте контейнера приложения.

## Отладка
1. Docker:
   ```bash
   docker-compose up --build
   ```
2. Redis CLI (ожидается PONG):
   ```bash
   docker exec -it assetguard_redis redis-cli
   ping
   ```
3. Celery‑воркер:
   ```bash
   celery -A app.worker.celery_app worker --loglevel=info
   ```
4. Backend (Uvicorn):
   ```bash
   uvicorn app.main:app --reload
   ```
