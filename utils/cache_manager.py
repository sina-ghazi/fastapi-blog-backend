import json
from collections.abc import Callable

from fastapi.encoders import jsonable_encoder
from redis.asyncio import Redis


async def fetch_with_cache(redis: Redis, cache_key: str, db_query: Callable, expire_time: int = 60):

    cached_data = await redis.get(cache_key)

    if cached_data:
        return json.loads(cached_data)

    result = await db_query()

    json_result = jsonable_encoder(result)
    await redis.set(cache_key, json.dumps(json_result), expire_time)

    return result