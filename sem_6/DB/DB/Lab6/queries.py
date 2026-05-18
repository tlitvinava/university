from pymongo import MongoClient
from bson import ObjectId
from datetime import datetime
from mongo_client import get_db

def get_user_orders(user_id):
    db = get_db()
    orders = list(db.orders.find({'user_id': user_id}).sort('created_at', -1))
    print(f"\nOrders for user_id={user_id}:")
    print("-" * 60)
    for order in orders:
        print(f"  Order #{order['_id']} | Status: {order['status']} | "
              f"Date: {order['created_at'].strftime('%Y-%m-%d %H:%M')}")
    return orders

def get_order_with_details(order_id):
    db = get_db()

    pipeline = [
        {'$match': {'order_id': order_id}},
        {'$lookup': {
            'from': 'products',
            'localField': 'product_id',
            'foreignField': '_id',
            'as': 'product_info'
        }},
        {'$unwind': '$product_info'},
        {'$lookup': {
            'from': 'orders',
            'localField': 'order_id',
            'foreignField': '_id',
            'as': 'order_info'
        }},
        {'$unwind': '$order_info'},
        {'$lookup': {
            'from': 'users',
            'localField': 'order_info.user_id',
            'foreignField': '_id',
            'as': 'user_info'
        }},
        {'$unwind': '$user_info'},
        {'$project': {
            '_id': 1,
            'order_id': 1,
            'product_id': 1,
            'quantity': 1,
            'price': 1,
            'product_name': '$product_info.name',
            'product_category_id': '$product_info.category_id',
            'order_status': '$order_info.status',
            'order_created_at': '$order_info.created_at',
            'user_name': '$user_info.name',
            'user_email': '$user_info.email',
            'line_total': {'$multiply': ['$quantity', '$price']}
        }},
        {'$group': {
            '_id': None,
            'items': {'$push': {
                'product_name': '$product_name',
                'quantity': '$quantity',
                'price': '$price',
                'line_total': '$line_total'
            }},
            'grand_total': {'$sum': '$line_total'},
            'user_name': {'$first': '$user_name'},
            'user_email': {'$first': '$user_email'},
            'order_status': {'$first': '$order_status'},
            'order_created_at': {'$first': '$order_created_at'}
        }}
    ]

    details = list(db.order_items.aggregate(pipeline))

    print(f"\nOrder #{order_id} details:")
    print("-" * 80)
    if details:
        order_data = details[0]
        print(f"Customer: {order_data['user_name']} ({order_data['user_email']})")
        print(f"Status: {order_data['order_status']}")
        print(f"Date: {order_data['order_created_at'].strftime('%Y-%m-%d %H:%M')}")
        print("-" * 80)
        print(f"{'Product':<30} {'Qty':>5} {'Price':>10} {'Total':>12}")
        print("-" * 80)

        # grand_total = 0
        # for item in details:
        #     line_total = item['quantity'] * item['price']
        #     grand_total += line_total
        #     print(f"{item['product_name']:<30} {item['quantity']:>5} "
        #           f"{item['price']:>10.2f} {line_total:>12.2f}")
        # print("-" * 80)
        # print(f"{'GRAND TOTAL:':<45} {grand_total:>12.2f}")

        for item in order_data['items']:
            print(f"{item['product_name']:<30} {item['quantity']:>5} "
                  f"{item['price']:>10.2f} {item['line_total']:>12.2f}")
        print("-" * 80)
        print(f"{'GRAND TOTAL:':<45} {order_data['grand_total']:>12.2f}")
    else:
        print("  Order not found")

    return details

def get_top_products_by_revenue(limit=5):
    db = get_db()

    pipeline = [
        {'$group': {
            '_id': '$product_id',
            'total_quantity': {'$sum': '$quantity'},
            'total_revenue': {'$sum': {'$multiply': ['$quantity', '$price']}}
        }},
        {'$lookup': {
            'from': 'products',
            'localField': '_id',
            'foreignField': '_id',
            'as': 'product_info'
        }},
        {'$unwind': '$product_info'},
        {'$project': {
            'product_name': '$product_info.name',
            'category_id': '$product_info.category_id',
            'total_quantity': 1,
            'total_revenue': 1
        }},
        {'$sort': {'total_revenue': -1}},
        {'$setWindowFields': {
            'sortBy': {'total_revenue': -1},
            'output': {'rank': {'$rank': {}}}
        }},
        {'$limit': limit}
    ]

    results = list(db.order_items.aggregate(pipeline))

    print(f"\nTop {limit} products by revenue:")
    print("-" * 80)
    print(f"{'Rank':<6} {'Product':<30} {'Qty Sold':>10} {'Revenue':>15}")
    print("-" * 80)

    # for i, item in enumerate(results, 1):
    #     print(f"{i:<6} {item['product_name']:<30} {item['total_quantity']:>10} "
    #           f"{item['total_revenue']:>15.2f}")

    for item in results:
        print(f"{item['rank']:<6} {item['product_name']:<30} {item['total_quantity']:>10} "
              f"{item['total_revenue']:>15.2f}")

    return results