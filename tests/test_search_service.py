from __future__ import annotations

from app.services.search_service import SearchService
from shared.models import SearchHit, SearchResponse
from tests.fakes import FakeCache, FakeDocumentStore, FakePublisher


def test_search_returns_cached_results_before_elasticsearch() -> None:
    cached_response = SearchResponse(
        query="redis",
        page=1,
        page_size=10,
        total=1,
        items=[
            SearchHit(
                id="doc-001",
                title="Redis Cache Guide",
                summary="cached response",
                category="Caching",
                score=5.0,
            )
        ],
    )
    cache = FakeCache({("redis", 1, 10): cached_response})
    document_store = FakeDocumentStore()
    publisher = FakePublisher()

    service = SearchService(document_store, cache, publisher)
    response = service.search("redis", page=1, page_size=10)

    assert response.from_cache is True
    assert response.items[0].title == "Redis Cache Guide"
    assert document_store.search_calls == []
    assert publisher.search_events[0]["query"] == "redis"


def test_search_queries_elasticsearch_and_caches_results() -> None:
    hits = [
        SearchHit(
            id="doc-002",
            title="Kafka Event Guide",
            summary="fresh response",
            category="Streaming",
            score=4.2,
        )
    ]
    cache = FakeCache()
    document_store = FakeDocumentStore(search_hits={"kafka": hits})
    publisher = FakePublisher()

    service = SearchService(document_store, cache, publisher)
    response = service.search("kafka", page=1, page_size=10)

    assert response.from_cache is False
    assert document_store.search_calls == [("kafka", 1, 10)]
    assert cache.store[("kafka", 1, 10)].items[0].id == "doc-002"
    assert publisher.search_events[0]["page_result_count"] == 1


def test_search_falls_back_when_redis_is_unavailable() -> None:
    hits = [
        SearchHit(
            id="doc-003",
            title="Fallback Strategy",
            summary="redis is down but search works",
            category="Reliability",
            score=3.3,
        )
    ]
    cache = FakeCache(fail_on_get=True, fail_on_set=True)
    document_store = FakeDocumentStore(search_hits={"fallback": hits})
    publisher = FakePublisher()

    service = SearchService(document_store, cache, publisher)
    response = service.search("fallback", page=1, page_size=10)

    assert response.items[0].id == "doc-003"
    assert response.from_cache is False
    assert publisher.search_events[0]["query"] == "fallback"
