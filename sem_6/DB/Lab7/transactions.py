import threading
import time
from datetime import datetime
from pymongo import DESCENDING
from mongo_client import get_db


def transfer_product_between_warehouses(product_id, from_warehouse, to_warehouse, quantity):
    db = get_db()

    print(f"\n  [TRANSFER] {quantity} units of {product_id}: {from_warehouse} → {to_warehouse}")

    movement_id = db.warehouse_movements.insert_one({
        'product_id': product_id,
        'from_warehouse': from_warehouse,
        'to_warehouse': to_warehouse,
        'quantity': quantity,
        'status': 'pending',
        'timestamp': datetime.utcnow()
    }).inserted_id

    result_from = db.warehouse_inventory.update_one(
        {
            'product_id': product_id,
            'warehouse_id': from_warehouse,
            'quantity': {'$gte': quantity}
        },
        {'$inc': {'quantity': -quantity}}
    )

    if result_from.modified_count == 0:
        db.warehouse_movements.update_one(
            {'_id': movement_id},
            {'$set': {'status': 'failed', 'error': 'Insufficient stock or concurrent modification'}}
        )
        print(f"  [ERROR] Transfer failed - insufficient stock or conflict")
        return False

    db.warehouse_inventory.update_one(
        {'product_id': product_id, 'warehouse_id': to_warehouse},
        {'$inc': {'quantity': quantity}},
        upsert=True
    )

    db.warehouse_movements.update_one(
        {'_id': movement_id},
        {'$set': {'status': 'completed', 'completed_at': datetime.utcnow()}}
    )

    db.inventory_history.insert_many([
        {
            'product_id': product_id,
            'warehouse_id': from_warehouse,
            'change_type': 'transfer_out',
            'quantity_change': -quantity,
            'reference_id': movement_id,
            'timestamp': datetime.utcnow()
        },
        {
            'product_id': product_id,
            'warehouse_id': to_warehouse,
            'change_type': 'transfer_in',
            'quantity_change': quantity,
            'reference_id': movement_id,
            'timestamp': datetime.utcnow()
        }
    ])

    print(f"  [SUCCESS] Transfer completed. Movement ID: {movement_id}")
    return True


def warehouse_inventory_workflow():
    db = get_db()

    print("\n" + "=" * 80)
    print("  WAREHOUSE INVENTORY WORKFLOW - Product Transfer")
    print("=" * 80)

    db.warehouse_inventory.delete_many({})
    db.warehouse_movements.delete_many({})
    db.inventory_history.delete_many({})

    db.warehouse_inventory.insert_many([
        {'product_id': 'LAPTOP', 'warehouse_id': 'MOSCOW', 'quantity': 50},
        {'product_id': 'LAPTOP', 'warehouse_id': 'SPB', 'quantity': 0},
        {'product_id': 'MOUSE', 'warehouse_id': 'MOSCOW', 'quantity': 30},
        {'product_id': 'MOUSE', 'warehouse_id': 'SPB', 'quantity': 10},
    ])

    print("\nInitial inventory:")
    for inv in db.warehouse_inventory.find().sort([('product_id', 1), ('warehouse_id', 1)]):
        print(f"  {inv['product_id']} @ {inv['warehouse_id']}: {inv['quantity']} units")

    print("\n--- Transfer 1: LAPTOP from MOSCOW to SPB (20 units) ---")
    transfer_product_between_warehouses('LAPTOP', 'MOSCOW', 'SPB', 20)

    print("\n--- Transfer 2: MOUSE from MOSCOW to SPB (5 units) ---")
    transfer_product_between_warehouses('MOUSE', 'MOSCOW', 'SPB', 5)

    print("\nFinal inventory:")
    for inv in db.warehouse_inventory.find().sort([('product_id', 1), ('warehouse_id', 1)]):
        print(f"  {inv['product_id']} @ {inv['warehouse_id']}: {inv['quantity']} units")

    print("\nMovement history:")
    for m in db.warehouse_movements.find().sort('timestamp', DESCENDING):
        print(f"  {m['product_id']}: {m['from_warehouse']} → {m['to_warehouse']} "
              f"({m['quantity']} units) [{m['status']}]")

    return True


def purchase_product(product_id, warehouse_id, quantity, user_name):
    db = get_db()

    current_inv = db.warehouse_inventory.find_one({
        'product_id': product_id,
        'warehouse_id': warehouse_id
    })

    if not current_inv or current_inv['quantity'] < quantity:
        return False, "insufficient_stock"

    time.sleep(0.1)

    result = db.warehouse_inventory.update_one(
        {
            'product_id': product_id,
            'warehouse_id': warehouse_id,
            'quantity': {'$gte': quantity}
        },
        {'$inc': {'quantity': -quantity}}
    )

    # result = db.warehouse_inventory.update_one(
    #     {'product_id': product_id},
    #     {'$inc': {'quantity': -quantity}}
    # )

    if result.modified_count == 0:
        return False, "write_conflict"

    return True, "success"


def concurrent_transaction_race_condition():
    db = get_db()

    print("\n" + "=" * 80)
    print("  RACE CONDITION DEMO: Two Users Buying Last Item")
    print("=" * 80)

    db.warehouse_inventory.delete_many({})
    db.warehouse_inventory.insert_one({
        'product_id': 'LAST_ITEM',
        'warehouse_id': 'MAIN',
        'quantity': 1
    })

    print("\nInitial state: LAST_ITEM = 1 unit")
    print("Two users try to buy simultaneously\n")

    results = {}
    threads = []

    for user in ['Alice', 'Bob']:
        t = threading.Thread(
            target=lambda u=user: results.update(
                {u: purchase_product('LAST_ITEM', 'MAIN', 1, u)}
            )
        )
        threads.append(t)
        t.start()

    for t in threads:
        t.join()

    final = db.warehouse_inventory.find_one({'product_id': 'LAST_ITEM'})
    successful = sum(1 for r in results.values() if r and r[0])

    print(f"\nFinal inventory: {final['quantity']} units")
    print(f"Successful purchases: {successful}")

    if successful == 1 and final['quantity'] == 0:
        print("\nWrite conflict prevention WORKED!")
        print("   Only one user succeeded, inventory never negative")
        return True
    else:
        print("\nWrite conflict prevention FAILED!")
        return False