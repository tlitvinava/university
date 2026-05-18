import json
from redis_client import get_redis_client
from config import CACHE_TTL
from operations import get_top_products_by_sales, get_top_products_by_revenue, get_user_orders

def get_cached_top_products_by_sales(n=10):
    r = get_redis_client()
    cache_key = f'cache:top_products:by_sales:{n}'
    
    cached = r.get(cache_key)
    if cached:
        return json.loads(cached)
    
    result = get_top_products_by_sales(n)
    r.setex(cache_key, CACHE_TTL, json.dumps(result, ensure_ascii=False))
    
    return result

def get_cached_top_products_by_revenue(n=10):
    r = get_redis_client()
    cache_key = f'cache:top_products:by_revenue:{n}'
    
    cached = r.get(cache_key)
    if cached:
        return json.loads(cached)
    
    result = get_top_products_by_revenue(n)
    r.setex(cache_key, CACHE_TTL, json.dumps(result, ensure_ascii=False))
    
    return result

def get_cached_user_orders(user_id, limit=10):
    r = get_redis_client()
    cache_key = f'cache:user_orders:{user_id}:{limit}'
    
    cached = r.get(cache_key)
    if cached:
        return json.loads(cached)
    
    result = get_user_orders(user_id, limit)
    r.setex(cache_key, CACHE_TTL, json.dumps(result, ensure_ascii=False))
    
    return result

def invalidate_cache(pattern):
    r = get_redis_client()
    keys = r.keys(pattern)
    if keys:
        r.delete(*keys)
