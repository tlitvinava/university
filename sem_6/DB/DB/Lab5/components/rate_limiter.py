import time
import logging
from typing import Tuple
from redis_client import redis_client
from config import Config

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class FixedWindowRateLimiter:
    def __init__(self, limit: int = None, window_size: int = None):
        self.limit = limit or Config.RATE_LIMIT_FIXED_WINDOW["limit"]
        self.window_size = window_size or Config.RATE_LIMIT_FIXED_WINDOW["window_size"]

    def _get_key(self, user_id: str) -> str:
        window_start = int(time.time()) // self.window_size * self.window_size
        return f"rate:fixed:{user_id}:{window_start}"

    def is_allowed(self, user_id: str) -> Tuple[bool, int, int]:
        key = self._get_key(user_id)
        redis = redis_client.client

        current_count = redis.incr(key)

        if current_count == 1:
            redis.expire(key, self.window_size)

        allowed = current_count <= self.limit
        remaining = max(0, self.limit - current_count)
        ttl = redis.ttl(key)

        if not allowed:
            logger.warning(f"Rate limit exceeded for user {user_id}. Count: {current_count}")

        return allowed, remaining, ttl if ttl > 0 else self.window_size

    def get_current_count(self, user_id: str) -> int:
        key = self._get_key(user_id)
        count = redis_client.client.get(key)
        return int(count) if count else 0


SLIDING_WINDOW_LUA_SCRIPT = """
local key = KEYS[1]
local now = tonumber(ARGV[1])
local window_size = tonumber(ARGV[2])
local limit = tonumber(ARGV[3])
local user_id = ARGV[4]

local window_start = now - window_size

redis.call('ZREMRANGEBYSCORE', key, '-inf', window_start)

local count = redis.call('ZCARD', key)

if count < limit then
    redis.call('ZADD', key, now, now .. ':' .. math.random())
    redis.call('EXPIRE', key, window_size)
    return {1, count + 1, limit}
else
    return {0, count, limit}
end
"""


class SlidingWindowRateLimiter:
    def __init__(self, limit: int = None, window_size: int = None):
        self.limit = limit or Config.RATE_LIMIT_SLIDING_WINDOW["limit"]
        self.window_size = window_size or Config.RATE_LIMIT_SLIDING_WINDOW["window_size"]
        self.redis = redis_client.client
        self._script = self.redis.register_script(SLIDING_WINDOW_LUA_SCRIPT)

    def _get_key(self, user_id: str) -> str:
        return f"rate:sliding:{user_id}"

    def is_allowed(self, user_id: str) -> Tuple[bool, int, int]:
        key = self._get_key(user_id)
        now = time.time()

        result = self._script(
            keys=[key],
            args=[now, self.window_size, self.limit, user_id]
        )

        allowed = bool(result[0])
        current_count = int(result[1])
        remaining = max(0, self.limit - current_count)

        if not allowed:
            logger.warning(f"Rate limit exceeded for user {user_id}. Count: {current_count}")

        return allowed, remaining, self.window_size

    def get_current_count(self, user_id: str) -> int:
        key = self._get_key(user_id)
        now = time.time()
        window_start = now - self.window_size

        self.redis.zremrangebyscore(key, '-inf', window_start)
        return self.redis.zcard(key)

    def cleanup_old_entries(self, user_id: str):
        key = self._get_key(user_id)
        now = time.time()
        window_start = now - self.window_size
        self.redis.zremrangebyscore(key, '-inf', window_start)


class RateLimiterFactory:
    @staticmethod
    def create_fixed_window(limit: int = None, window_size: int = None) -> FixedWindowRateLimiter:
        return FixedWindowRateLimiter(limit, window_size)

    @staticmethod
    def create_sliding_window(limit: int = None, window_size: int = None) -> SlidingWindowRateLimiter:
        return SlidingWindowRateLimiter(limit, window_size)
