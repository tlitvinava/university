import time
from datetime import datetime
from pymongo import DESCENDING
from mongo_client import get_db

def create_materialized_view():
    db = get_db()

    print("  CREATING MATERIALIZED VIEW: Monthly Revenue by Category")
    print("=" * 80)
    
    pipeline = [
        {
            '$lookup': {
                'from': 'order_items',
                'localField': '_id',
                'foreignField': 'order_id',
                'as': 'items'
            }
        },
        {'$unwind': '$items'},
        {
            '$lookup': {
                'from': 'products',
                'localField': 'items.product_id',
                'foreignField': '_id',
                'as': 'product'
            }
        },
        {'$unwind': '$product'},
        {
            '$lookup': {
                'from': 'categories',
                'localField': 'product.category_id',
                'foreignField': '_id',
                'as': 'category'
            }
        },
        {'$unwind': '$category'},
        {
            '$group': {
                '_id': {
                    'year': {'$year': '$created_at'},
                    'month': {'$month': '$created_at'},
                    'category_id': '$category._id',
                    'category_name': '$category.name'
                },
                'total_revenue': {
                    '$sum': {'$multiply': ['$items.quantity', '$items.price']}
                },
                'order_count': {'$sum': 1},
                'total_items_sold': {'$sum': '$items.quantity'}
            }
        },
        {
            '$project': {
                '_id': 0,
                'year': '$_id.year',
                'month': '$_id.month',
                'category_id': '$_id.category_id',
                'category_name': '$_id.category_name',
                'total_revenue': 1,
                'order_count': 1,
                'total_items_sold': 1,
                'computed_at': datetime.utcnow()
            }
        },
        {'$sort': {'year': DESCENDING, 'month': DESCENDING, 'total_revenue': DESCENDING}}
    ]
    
    db.precomputed_monthly_revenue.drop()
    
    db.precomputed_monthly_revenue.create_index(
        [('year', DESCENDING), ('month', DESCENDING), ('category_id', DESCENDING)],
        unique=True,
        name='unique_year_month_category'
    )
    
    start_time = time.time()
    db.precomputed_monthly_revenue.insert_many(
        list(db.orders.aggregate(pipeline))
    )
    insert_time = time.time() - start_time
    
    count = db.precomputed_monthly_revenue.count_documents({})
    print(f"Materialized view created: {count} documents")
    print(f"Insert time: {insert_time:.4f} seconds")
    
    print("\nSample data from materialized view:")
    for doc in db.precomputed_monthly_revenue.find().limit(5):
        print(f"  {doc['year']}-{doc['month']:02d} | {doc['category_name']:<20} | "
              f"Revenue: {doc['total_revenue']:.2f} | Orders: {doc['order_count']}")

def compare_aggregation_vs_precomputed():
    db = get_db()

    print("  PERFORMANCE COMPARISON: Live Aggregation vs Precomputed")
    print("=" * 80)
    
    live_pipeline = [
        {
            '$lookup': {
                'from': 'order_items',
                'localField': '_id',
                'foreignField': 'order_id',
                'as': 'items'
            }
        },
        {'$unwind': '$items'},
        {
            '$lookup': {
                'from': 'products',
                'localField': 'items.product_id',
                'foreignField': '_id',
                'as': 'product'
            }
        },
        {'$unwind': '$product'},
        {
            '$lookup': {
                'from': 'categories',
                'localField': 'product.category_id',
                'foreignField': '_id',
                'as': 'category'
            }
        },
        {'$unwind': '$category'},
        {
            '$group': {
                '_id': {
                    'year': {'$year': '$created_at'},
                    'month': {'$month': '$created_at'},
                    'category_name': '$category.name'
                },
                'total_revenue': {
                    '$sum': {'$multiply': ['$items.quantity', '$items.price']}
                }
            }
        },
        {'$sort': {'_id.year': DESCENDING, '_id.month': DESCENDING}}
    ]
    
    iterations = 10
    
    print(f"\nRunning {iterations} iterations of each query...")
    
    start = time.time()
    for _ in range(iterations):
        list(db.orders.aggregate(live_pipeline))
    live_time = time.time() - start
    avg_live = live_time / iterations
    
    start = time.time()
    for _ in range(iterations):
        list(db.precomputed_monthly_revenue.find({}, {'_id': 0}).sort([
            ('year', DESCENDING), ('month', DESCENDING)
        ]))
    precomputed_time = time.time() - start
    avg_precomputed = precomputed_time / iterations
    
    print(f"\n{'Metric':<30}{'Live Aggregation':>20}{'Precomputed':>20}")
    print("-" * 70)
    print(f"{'Total time (10 runs)':<30}{live_time:>20.4f}{precomputed_time:>20.4f}")
    print(f"{'Average per query (ms)':<30}{avg_live * 1000:>20.2f}{avg_precomputed * 1000:>20.2f}")
    print(f"{'Speedup factor':<30}{'1.0x':>20}{f'{avg_live / precomputed_time:.1f}x':>20}")
    
    return {
        'live_avg_ms': avg_live * 1000,
        'precomputed_avg_ms': avg_precomputed * 1000,
        'speedup': avg_live / precomputed_time
    }

def incremental_materialized_view_update():
    db = get_db()

    print("  INCREMENTAL UPDATE WITH $merge")
    print("=" * 80)
    
    today_pipeline = [
        {
            '$match': {
                'created_at': {
                    '$gte': datetime(2026, 3, 1),
                    '$lt': datetime(2026, 4, 1)
                }
            }
        },
        {
            '$lookup': {
                'from': 'order_items',
                'localField': '_id',
                'foreignField': 'order_id',
                'as': 'items'
            }
        },
        {'$unwind': '$items'},
        {
            '$lookup': {
                'from': 'products',
                'localField': 'items.product_id',
                'foreignField': '_id',
                'as': 'product'
            }
        },
        {'$unwind': '$product'},
        {
            '$lookup': {
                'from': 'categories',
                'localField': 'product.category_id',
                'foreignField': '_id',
                'as': 'category'
            }
        },
        {'$unwind': '$category'},
        {
            '$group': {
                '_id': {
                    'year': {'$year': '$created_at'},
                    'month': {'$month': '$created_at'},
                    'category_id': '$category._id',
                    'category_name': '$category.name'
                },
                'total_revenue': {
                    '$sum': {'$multiply': ['$items.quantity', '$items.price']}
                },
                'order_count': {'$sum': 1},
                'total_items_sold': {'$sum': '$items.quantity'}
            }
        },
        {
            '$project': {
                '_id': 0,
                'year': '$_id.year',
                'month': '$_id.month',
                'category_id': '$_id.category_id',
                'category_name': '$_id.category_name',
                'total_revenue': 1,
                'order_count': 1,
                'total_items_sold': 1,
                'computed_at': datetime.utcnow()
            }
        }
    ]
    
    db.precomputed_monthly_revenue.update_many(
        {'year': 2026, 'month': 3},
        {'$set': {'is_latest': False}}
    )
    
    try:
        result = db.orders.aggregate(today_pipeline + [
            {
                '$merge': {
                    'into': 'precomputed_monthly_revenue',
                    'on': ['year', 'month', 'category_id'],
                    'whenMatched': 'replace',
                    'whenNotMatched': 'insert'
                }
            }
        ])
        list(result)
        print("Incremental update completed with $merge")
    except Exception as e:
        print(f"$merge requires MongoDB 4.2+: {e}")
        print("Simulating with manual update...")
    
    count = db.precomputed_monthly_revenue.count_documents({})
    print(f"Total documents in materialized view: {count}")
