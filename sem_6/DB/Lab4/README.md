# Lab4: Redis - Проект миграции реляционной БД в Redis

## 1. Основные Use Cases

| # | Use Case | Описание |
|---|----------|----------|
| 1 | Вывести последние заказы пользователя | Получить N последних заказов пользователя с деталями |
| 2 | Топ-N популярных товаров по продажам | Товары, проданные в наибольшем количестве |
| 3 | Топ-N товаров по выручке | Товары с наибольшей суммарной выручкой |
| 4 | Найти все товары категории | Получить товары определённой категории |
| 5 | Товары категории с фильтрацией по цене | Фильтрация товаров по диапазону цен |
| 6 | Посчитать выручку по пользователю | Общая сумма заказов пользователя |
| 7 | Найти похожих пользователей | Пользователи с похожими покупками |
| 8 | Рекомендации для пользователя | Товары, купленные похожими пользователями |
| 9 | Статистика по заказам | Количество заказов, средний чек |
| 10 | Анализ категорий | Популярность категорий |

## 2. Операции с JOIN, GROUP BY, ORDER BY, LIMIT

| Use Case | SQL операции |
|----------|-------------|
| Последние заказы пользователя | JOIN (Orders + OrderItems + Products), ORDER BY created_at DESC, LIMIT |
| Топ-N товаров по продажам | GROUP BY product_id, SUM(quantity), ORDER BY DESC, LIMIT |
| Топ-N товаров по выручке | GROUP BY product_id, SUM(quantity*price), ORDER BY DESC, LIMIT |
| Выручка по пользователю | JOIN (Orders + OrderItems), GROUP BY user_id, SUM |
| Похожие пользователи | JOIN (OrderItems + Orders), GROUP BY user_id, product_id |
| Статистика по категориям | JOIN (Products + Categories + OrderItems), GROUP BY category_id |

## 3. Структура данных Redis

### Hash - сущности
- `user:{id}` - данные пользователя
- `product:{id}` - данные товара
- `category:{id}` - данные категории
- `order:{id}` - данные заказа
- `order_item:{id}` - данные позиции заказа

### Set - множества
- `users` - все ID пользователей
- `products` - все ID товаров
- `categories` - все ID категорий
- `user:{id}:orders` - ID заказов пользователя
- `category:{id}:products` - ID товаров категории

### Sorted Set - топы и рейтинги
- `products:by_sales` - топ по количеству продаж (score = количество)
- `products:by_revenue` - топ по выручке (score = сумма)
- `products:by_price` - сортировка по цене

### List - ленты
- `user:{id}:recent_orders` - последние заказы пользователя (временная метка -> order_id)
- `events:recent` - последние события

## 4. Таблица соответствий SQL → Redis

| SQL Таблица/Запрос | Redis Ключ | Тип данных |
|--------------------|------------|-------------|
| Users | user:{id} | Hash |
| Categories | category:{id} | Hash |
| Products | product:{id} | Hash |
| Orders | order:{id} | Hash |
| OrderItems | order_item:{id} | Hash |
| SELECT * FROM users | users (Set) | Set |
| SELECT * FROM products | products (Set) | Set |
| WHERE category_id = X | category:{id}:products | Set |
| WHERE user_id = X | user:{id}:orders | Set |
| ORDER BY sales DESC | products:by_sales | Sorted Set |
| ORDER BY revenue DESC | products:by_revenue | Sorted Set |
| ORDER BY price | products:by_price | Sorted Set |

## 5. Примеры команд redis-cli

```bash
# Проверка ключей
KEYS user:*
KEYS product:*
KEYS category:*
KEYS order:*

# Получение данных сущности
HGETALL user:1
HGETALL product:1
HGETALL order:1

# Получить множества
SMEMBERS users
SMEMBERS category:1:products
SMEMBERS user:1:orders

# Топ товаров по продажам
ZRANGE products:by_sales 0 9 WITHSCORES

# Топ товаров по выручке
ZRANGE products:by_revenue 0 9 WITHSCORES
```

## 6. Бизнес-операции

- `get_user_orders(user_id, limit)` - последние N заказов пользователя
- `get_top_products_by_sales(n)` - топ N товаров по продажам
- `get_top_products_by_revenue(n)` - топ N товаров по выручке
- `get_products_by_category(category_id)` - товары категории
- `get_products_by_category_price(category_id, min_price, max_price)` - фильтрация по цене
- `get_similar_users(user_id)` - похожие пользователи
- `get_recommendations(user_id, limit)` - рекомендации
- `get_user_revenue(user_id)` - выручка по пользователю

## 7. Кэширование

Кэшируемые операции:
- `cache:top_products:by_sales:{N}` - топ товаров по продажам
- `cache:top_products:by_revenue:{N}` - топ товаров по выручке
- `cache:user_orders:{user_id}:{limit}` - последние заказы пользователя

TTL: 60 секунд
