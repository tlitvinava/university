# Uply — информационная система формирования и сопровождения индивидуальных планов достижения целей

Курсовой проект по дисциплине «Модели данных и СУБД». Система позволяет ставить цели,
генерировать персонализированные роадмапы (пошаговые планы), отслеживать прогресс,
работать в лобби с напарниками (взаимная проверка отчётов — «чекапы»), получать рейтинг
и кубки за достигнутые цели.

## Архитектура

```
Flutter (Web-клиент)  ──HTTP/REST──►  FastAPI (Python, asyncpg)  ──SQL──►  PostgreSQL 15 (Docker)
```

Стек соответствует пояснительной записке:

- **PostgreSQL 15** — 16 таблиц в 3НФ, ENUM/JSONB/UUID, триггеры и хранимые процедуры.
- **FastAPI + asyncpg** — серверная часть **без ORM**, SQL-запросы с параметрами.
- **Flutter** — клиент (демонстрация через Flutter Web, код кросс-платформенный).

## Структура проекта

```
Course Work/
├─ db/                      # SQL-скрипты БД (применять по порядку 01→06, затем 07)
│   ├─ 01_types.sql         #   расширение pgcrypto + 11 типов ENUM
│   ├─ 02_tables.sql        #   16 таблиц
│   ├─ 03_indexes.sql       #   индексы
│   ├─ 04_functions_triggers.sql  # функции и триггеры
│   ├─ 05_procedures.sql    #   хранимые процедуры/функции
│   ├─ 06_seed.sql          #   справочники (типы событий, категории)
│   ├─ 07_grants.sql        #   роль приложения uply_app и права
│   ├─ reset.sql            #   очистка данных (кроме справочников)
│   └─ smoke_test.sql       #   сквозная проверка логики триггеров
├─ backend/                 # FastAPI
│   ├─ app/                 #   исходный код
│   ├─ requirements.txt
│   └─ .env                 #   параметры подключения (создать из .env.example)
└─ mobile/                  # Flutter-клиент
```

## Быстрый старт

### 1. База данных (Docker)

```powershell
docker start uply-postgres
# если контейнера нет:
docker run --name uply-postgres -e POSTGRES_PASSWORD=mysecretpassword -p 5432:5432 -d postgres:15
```

Применить скрипты (контейнер должен быть запущен):

```powershell
docker cp db uply-postgres:/tmp/db
docker exec uply-postgres psql -U postgres -c "CREATE DATABASE uply OWNER postgres ENCODING 'UTF8';"
docker exec uply-postgres psql -U postgres -d uply -v ON_ERROR_STOP=1 -f /tmp/db/01_types.sql
docker exec uply-postgres psql -U postgres -d uply -v ON_ERROR_STOP=1 -f /tmp/db/02_tables.sql
docker exec uply-postgres psql -U postgres -d uply -v ON_ERROR_STOP=1 -f /tmp/db/03_indexes.sql
docker exec uply-postgres psql -U postgres -d uply -v ON_ERROR_STOP=1 -f /tmp/db/04_functions_triggers.sql
docker exec uply-postgres psql -U postgres -d uply -v ON_ERROR_STOP=1 -f /tmp/db/05_procedures.sql
docker exec uply-postgres psql -U postgres -d uply -v ON_ERROR_STOP=1 -f /tmp/db/06_seed.sql
docker exec uply-postgres psql -U postgres -d uply -v ON_ERROR_STOP=1 -f /tmp/db/07_grants.sql
```

### 2. Серверная часть (FastAPI)

```powershell
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
# при необходимости отредактировать .env
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Проверка: откройте http://127.0.0.1:8000/docs (Swagger UI).

### 3. Клиент (Flutter Web)

```powershell
cd mobile
flutter pub get
flutter run -d chrome --dart-define=API_URL=http://127.0.0.1:8000
# либо собрать статический сайт (результат в mobile/build/web):
flutter build web --dart-define=API_URL=http://127.0.0.1:8000
```

> **Локальное окружение (эта машина).** Flutter SDK распакован в `D:\flutter`
> (диск C: переполнен, поэтому SDK и кеш пакетов размещены на D:). Перед запуском
> команд Flutter выполните:
>
> ```powershell
> $env:PATH = "D:\flutter\bin;$env:PATH"
> $env:PUB_CACHE = "D:\pub_cache"
> ```

## Учётные записи и роли

Регистрация доступна из интерфейса. Роли: `guest`, `user`, `admin`.

Демо-администратор (создаётся скриптом `db/08_demo_admin.sql`):
логин `admin`, пароль `admin123`.

Чтобы назначить администратора другому пользователю, выполните (логин замените на нужный):

```sql
UPDATE users SET role = 'admin' WHERE login = 'ваш_логин';
```

Администратор получает раздел «Администрирование»: управление пользователями
(блокировка, роли), справочник категорий, журнал аудита, статистика популярности целей.

## Параметры `.env` (backend)

| Переменная                 | Назначение                                   |
|----------------------------|----------------------------------------------|
| `DATABASE_URL`             | строка подключения (роль `uply_app`)         |
| `JWT_SECRET`               | секрет подписи JWT (≥32 символа)             |
| `JWT_EXPIRE_MINUTES`       | срок жизни токена                            |
| `AI_API_KEY`               | ключ ИИ (пусто — используется заглушка)      |
| `CHECKUP_INTERVAL_MINUTES` | период запуска обработки истёкших чекапов    |

## Про генерацию роадмапа (ИИ)

Пока ключ ИИ отсутствует, используется заглушка (`backend/app/ai.py`): она генерирует
шаблонный роадмап из 5 задач. Чтобы подключить реальную модель, замените тело функции
`generate_roadmap` на обращение к API модели, сохранив формат результата
(список `{"title", "description", "due_date"}`).
