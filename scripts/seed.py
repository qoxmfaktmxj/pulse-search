from __future__ import annotations

from elasticsearch import Elasticsearch
from redis import Redis

from scripts.wait_for_services import wait_for_services
from shared.analytics import AnalyticsStore
from shared.config import get_settings
from shared.elasticsearch_store import ElasticsearchDocumentStore
from shared.sample_data import build_sample_documents
from shared.redis_keys import search_cache_prefix


def main() -> int:
    settings = get_settings()
    ready = wait_for_services(
        settings=settings,
        required_services=["elasticsearch"],
        optional_services=["redis"],
        timeout=90,
        interval=3,
    )
    if not ready:
        print("Elasticsearch did not become ready in time.")
        return 1

    elasticsearch_client = Elasticsearch(
        settings.elasticsearch_url,
        request_timeout=5,
        retry_on_timeout=True,
    )
    document_store = ElasticsearchDocumentStore(elasticsearch_client, settings.search_index_name)

    documents = build_sample_documents()
    document_store.ensure_index(recreate=True)
    document_store.bulk_index(documents)
    print(f"Seeded {len(documents)} documents into index '{settings.search_index_name}'.")

    redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
    try:
        analytics_store = AnalyticsStore(
            redis_client,
            recent_events_limit=settings.recent_events_limit,
        )
        analytics_store.clear_demo_data(search_cache_prefix())
        print("Cleared Redis cache and analytics keys.")
    except Exception as exc:
        print(f"Skipped Redis reset: {exc}")
    finally:
        redis_client.close()
        elasticsearch_client.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
