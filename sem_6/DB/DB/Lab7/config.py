import os

MONGO_HOST = os.getenv('MONGO_HOST', 'localhost')
MONGO_PORT = int(os.getenv('MONGO_PORT', 27017))
MONGO_USER = os.getenv('MONGO_USER', 'root')
MONGO_PASSWORD = os.getenv('MONGO_PASSWORD', 'rootpassword')
MONGO_DB = os.getenv('MONGO_DB', 'lab7_db')

CSV_DIR = os.path.join(os.path.dirname(__file__), 'data')