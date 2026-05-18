import time
from mongo_client import get_db

def create_indexes():
    db = get_db()

    print("\nCreating index on orders: {user_id: 1, created_at: -1}")
    db.orders.create_index([('user_id', 1), ('created_at', -1)])

    print("Creating index on order_items: {order_id: 1}")
    db.order_items.create_index([('order_id', 1)])

    print("Creating index on order_items: {product_id: 1}")
    db.order_items.create_index([('product_id', 1)])

def drop_indexes():
    db = get_db()

    db.orders.drop_indexes()
    db.order_items.drop_indexes()
    print("Indexes dropped!")

def benchmark_query_with_filter(db, user_id):
    start = time.time()
    orders = list(db.orders.find({'user_id': user_id}).sort('created_at', -1))
    end = time.time()
    return (end - start) * 1000, len(orders)

def benchmark_aggregation_with_lookup(db):
    pipeline = [
        {'$match': {'user_id': 1}},
        {'$lookup': {
            'from': 'users',
            'localField': 'user_id',
            'foreignField': '_id',
            'as': 'user_info'
        }}
    ]

    start = time.time()
    results = list(db.orders.aggregate(pipeline))
    end = time.time()
    return (end - start) * 1000, len(results)

def benchmark_indexed_query(db, user_id):
    start = time.time()
    orders = list(
        db.orders.find({'user_id': user_id})
        .sort('created_at', -1)
        .hint([('user_id', 1), ('created_at', -1)])
    )
    end = time.time()
    return (end - start) * 1000, len(orders)

def run_performance_comparison():
    db = get_db()

    test_user_id = 1

    print("\nListing existing indexes:")
    print("-" * 50)
    for coll_name in ['orders', 'order_items']:
        indexes = list(db[coll_name].list_indexes())
        print(f"  {coll_name}:")
        for idx in indexes:
            print(f"    - {idx['name']}: {idx['key']}")

    print("\n" + "-" * 50)
    print("Test Query: Orders for user_id=1 with sort by created_at")

    print("\n1. WITHOUT custom index (using default _id index):")
    time_ms, count = benchmark_query_with_filter(db, test_user_id)
    print(f"   Execution time: {time_ms:.3f} ms")
    print(f"   Results found: {count}")

    print("\n2. WITH compound index [{'user_id': 1, 'created_at': -1}]:")
    create_indexes()

    explain_result = db.command(
        'explain',
        {'find': 'orders', 'filter': {'user_id': test_user_id}, 'sort': {'created_at': -1}},
        verbosity='executionStats'
    )
    print(f"   Total docs examined: {explain_result['executionStats']['totalDocsExamined']}")
    print(f"   Docs returned: {explain_result['executionStats']['nReturned']}")
    print(f"   Execution time (ms): {explain_result['executionStats']['executionTimeMillis']}")
    winning_plan = explain_result.get('queryPlanner', {}).get('winningPlan', {})
    stage = winning_plan.get('stage', 'N/A')
    print(f"   Stage: {stage}")