from __future__ import annotations

from typing import Any

from shared.models import SearchResponse
from shared.redis_keys import search_cache_key


class SearchCache:
    def __init__(self, redis_client: Any, ttl_seconds: int) -> None:
        self.redis = redis_client
        self.ttl_seconds = ttl_seconds

    def get(self, query: str, page: int, page_size: int) -> SearchResponse | None:
        key = search_cache_key(query, page, page_size)
        payload = self.redis.get(key)
        if not payload:
            return None
        return SearchResponse.model_validate_json(payload)

    def set(
        self,
        query: str,
        page: int,
        page_size: int,
        response: SearchResponse,
    ) -> None:
        key = search_cache_key(query, page, page_size)
        self.redis.setex(key, self.ttl_seconds, response.model_dump_json())

