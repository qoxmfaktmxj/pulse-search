from __future__ import annotations

from shared.analytics import AnalyticsStore
from shared.redis_keys import search_cache_prefix
from tests.fakes import InMemoryRedis


def test_record_search_updates_trending_queries_and_recent_events() -> None:
    redis_client = InMemoryRedis()
    analytics = AnalyticsStore(redis_client, recent_events_limit=5)

    analytics.record_search(
        "Redis",
        {
            "query": "Redis",
            "occurred_at": "2026-03-14T00:00:00+00:00",
        },
    )
    analytics.record_search(
        "redis",
        {
            "query": "redis",
            "occurred_at": "2026-03-14T00:01:00+00:00",
        },
    )

    top_queries = analytics.get_top_queries(5)
    recent_events = analytics.get_recent_events(5)

    assert top_queries == [("redis", 2.0)]
    assert recent_events[0].topic == "search.performed"
    assert recent_events[0].payload["query"] == "redis"


def test_record_click_updates_top_documents_and_cache_stats() -> None:
    redis_client = InMemoryRedis()
    analytics = AnalyticsStore(redis_client, recent_events_limit=5)

    redis_client.setex(f"{search_cache_prefix()}abc", 60, '{"query":"redis"}')
    redis_client.setex(f"{search_cache_prefix()}def", 60, '{"query":"kafka"}')

    analytics.record_click(
        "doc-007",
        {
            "document_id": "doc-007",
            "occurred_at": "2026-03-14T00:02:00+00:00",
        },
    )
    analytics.record_click(
        "doc-007",
        {
            "document_id": "doc-007",
            "occurred_at": "2026-03-14T00:03:00+00:00",
        },
    )

    top_documents = analytics.get_top_documents(5)
    cache_count = analytics.count_cache_entries(search_cache_prefix())

    assert top_documents == [("doc-007", 2.0)]
    assert cache_count == 2
