import json
import hashlib
import numpy as np
import redis.asyncio as redis
from app.config import get_settings

_pool: redis.Redis | None = None


async def get_redis() -> redis.Redis:
    global _pool
    if _pool is None:
        settings = get_settings()
        _pool = redis.from_url(settings.redis_url, decode_responses=False)
    return _pool


class CacheService:
    """Redis caching layer for embeddings, search results, and user vectors."""

    TTL_EMBEDDING = 3600 * 24       # 24h for query embeddings
    TTL_SEARCH = 300                 # 5min for search results
    TTL_USER_VECTOR = 3600           # 1h for user preference vectors

    def __init__(self, r: redis.Redis):
        self.r = r

    # --- Query embedding cache ---

    def _embedding_key(self, text: str) -> str:
        h = hashlib.sha256(text.encode()).hexdigest()[:16]
        return f"emb:{h}"

    async def get_embedding(self, text: str) -> np.ndarray | None:
        data = await self.r.get(self._embedding_key(text))
        if data:
            return np.frombuffer(data, dtype=np.float32)
        return None

    async def set_embedding(self, text: str, vec: np.ndarray):
        await self.r.set(self._embedding_key(text), vec.tobytes(), ex=self.TTL_EMBEDDING)

    # --- Search result cache ---

    def _search_key(self, query: str, lat: float, lng: float, radius: float) -> str:
        raw = f"{query}|{lat:.4f}|{lng:.4f}|{radius:.1f}"
        h = hashlib.sha256(raw.encode()).hexdigest()[:16]
        return f"search:{h}"

    async def get_search(self, query: str, lat: float, lng: float, radius: float) -> dict | None:
        data = await self.r.get(self._search_key(query, lat, lng, radius))
        if data:
            return json.loads(data)
        return None

    async def set_search(self, query: str, lat: float, lng: float, radius: float, result: dict):
        key = self._search_key(query, lat, lng, radius)
        await self.r.set(key, json.dumps(result), ex=self.TTL_SEARCH)

    # --- User preference vector cache ---

    def _user_vec_key(self, user_id: int) -> str:
        return f"upref:{user_id}"

    async def get_user_vector(self, user_id: int) -> np.ndarray | None:
        data = await self.r.get(self._user_vec_key(user_id))
        if data:
            return np.frombuffer(data, dtype=np.float32)
        return None

    async def set_user_vector(self, user_id: int, vec: np.ndarray):
        await self.r.set(self._user_vec_key(user_id), vec.tobytes(), ex=self.TTL_USER_VECTOR)

    async def invalidate_user_vector(self, user_id: int):
        await self.r.delete(self._user_vec_key(user_id))

    async def flush_search_cache(self):
        keys = []
        async for key in self.r.scan_iter(match="search:*", count=500):
            keys.append(key)
        if keys:
            await self.r.delete(*keys)
