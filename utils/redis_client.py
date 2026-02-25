import redis.asyncio as redis
import logging
import json
from typing import Optional

logger = logging.getLogger(__name__)

class RedisClient:
    def __init__(self, host: str = 'localhost', port: int = 6379, db: int = 0):
        self.host = host
        self.port = port
        self.db = db
        self.client = None
        self.connected = False

    async def connect(self):
        """Подключение к Redis с использованием redis.asyncio"""
        try:
            self.client = await redis.from_url(
                f"redis://{self.host}:{self.port}/{self.db}",
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True
            )
            await self.client.ping()
            self.connected = True
            logger.info(f"✅ Connected to Redis at {self.host}:{self.port}")
            return True
        except Exception as e:
            self.connected = False
            logger.error(f"❌ Failed to connect to Redis: {e}")
            logger.info("Bot will continue working without Redis (using in-memory storage)")
            return False

    async def close(self):
        """Закрытие соединения"""
        if self.client and self.connected:
            await self.client.close()
            logger.info("Redis connection closed")

    async def save_user(self, user_id: int, user_data: dict, ttl: int = 86400 * 30):
        if not self.connected:
            return False
        try:
            key = f"user:{user_id}"
            await self.client.setex(key, ttl, json.dumps(user_data, ensure_ascii=False))
            return True
        except Exception as e:
            logger.error(f"Redis error in save_user: {e}")
            return False

    async def get_user(self, user_id: int) -> Optional[dict]:
        if not self.connected:
            return None
        try:
            key = f"user:{user_id}"
            data = await self.client.get(key)
            return json.loads(data) if data else None
        except Exception as e:
            logger.error(f"Redis error in get_user: {e}")
            return None

    async def count_users(self) -> int:
        if not self.connected:
            return 0
        try:
            keys = await self.client.keys("user:*")
            return len(keys)
        except Exception as e:
            logger.error(f"Redis error in count_users: {e}")
            return 0

    async def delete_user(self, user_id: int):
        if not self.connected:
            return
        try:
            key = f"user:{user_id}"
            await self.client.delete(key)
        except Exception as e:
            logger.error(f"Redis error in delete_user: {e}")

# Создаем глобальный экземпляр
redis_client = RedisClient()