from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Document(BaseModel):
    id: str
    title: str
    summary: str
    content: str
    category: str
    tags: list[str] = Field(default_factory=list)


class SearchHit(BaseModel):
    id: str
    title: str
    summary: str
    category: str
    score: float | None = None


class SearchResponse(BaseModel):
    query: str
    page: int
    page_size: int
    total: int
    items: list[SearchHit] = Field(default_factory=list)
    took_ms: int | None = None
    from_cache: bool = False

    @property
    def page_count(self) -> int:
        if self.total == 0:
            return 0
        return (self.total + self.page_size - 1) // self.page_size


class SearchPerformedEvent(BaseModel):
    query: str
    page: int
    page_size: int
    total_hits: int
    page_result_count: int
    from_cache: bool
    occurred_at: datetime = Field(default_factory=utc_now)


class SearchClickedEvent(BaseModel):
    document_id: str
    query: str | None = None
    occurred_at: datetime = Field(default_factory=utc_now)


class RankingEntry(BaseModel):
    key: str
    label: str
    score: int
    detail_url: str | None = None


class EventRecord(BaseModel):
    topic: str
    payload: dict[str, Any]
    occurred_at: datetime


class DashboardData(BaseModel):
    top_queries: list[RankingEntry] = Field(default_factory=list)
    top_documents: list[RankingEntry] = Field(default_factory=list)
    recent_events: list[EventRecord] = Field(default_factory=list)
    cache_stats: dict[str, Any] = Field(default_factory=dict)
    analytics_available: bool = True

