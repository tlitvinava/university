# Lab5: Redis Queue & Rate Limiting

## Структура проекта

```
Lab5/
├── config.py                    # Конфигурация
├── redis_client.py              # Redis подключение (singleton)
├── main.py                      # Демонстрация всех функций
├── requirements.txt
└── components/
    ├── __init__.py
    ├── task_queue.py            # Очередь задач (Producer/Consumer)
    └── rate_limiter.py         # Rate Limiting
```

## Функциональность

### 1. Task Queue (components/task_queue.py)
- **Producer**: добавляет задачи через LPUSH/RPUSH
- **Consumer**: читает задачи через BLPOP, обрабатывает, логирует
- **Типы задач**: SEND_EMAIL, PROCESS_ORDER, WRITE_LOG

### 2. Rate Limiting - Fixed Window (components/rate_limiter.py)
- Ключ: `rate:fixed:{user_id}:{window_start}`
- INCR + EXPIRE при первом запросе
- Лимит: 100 запросов / 10 минут (по умолчанию)

### 3. Rate Limiting - Sliding Window (components/rate_limiter.py)
- Хранение timestamps в Sorted Set
- Lua-скрипт для атомарности
- Автоматическая очистка старых записей
