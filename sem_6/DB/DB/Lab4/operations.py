from redis_client import get_redis_client

def get_user_orders(user_id, limit=10):
    r = get_redis_client()
    
    order_ids = r.lrange(f'user:{user_id}:recent_orders', 0, limit - 1)
    
    orders = []
    for oid in order_ids:
        order_data = r.hgetall(f'order:{oid}')
        item_ids = r.smembers(f'order:{oid}:items')
        
        items = []
        for iid in item_ids:
            item_data = r.hgetall(f'order_item:{iid}')
            if item_data:
                pid = item_data['product_id']
                product = r.hgetall(f'product:{pid}')
                item_data['product_name'] = product.get('name', '')
                items.append(item_data)
        
        order_data['items'] = items
        orders.append(order_data)
    
    return orders

def get_top_products_by_sales(n=10):
    r = get_redis_client()
    product_ids = r.zrevrange('products:by_sales', 0, n - 1, withscores=True)

    result = []
    for pid, score in product_ids:
        product = r.hgetall(f'product:{pid}')
        product['total_sales'] = int(score)
        result.append(product)

    return result

def get_top_products_by_revenue(n=10):
    r = get_redis_client()
    product_ids = r.zrevrange('products:by_revenue', 0, n - 1, withscores=True)

    result = []
    for pid, score in product_ids:
        product = r.hgetall(f'product:{pid}')
        product['total_revenue'] = round(score, 2)
        result.append(product)

    return result

def get_products_by_category(category_id):
    r = get_redis_client()
    product_ids = r.smembers(f'category:{category_id}:products')

    products = []
    for pid in product_ids:
        product = r.hgetall(f'product:{pid}')
        products.append(product)

    return products

def get_products_by_category_price(category_id, min_price=None, max_price=None):
    r = get_redis_client()
    product_ids = r.smembers(f'category:{category_id}:products')

    products = []
    for pid in product_ids:
        product = r.hgetall(f'product:{pid}')
        price = float(product.get('price', 0))

        if min_price is not None and price < min_price:
            continue
        if max_price is not None and price > max_price:
            continue

        products.append(product)

    return products

def get_user_revenue(user_id):
    r = get_redis_client()
    order_ids = r.smembers(f'user:{user_id}:orders')

    total_revenue = 0.0
    for oid in order_ids:
        item_ids = r.smembers(f'order:{oid}:items')
        for iid in item_ids:
            item = r.hgetall(f'order_item:{iid}')
            if item:
                total_revenue += float(item.get('price', 0)) * int(item.get('quantity', 0))

    return round(total_revenue, 2)

def get_similar_users(user_id, min_common=1):
    r = get_redis_client()
    
    user_products = r.smembers(f'user:{user_id}:purchased')
    if not user_products:
        return []

    all_users = r.smembers('users')
    similar = []

    for other_id in all_users:
        other_id = str(other_id)
        if other_id == str(user_id):
            continue

        other_products = r.smembers(f'user:{other_id}:purchased')
        if not other_products:
            continue

        common = user_products & other_products

        if len(common) >= min_common:
            user_data = r.hgetall(f'user:{other_id}')
            similar.append({
                'user_id': other_id,
                'user_name': user_data.get('name', ''),
                'common_products': list(common)[:5],
                'common_count': len(common)
            })

    return sorted(similar, key=lambda x: x['common_count'], reverse=True)

def get_recommendations(user_id, limit=5):
    r = get_redis_client()

    user_products = r.smembers(f'user:{user_id}:purchased')
    if not user_products:
        return []

    recommendations = {}

    for other_id in r.smembers('users'):
        other_id = str(other_id)
        if other_id == str(user_id):
            continue

        other_products = r.smembers(f'user:{other_id}:purchased')
        if not other_products:
            continue

        common = user_products & other_products
        if common:
            for pid in other_products - user_products:
                recommendations[pid] = recommendations.get(pid, 0) + 1

    sorted_recs = sorted(recommendations.items(), key=lambda x: x[1], reverse=True)[:limit]

    result = []
    for pid, score in sorted_recs:
        product = r.hgetall(f'product:{pid}')
        if product:
            product['recommendation_score'] = score
            product['recommended_by_count'] = score
            result.append(product)

    return result