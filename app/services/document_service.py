from __future__ import annotations

import logging
from typing import Any

from shared.models import Document

logger = logging.getLogger(__name__)


class DocumentService:
    def __init__(self, document_store: Any, publisher: Any) -> None:
        self.document_store = document_store
        self.publisher = publisher

    def get_document(self, document_id: str) -> Document | None:
        return self.document_store.get_document(document_id)

    def record_click(self, document_id: str, query: str | None) -> None:
        try:
            self.publisher.publish_search_clicked(document_id=document_id, query=query)
        except Exception as exc:
            logger.warning("Kafka click event publish failed: %s", exc)

