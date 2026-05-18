from mongo_client import get_db

def count_documents_in_collections():
    db = get_db()
    collections = ['users', 'categories', 'products', 'orders', 'order_items']

    print("DOCUMENT COUNT IN COLLECTIONS")
    print("=" * 50)

    for coll_name in collections:
        count = db[coll_name].count_documents({})
        print(f"  {coll_name:<15}: {count:>5} documents")

    return {coll: db[coll].count_documents({}) for coll in collections}

def verify_orders_have_valid_user_ids():
    db = get_db()

    print("VERIFYING ORDER REFERENTIAL INTEGRITY")
    print("=" * 50)

    pipeline = [
        {
            '$lookup': {
                'from': 'users',
                'localField': 'user_id',
                'foreignField': '_id',
                'as': 'user_info'
            }
        },
        {
            '$match': {
                'user_info': {'$size': 0}
            }
        },
        {
            '$project': {
                '_id': 1,
                'user_id': 1,
                'created_at': 1,
                'status': 1
            }
        }
    ]

    invalid_orders = list(db.orders.aggregate(pipeline))

    if invalid_orders:
        print(f"  Found {len(invalid_orders)} orders with INVALID user_id:")
        for order in invalid_orders:
            print(f"    Order #{order['_id']}: user_id={order['user_id']} (NOT FOUND)")
    else:
        print("  All orders have valid user_id references!")

    valid_count = db.orders.count_documents({}) - len(invalid_orders)
    print(f"\n  Valid orders: {valid_count}")
    print(f"  Invalid orders: {len(invalid_orders)}")

    return invalid_orders

def verify_order_totals():
    db = get_db()

    print("VERIFYING ORDER TOTALS ( > 1000 )")
    print("=" * 50)

    pipeline = [
        {
            '$group': {
                '_id': '$order_id',
                'calculated_total': {'$sum': {'$multiply': ['$quantity', '$price']}},
                'item_count': {'$sum': 1}
            }
        },
        {'$match': {'calculated_total': {'$gt': 1000}}},
        {'$sort': {'calculated_total': -1}}
    ]

    high_value_orders = list(db.order_items.aggregate(pipeline))

    if high_value_orders:
        print(f"  Found {len(high_value_orders)} orders with total > 1000:")
        print("-" * 50)
        for order in high_value_orders:
            print(f"    Order #{order['_id']}: Total={order['calculated_total']:.2f} "
                  f"({order['item_count']} items)")
    else:
        print("  No orders found with total > 1000")

    return high_value_orders

def verify_all_integrity():
    count_documents_in_collections()
    verify_orders_have_valid_user_ids()
    verify_order_totals()