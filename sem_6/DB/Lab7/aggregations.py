from datetime import datetime
from pymongo import ASCENDING, DESCENDING
from mongo_client import get_db

def get_monthly_revenue_by_category(): #выручка по категориям за месяц
    db = get_db()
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
        {'$sort': {'_id.year': DESCENDING, '_id.month': DESCENDING, 'total_revenue': DESCENDING}}
    ]
    
    results = list(db.orders.aggregate(pipeline))

    print("  MONTHLY REVENUE BY CATEGORY")
    print("=" * 80)
    print(f"{'Year':<6}{'Month':<6}{'Category':<25}{'Revenue':>15}{'Orders':>10}{'Items':>10}")
    print("-" * 80)
    
    for r in results:
        print(f"{r['_id']['year']:<6}{r['_id']['month']:<6}{r['_id']['category_name']:<25}"
              f"{r['total_revenue']:>15.2f}{r['order_count']:>10}{r['total_items_sold']:>10}")
    
    return results

def market_basket_analysis():
    db = get_db()

    # 1. Находим заказы с 2+ товарами и разворачиваем продукты
    # Группируем по заказам, собирая уникальные product_id
    orders_pipeline = [
        {
            '$lookup': {
                'from': 'order_items',
                'localField': '_id',
                'foreignField': 'order_id',
                'as': 'items'
            }
        },
        {'$match': {'items.1': {'$exists': True}}},
        {'$unwind': '$items'},
        {
            '$group': {
                '_id': '$_id',
                'product_ids': {'$addToSet': '$items.product_id'}
            }
        }
    ]
    orders_with_items = list(db.orders.aggregate(orders_pipeline))

    # 2. Pipeline: Топ-20 популярных товаров (считаем на стороне БД)
    top_products_pipeline = [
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
            '$group': {
                '_id': '$items.product_id',
                'order_count': {'$sum': 1}
            }
        },
        {
            '$lookup': {
                'from': 'products',
                'localField': '_id',
                'foreignField': '_id',
                'as': 'product_info'
            }
        },
        {'$unwind': '$product_info'},
        {
            '$project': {
                'product_name': '$product_info.name',
                'order_count': 1
            }
        },
        {'$sort': {'order_count': DESCENDING}},
        {'$limit': 20}
    ]

    top_products_results = list(db.orders.aggregate(top_products_pipeline))

    print("  MARKET BASKET ANALYSIS - TOP 20 PRODUCTS")
    print("=" * 80)
    print(f"{'Product ID':<15}{'Product Name':<38}{'Orders':>10}")
    print("-" * 80)

    product_names = {}
    for doc in top_products_results:
        pid = doc['_id']
        name = doc.get('product_name', 'Unknown')
        product_names[pid] = name
        print(f"{pid:<15}{name:<38}{doc['order_count']:>10}")

    # 3. Подсчет пар товаров (co-occurrence)
    # Выполняем в Python, так как комбинаторика внутри MongoDB сложна,
    # но входные данные уже агрегированы ($addToSet)
    pair_count = {}
    for order in orders_with_items:
        pids = order['product_ids']
        for i in range(len(pids)):
            for j in range(i + 1, len(pids)):
                pair = tuple(sorted([pids[i], pids[j]]))
                pair_count[pair] = pair_count.get(pair, 0) + 1

    top_pairs = sorted(pair_count.items(), key=lambda x: x[1], reverse=True)[:10]

    pair_results = []
    print("\n  FREQUENTLY BOUGHT TOGETHER - TOP 10 PAIRS")
    print("=" * 80)
    print(f"{'Product A':<30}{'Product B':<30}{'Co-occurrences':>15}")
    print("-" * 80)

    for (pid_a, pid_b), count in top_pairs:
        name_a = product_names.get(pid_a, pid_a)
        name_b = product_names.get(pid_b, pid_b)
        print(f"{name_a:<30}{name_b:<30}{count:>15}")
        pair_results.append({
            'product_a': pid_a,
            'product_a_name': name_a,
            'product_b': pid_b,
            'product_b_name': name_b,
            'pair_count': count
        })

    return {'top_products': top_products_results, 'product_pairs': pair_results}

def rfm_analysis():
    db = get_db()
    reference_date = datetime(2026, 3, 30)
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
            '$group': {
                '_id': '$user_id',
                'max_date': {'$max': '$created_at'},
                'order_count': {'$sum': 1},
                'total_spent': {
                    '$sum': {'$multiply': ['$items.quantity', '$items.price']}
                }
            }
        },
        {
            '$lookup': {
                'from': 'users',
                'localField': '_id',
                'foreignField': '_id',
                'as': 'user_info'
            }
        },
        {'$unwind': '$user_info'},
        {
            '$project': {
                'user_id': '$_id',
                'user_name': '$user_info.name',
                'email': '$user_info.email',
                'max_date': 1,
                'order_count': 1,
                'total_spent': 1,
                'recency': {
                    '$divide': [
                        {'$subtract': [reference_date, '$max_date']},
                        1000 * 60 * 60 * 24
                    ]
                }
            }
        },
        {
            '$facet': {
                'recency': [
                    {'$project': {'user_id': 1, 'recency': 1}},
                    {'$sort': {'recency': ASCENDING}},
                    {
                        '$bucket': {
                            'groupBy': '$recency',
                            'boundaries': [0, 30, 90, 180, 365, float('inf')],
                            'default': 'Other',
                            'output': {'count': {'$sum': 1}}
                        }
                    }
                ],
                'frequency': [
                    {'$project': {'user_id': 1, 'order_count': 1}},
                    {'$sort': {'order_count': DESCENDING}},
                    {
                        '$bucket': {
                            'groupBy': '$order_count',
                            'boundaries': [1, 2, 3, 5, 10, float('inf')],
                            'default': 'Other',
                            'output': {'count': {'$sum': 1}}
                        }
                    }
                ],
                'monetary': [
                    {'$project': {'user_id': 1, 'total_spent': 1}},
                    {'$sort': {'total_spent': DESCENDING}},
                    {
                        '$bucket': {
                            'groupBy': '$total_spent',
                            'boundaries': [0, 100, 500, 1000, 5000, float('inf')],
                            'default': 'Other',
                            'output': {'count': {'$sum': 1}}
                        }
                    }
                ],
                'customers': [
                    {
                        '$addFields': {
                            'r_score': {
                                '$switch': {
                                    'branches': [
                                        {'case': {'$lt': ['$recency', 30]}, 'then': 5},
                                        {'case': {'$lt': ['$recency', 90]}, 'then': 4},
                                        {'case': {'$lt': ['$recency', 180]}, 'then': 3},
                                        {'case': {'$lt': ['$recency', 365]}, 'then': 2}
                                    ],
                                    'default': 1
                                }
                            },
                            'f_score': {
                                '$switch': {
                                    'branches': [
                                        {'case': {'$gte': ['$order_count', 10]}, 'then': 5},
                                        {'case': {'$gte': ['$order_count', 5]}, 'then': 4},
                                        {'case': {'$gte': ['$order_count', 3]}, 'then': 3},
                                        {'case': {'$gte': ['$order_count', 2]}, 'then': 2}
                                    ],
                                    'default': 1
                                }
                            },
                            'm_score': {
                                '$switch': {
                                    'branches': [
                                        {'case': {'$gte': ['$total_spent', 5000]}, 'then': 5},
                                        {'case': {'$gte': ['$total_spent', 1000]}, 'then': 4},
                                        {'case': {'$gte': ['$total_spent', 500]}, 'then': 3},
                                        {'case': {'$gte': ['$total_spent', 100]}, 'then': 2}
                                    ],
                                    'default': 1
                                }
                            }
                        }
                    },
                    {
                        '$addFields': {
                            'rfm_score': {
                                '$add': ['$r_score', '$f_score', '$m_score']
                            },
                            'segment': {
                                '$switch': {
                                    'branches': [
                                        {'case': {'$eq': ['$rfm_score', 15]}, 'then': 'Champions'},
                                        {'case': {'$gte': ['$rfm_score', 12]}, 'then': 'Loyal Customers'},
                                        {'case': {'$gte': ['$rfm_score', 9]}, 'then': 'Potential Loyalist'},
                                        {'case': {'$gte': ['$rfm_score', 6]}, 'then': 'At Risk'},
                                        {'case': {'$gte': ['$rfm_score', 4]}, 'then': 'Needs Attention'}
                                    ],
                                    'default': 'Lost'
                                }
                            }
                        }
                    },
                    {'$sort': {'rfm_score': DESCENDING}},
                    {'$limit': 20}
                ]
            }
        }
    ]
    
    results = list(db.orders.aggregate(pipeline))[0]

    print("  RFM ANALYSIS - CUSTOMER SEGMENTS")
    print("=" * 80)
    print(f"\n{'User ID':<10}{'Name':<20}{'R':>3}{'F':>3}{'M':>3}{'Score':>6}{'Segment':<20}")
    print("-" * 80)
    
    for c in results['customers']:
        print(f"{c['user_id']:<10}{c['user_name']:<20}{c['r_score']:>3}{c['f_score']:>3}"
              f"{c['m_score']:>3}{c['rfm_score']:>6}  {c['segment']:<20}")

    print("  RFM DISTRIBUTION")
    print("=" * 80)
    print("\nRecency Distribution:")
    for bucket in results['recency']:
        label = str(bucket['_id']) if bucket.get('_id') != 'Other' else '365+'
        print(f"  {label:<8}: {bucket['count']} customers")
    
    print("\nFrequency Distribution:")
    for bucket in results['frequency']:
        label = str(bucket['_id']) if bucket.get('_id') != 'Other' else '10+'
        print(f"  {label:<8}: {bucket['count']} customers")
    
    print("\nMonetary Distribution:")
    for bucket in results['monetary']:
        label = str(bucket['_id']) if bucket.get('_id') != 'Other' else '5000+'
        print(f"  {label:<8}: {bucket['count']} customers")
    
    return results
