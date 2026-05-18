from pymongo import MongoClient
from config import MONGO_HOST, MONGO_PORT, MONGO_USER, MONGO_PASSWORD, MONGO_DB

client = MongoClient(
    host=MONGO_HOST,
    port=MONGO_PORT,
    username=MONGO_USER,
    password=MONGO_PASSWORD,
    authSource='admin'
)
db = client[MONGO_DB]

def get_db():
    return db

def get_collection(name):
    return db[name]

def drop_all_collections():
    for coll_name in ['users', 'categories', 'products', 'orders', 'order_items']:
        db[coll_name].drop()