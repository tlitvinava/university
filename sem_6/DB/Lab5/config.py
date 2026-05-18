import os


class Config:
    REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
    REDIS_DB = int(os.getenv("REDIS_DB", 0))

    QUEUE_NAME = "queue:tasks"

    RATE_LIMIT_FIXED_WINDOW = {
        "limit": 100,
        "window_size": 600
    }

    RATE_LIMIT_SLIDING_WINDOW = {
        "limit": 100,
        "window_size": 600
    }
