import json

def print_json(data, title=''):
    if title:
        print(f'\n=== {title} ===')
    print(json.dumps(data, ensure_ascii=False, indent=2))

def main():
    from redis_client import get_redis_client
    from migration import migrate
    from operations import (
        get_user_orders,
        get_top_products_by_sales,
        get_top_products_by_revenue,
        get_products_by_category,
        get_products_by_category_price,
        get_user_revenue
    )
    from cache import (
        get_cached_top_products_by_sales,
        get_cached_top_products_by_revenue,
        get_cached_user_orders
    )
    
    r = get_redis_client()
    
    print('1. Запуск миграции...')
    migrate()
    
    print('\n2. Проверка ключей в Redis...')
    print(f'Users: {r.scard("users")}')
    print(f'Products: {r.scard("products")}')
    print(f'Categories: {r.scard("categories")}')
    print(f'Orders: {r.scard("user:1:orders")}')
    
    print('\n3. KEYS user:*')
    print(r.keys('user:*'))
    
    print('\n4. KEYS product:*')
    print(r.keys('product:*'))
    
    print('\n5. HGETALL user:1')
    print_json(r.hgetall('user:1'))
    
    print('\n6. HGETALL product:1')
    print_json(r.hgetall('product:1'))
    
    print('\n7. ZRANGE products:by_sales 0 9 WITHSCORES')
    print(r.zrange('products:by_sales', 0, 9, withscores=True))
    
    print('\n8. ZRANGE products:by_revenue 0 9 WITHSCORES')
    print(r.zrange('products:by_revenue', 0, 9, withscores=True))
    
    print('\n9. Последние 5 заказов пользователя 1')
    print_json(get_user_orders(1, 5))
    
    print('\n10. Топ 5 товаров по продажам')
    print_json(get_top_products_by_sales(5))
    
    print('\n11. Топ 5 товаров по выручке')
    print_json(get_top_products_by_revenue(5))
    
    print('\n12. Товары категории 1 (Электроника)')
    print_json(get_products_by_category(1))
    
    print('\n13. Товары категории 1 с ценой от 300 до 1200')
    print_json(get_products_by_category_price(1, 300, 1200))
    
    print('\n14. Выручка пользователя 1')
    print(f'Выручка: {get_user_revenue(1)}')
    
    print('\n15. Топ 5 товаров по продажам (из кэша)')
    print_json(get_cached_top_products_by_sales(5))
    
    print('\n16. Последние 5 заказов пользователя 1 (из кэша)')
    print_json(get_cached_user_orders(1, 5))

if __name__ == '__main__':
    main()
