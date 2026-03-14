from __future__ import annotations

from typing import Any

from shared.models import EventRecord, utc_now
from shared.redis_keys import (
    RECENT_EVENTS_KEY,
    TOP_CLICKED_DOCUMENTS_KEY,
    TRENDING_QUERIES_KEY,
)


class AnalyticsStore:
    def __init__(self, redis_client: Any, recent_events_limit: int = 20) -> None:
        self.redis = redis_client
        self.recent_events_limit = recent_events_limit

    def record_search(self, query: str, payload: dict[str, Any]) -> None:
        normalized_query = " ".join(query.strip().lower().split())
        if normalized_query:
            self.redis.zincrby(TRENDING_QUERIES_KEY, 1, normalized_query)
        self._push_recent_event("search.performed", payload)

    def record_click(self, document_id: str, payload: dict[str, Any]) -> None:
        self.redis.zincrby(TOP_CLICKED_DOCUMENTS_KEY, 1, document_id)
        self._push_recent_event("search.clicked", payload)

    def get_top_queries(self, limit: int) -> list[tuple[str, float]]:
        return self.redis.zrevrange(TRENDING_QUERIES_KEY, 0, limit - 1, withscores=True)

    def get_top_documents(self, limit: int) -> list[tuple[str, float]]:
        return self.redis.zrevrange(TOP_CLICKED_DOCUMENTS_KEY, 0, limit - 1, withscores=True)

    def get_recent_events(self, limit: int) -> list[EventRecord]:
        raw_items = self.redis.lrange(RECENT_EVENTS_KEY, 0, limit - 1)
        return [EventRecord.model_validate_json(item) for item in raw_items]

    def count_cache_entries(self, cache_prefix: str) -> int:
        return sum(1 for _ in self.redis.scan_iter(match=f"{cache_prefix}*"))

    def clear_demo_data(self, cache_prefix: str) -> None:
        keys_to_delete = [
            TRENDING_QUERIES_KEY,
            TOP_CLICKED_DOCUMENTS_KEY,
            RECENT_EVENTS_KEY,
        ]
        keys_to_delete.extend(self.redis.scan_iter(match=f"{cache_prefix}*"))
        if keys_to_delete:
            self.redis.delete(*keys_to_delete)

    def _push_recent_event(self, topic: str, payload: dict[str, Any]) -> None:
        event_record = EventRecord(
            topic=topic,
            payload=payload,
            occurred_at=payload.get("occurred_at") or utc_now(),
        )
        self.redis.lpush(RECENT_EVENTS_KEY, event_record.model_dump_json())
        self.redis.ltrim(RECENT_EVENTS_KEY, 0, self.recent_events_limit - 1)
