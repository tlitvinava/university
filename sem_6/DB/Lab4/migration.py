import csv
import pandas as pd
from redis_client import get_redis_client
from config import DATA_DIR

def load_csv(filename):
    path = f'{DATA_DIR}/{filename}'
    df = pd.read_csv(path)
    return df.to_dict('records')

def migrate():
    r = get_redis_client()
    r.flushdb()
    print('Database flushed')

    users = load_csv('userid-name-email-createdat.csv')
    categories = load_csv('categoryid-name.csv')
    products = load_csv('productid-name-categoryid-price.csv')
    orders = load_csv('orderid-userid-createdat-status.csv')
    order_items = load_csv('orderitemid-orderid-productid-quantity-price.csv')

    for u in users:
        uid = u['user_id']
        r.hset(f'user:{uid}', mapping={
            'user_id': uid,
            'name': u['name'],
            'email': u['email'],
            'created_at': str(u['created_at'])
        })
        r.sadd('users', uid)
    print(f'Migrated {len(users)} users')

    for c in categories:
        cid = c['category_id']
        r.hset(f'category:{cid}', mapping={
            'category_id': cid,
            'name': c['name']
        })
        r.sadd('categories', cid)
    print(f'Migrated {len(categories)} categories')

    product_sales = {}
    product_revenue = {}
    for p in products:
        pid = p['product_id']
        price = float(p['price'])
        r.hset(f'product:{pid}', mapping={
            'product_id': pid,
            'name': p['name'],
            'category_id': p['category_id'],
            'price': price
        })
        r.sadd('products', pid)
        r.sadd(f'category:{p["category_id"]}:products', pid)
        r.zadd('products:by_price', {pid: price})
        product_sales[pid] = 0
        product_revenue[pid] = 0.0
    print(f'Migrated {len(products)} products')

    for o in orders:
        oid = o['order_id']
        uid = o['user_id']
        r.hset(f'order:{oid}', mapping={
            'order_id': oid,
            'user_id': uid,
            'created_at': str(o['created_at']),
            'status': o['status']
        })
        r.sadd(f'user:{uid}:orders', oid)
    r.rpush(f'user:{uid}:recent_orders', oid)
    print(f'Migrated {len(orders)} orders')

    for oi in order_items:
        oiid = oi['order_item_id']
        oid = oi['order_id']
        pid = oi['product_id']
        qty = int(oi['quantity'])
        price = float(oi['price'])
        
        r.hset(f'order_item:{oiid}', mapping={
            'order_item_id': oiid,
            'order_id': oid,
            'product_id': pid,
            'quantity': qty,
            'price': price
        })
        r.sadd(f'order:{oid}:items', oiid)
        
        product_sales[pid] = product_sales.get(pid, 0) + qty
        product_revenue[pid] = product_revenue.get(pid, 0.0) + (qty * price)
    print(f'Migrated {len(order_items)} order items')

    for pid, sales in product_sales.items():
        r.zadd('products:by_sales', {pid: sales})
    print('Products by sales indexed')

    for pid, revenue in product_revenue.items():
        r.zadd('products:by_revenue', {pid: revenue})
    print('Products by revenue indexed')

    print('Migration completed!')

if __name__ == '__main__':
    migrate()
