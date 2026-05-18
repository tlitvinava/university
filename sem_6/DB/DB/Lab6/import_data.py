import csv
import pandas as pd
from datetime import datetime
from dateutil import parser as date_parser
from pathlib import Path
from config import CSV_DIR
from mongo_client import get_db, drop_all_collections

def parse_date(date_str):
    try:
        return date_parser.parse(date_str)
    except:
        return datetime.now()

def load_users(csv_path):
    users = []
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            users.append({
                '_id': int(row['user_id']),
                'name': row['name'],
                'email': row['email'],
                'created_at': parse_date(row['created_at'])
            })
    return users

def load_categories(csv_path):
    categories = []
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            categories.append({
                '_id': int(row['category_id']),
                'name': row['name']
            })
    return categories

def load_products(csv_path):
    products = []
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            products.append({
                '_id': int(row['product_id']),
                'name': row['name'],
                'category_id': int(row['category_id']),
                'price': float(row['price'])
            })
    return products

def load_orders(csv_path):
    orders = []
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            orders.append({
                '_id': int(row['order_id']),
                'user_id': int(row['user_id']),
                'created_at': parse_date(row['created_at']),
                'status': row['status']
            })
    return orders

def load_order_items(csv_path):
    items = []
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            items.append({
                '_id': int(row['order_item_id']),
                'order_id': int(row['order_id']),
                'product_id': int(row['product_id']),
                'quantity': int(row['quantity']),
                'price': float(row['price'])
            })
    return items

def import_all_data():
    db = get_db()
    drop_all_collections()

    csv_dir = Path(CSV_DIR)

    users = load_users(csv_dir / 'userid-name-email-createdat.csv')
    db.users.insert_many(users)
    print(f"  Inserted {len(users)} users")

    categories = load_categories(csv_dir / 'categoryid-name.csv')
    db.categories.insert_many(categories)
    print(f"  Inserted {len(categories)} categories")

    products = load_products(csv_dir / 'productid-name-categoryid-price.csv')
    db.products.insert_many(products)
    print(f"  Inserted {len(products)} products")

    orders = load_orders(csv_dir / 'orderid-userid-createdat-status.csv')
    db.orders.insert_many(orders)
    print(f"  Inserted {len(orders)} orders")

    items = load_order_items(csv_dir / 'orderitemid-orderid-productid-quantity-price.csv')
    db.order_items.insert_many(items)
    print(f"  Inserted {len(items)} order items")

    print("\nData import completed successfully!")
    return True