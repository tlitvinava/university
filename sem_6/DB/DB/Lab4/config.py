import os

REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
REDIS_PORT = int(os.getenv('REDIS_PORT', 6379))
REDIS_DB = int(os.getenv('REDIS_DB', 0))

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')

CACHE_TTL = 60
