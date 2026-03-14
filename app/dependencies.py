from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Callable

from elasticsearch import Elasticsearch
from fastapi import Request
from redis import Redis

from app.services.cache import SearchCache
from app.services.dashboard_service import DashboardService
from app.services.document_service import DocumentService
from app.services.health_service import AppHealthService
from app.services.search_service import SearchService
from shared.analytics import AnalyticsStore
from shared.config import Settings, get_settings
from shared.elasticsearch_store import ElasticsearchDocumentStore
from shared.kafka_utils import KafkaEventPublisher, build_producer, ensure_topics

logger = logging.getLogger(__name__)


@dataclass
class AppServices:
    settings: Settings
    search_service: SearchService
    document_service: DocumentService
    dashboard_service: DashboardService
    health_service: AppHealthService
    shutdown_callbacks: list[Callable[[], None]] = field(default_factory=list)

    def close(self) -> None:
        for callback in self.shutdown_callbacks:
            try:
                callback()
            except Exception as exc:
                logger.warning("Service shutdown callback failed: %s", exc)


def build_services(settings: Settings | None = None) -> AppServices:
    settings = settings or get_settings()

    elasticsearch_client = Elasticsearch(
        settings.elasticsearch_url,
        request_timeout=5,
        retry_on_timeout=True,
    )
    redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
    kafka_producer = build_producer(settings)

    document_store = ElasticsearchDocumentStore(elasticsearch_client, settings.search_index_name)
    document_store.ensure_index()

    try:
        ensure_topics(settings)
    except Exception as exc:
        logger.warning("Kafka topics could not be ensured at startup: %s", exc)

    cache = SearchCache(redis_client, settings.cache_ttl_seconds)
    analytics_store = AnalyticsStore(redis_client, recent_events_limit=settings.recent_events_limit)
    publisher = KafkaEventPublisher(
        kafka_producer,
        settings.search_topic,
        settings.click_topic,
    )

    return AppServices(
        settings=settings,
        search_service=SearchService(document_store, cache, publisher),
        document_service=DocumentService(document_store, publisher),
        dashboard_service=DashboardService(
            analytics_store=analytics_store,
            document_store=document_store,
            limit=settings.dashboard_limit,
            cache_ttl_seconds=settings.cache_ttl_seconds,
        ),
        health_service=AppHealthService(
            settings=settings,
            elasticsearch_client=elasticsearch_client,
            redis_client=redis_client,
        ),
        shutdown_callbacks=[
            elasticsearch_client.close,
            redis_client.close,
            lambda: kafka_producer.close(timeout=3),
        ],
    )


def get_services(request: Request) -> AppServices:
    return request.app.state.services

