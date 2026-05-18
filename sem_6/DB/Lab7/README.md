# Lab7: MongoDB Aggregation Framework

## Требования

- Python 3.8+
- MongoDB 4.2+ (запущен на localhost:27017)
- pymongo>=4.6.0
- pandas>=2.0.0
- python-dateutil>=2.8.0

## Установка

```bash
pip install -r requirements.txt
```

## Запуск

```bash
python main.py
```

## Структура проекта

- `config.py` - Конфигурация подключения к MongoDB
- `mongo_client.py` - Клиент для работы с MongoDB
- `import_data.py` - Импорт данных из CSV
- `aggregations.py` - Агрегационные конвейеры:
  - Ежемесячная выручка по категориям
  - Корзиночный анализ (Market Basket Analysis)
  - RFM-анализ клиентов
- `materialized_views.py` - Materialized views:
  - Создание с $merge/$out
  - Сравнение производительности live vs precomputed
  - Инкрементальное обновление
- `transactions.py` - Бизнес-процессы и транзакции:
  - Перемещение товара между складами
  - Анализ уровней изоляции
  - Моделирование race condition
  - Демонстрация write conflict prevention
- `main.py` - Главный файл запуска

## Описание функциональности

### 1. Агрегационные конвейеры

#### Ежемесячная выручка по категориям
Аналог SQL: `GROUP BY category, month` с подсчетом выручки, количества заказов и проданных товаров.

#### Корзиночный анализ (Market Basket Analysis)
Находит товары, которые часто покупают вместе:
- Топ-20 популярных товаров
- Топ-10 пар товаров (co-occurrence)

#### RFM-анализ
Анализ клиентов по трем метрикам:
- **Recency** - дней с последней покупки
- **Frequency** - количество заказов
- **Monetary** - общая сумма покупок

Сегментация: Champions, Loyal Customers, Potential Loyalist, At Risk, Needs Attention, Lost.

### 2. Materialized Views

- Создание предвычисленных агрегатов с `$merge`
- Сравнение времени выполнения live aggregation vs precomputed
- Инкрементальное обновление с проверкой версий

### 3. Бизнес-процесс: Перемещение товара между складами

Реализует атомарную операцию:
1. Проверка наличия товара
2. Уменьшение количества на исходном складе
3. Увеличение количества на целевом складе
4. Запись в историю движений
5. Логирование в history collection

### 4. Анализ уровней изоляции

- Демонстрация dirty read
- Моделирование race condition при одновременной покупке
- Показ работы write conflict prevention

### 5. Демонстрация Write Conflict Prevention

- Optimistic locking с version check
- Атомарные операции с `$inc` и `$gte`
- Многопоточное тестирование concurrent transactions
