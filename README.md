# Веб-приложение для оптимизации работы Банка («NovaBank Portal»)

Курсовой проект по теме: **«Разработка веб-приложения для оптимизации работы Банка»**.
Специальность: 09.02.07 «Информационные системы и программирование».

## Стек технологий
- **Backend:** Python 3.11+, FastAPI, SQLAlchemy, Alembic, Pydantic, Pytest
- **База данных:** PostgreSQL 15+ (с поддержкой fallback на SQLite для быстрого локального демо-запуска)
- **Frontend:** HTML5, CSS3, Vanilla JavaScript (ES6+), Fetch API

## Быстрый старт (локально)

### 1. Запуск Backend
```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux / macOS:
source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```
После запуска:
- Swagger UI (документация API): `http://127.0.0.1:8000/docs`
- Тестовые данные (seed) загружаются автоматически при первом старте приложения.

### 2. Запуск Frontend
Откройте файл `frontend/index.html` в браузере или запустите локальный статический сервер:
```bash
cd frontend
python -m http.server 5500
```
Перейдите в браузере по адресу: `http://127.0.0.1:5500`

### 3. Тестовые учётные записи (Seed-данные)
- **Операционист (Администратор):** `admin@novabank.ru` / `admin123`
- **Клиент 1:** `ivanov@mail.ru` / `client123`
- **Клиент 2:** `petrova@mail.ru` / `client123`

### 4. Запуск автотестов
```bash
cd backend
pytest -v
```
