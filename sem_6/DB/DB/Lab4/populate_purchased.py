import pandas as pd
from redis_client import get_redis_client
from config import DATA_DIR

def populate_purchased():
    r = get_redis_client()
    
    order_items = pd.read_csv(f'{DATA_DIR}/orderitemid-orderid-productid-quantity-price.csv')
    orders = pd.read_csv(f'{DATA_DIR}/orderid-userid-createdat-status.csv')
    
    merged = order_items.merge(orders, on='order_id')
    merged = merged[merged['status'] == 'completed']
    
    for _, row in merged.iterrows():
        user_id = row['user_id']
        product_id = row['product_id']
        r.sadd(f'user:{user_id}:purchased', product_id)
    
    print('Populated purchased sets for recommendations')

if __name__ == '__main__':
    populate_purchased()
