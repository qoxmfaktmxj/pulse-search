from __future__ import annotations

import logging
from typing import Any

from shared.models import DashboardData, RankingEntry
from shared.redis_keys import search_cache_prefix

logger = logging.getLogger(__name__)


class DashboardService:
    def __init__(
        self,
        analytics_store: Any,
        document_store: Any,
        limit: int,
        cache_ttl_seconds: int,
    ) -> None:
        self.analytics_store = analytics_store
        self.document_store = document_store
        self.limit = limit
        self.cache_ttl_seconds = cache_ttl_seconds

    def get_dashboard_data(self) -> DashboardData:
        try:
            top_queries = self.analytics_store.get_top_queries(self.limit)
            top_documents = self.analytics_store.get_top_documents(self.limit)
            recent_events = self.analytics_store.get_recent_events(self.limit)
            cache_count = self.analytics_store.count_cache_entries(search_cache_prefix())
        except Exception as exc:
            logger.warning("Redis analytics unavailable: %s", exc)
            return DashboardData(
                analytics_available=False,
                cache_stats={
                    "status": "unavailable",
                    "message": "Redis unavailable. Search itself still works via Elasticsearch.",
                },
            )

        document_titles = {}
        document_ids = [document_id for document_id, _ in top_documents]
        if document_ids:
            try:
                documents = self.document_store.get_documents(document_ids)
                document_titles = {document.id: document.title for document in documents}
            except Exception as exc:
                logger.warning("Elasticsearch lookup for dashboard titles failed: %s", exc)

        return DashboardData(
            top_queries=[
                RankingEntry(key=query, label=query, score=int(score))
                for query, score in top_queries
            ],
            top_documents=[
                RankingEntry(
                    key=document_id,
                    label=document_titles.get(document_id, document_id),
                    score=int(score),
                    detail_url=f"/documents/{document_id}",
                )
                for document_id, score in top_documents
            ],
            recent_events=recent_events,
            cache_stats={
                "status": "ok",
                "cached_query_count": cache_count,
                "ttl_seconds": self.cache_ttl_seconds,
            },
            analytics_available=True,
        )

