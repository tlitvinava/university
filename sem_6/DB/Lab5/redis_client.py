from config import Config
from redis import Redis


class RedisClient:
    _instance = None
    _client = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._client is None:
            self._client = Redis(
                host=Config.REDIS_HOST,
                port=Config.REDIS_PORT,
                db=Config.REDIS_DB,
                decode_responses=True
            )

    @property
    def client(self) -> Redis:
        return self._client

    def ping(self) -> bool:
        return self._client.ping()


redis_client = RedisClient()
