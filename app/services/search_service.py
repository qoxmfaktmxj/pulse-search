from __future__ import annotations

import logging
from typing import Any

from shared.models import SearchResponse

logger = logging.getLogger(__name__)


class SearchService:
    def __init__(self, document_store: Any, cache: Any, publisher: Any) -> None:
        self.document_store = document_store
        self.cache = cache
        self.publisher = publisher

    def search(self, query: str, page: int, page_size: int) -> SearchResponse:
        normalized_query = query.strip()
        page = max(page, 1)

        if not normalized_query:
            return SearchResponse(query="", page=1, page_size=page_size, total=0, items=[])

        cached_response = None
        try:
            cached_response = self.cache.get(normalized_query, page, page_size)
        except Exception as exc:
            logger.warning("Redis cache read failed: %s", exc)

        if cached_response is not None:
            response = cached_response.model_copy(update={"from_cache": True})
            self._publish_event(response)
            return response

        hits, total_hits, took_ms = self.document_store.search(normalized_query, page, page_size)
        response = SearchResponse(
            query=normalized_query,
            page=page,
            page_size=page_size,
            total=total_hits,
            items=hits,
            took_ms=took_ms,
            from_cache=False,
        )

        try:
            self.cache.set(normalized_query, page, page_size, response)
        except Exception as exc:
            logger.warning("Redis cache write failed: %s", exc)

        self._publish_event(response)
        return response

    def _publish_event(self, response: SearchResponse) -> None:
        try:
            self.publisher.publish_search_performed(
                query=response.query,
                page=response.page,
                page_size=response.page_size,
                total_hits=response.total,
                page_result_count=len(response.items),
                from_cache=response.from_cache,
            )
        except Exception as exc:
            logger.warning("Kafka search event publish failed: %s", exc)

