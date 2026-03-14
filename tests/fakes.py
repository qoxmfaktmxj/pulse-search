from __future__ import annotations

import fnmatch
from typing import Any

from shared.models import Document, SearchHit, SearchResponse


class FakeCache:
    def __init__(
        self,
        preset: dict[tuple[str, int, int], SearchResponse] | None = None,
        *,
        fail_on_get: bool = False,
        fail_on_set: bool = False,
    ) -> None:
        self.store = preset or {}
        self.fail_on_get = fail_on_get
        self.fail_on_set = fail_on_set

    def get(self, query: str, page: int, page_size: int) -> SearchResponse | None:
        if self.fail_on_get:
            raise RuntimeError("cache get failed")
        return self.store.get((query, page, page_size))

    def set(self, query: str, page: int, page_size: int, response: SearchResponse) -> None:
        if self.fail_on_set:
            raise RuntimeError("cache set failed")
        self.store[(query, page, page_size)] = response


class FakePublisher:
    def __init__(self, *, fail_search: bool = False, fail_click: bool = False) -> None:
        self.fail_search = fail_search
        self.fail_click = fail_click
        self.search_events: list[dict[str, Any]] = []
        self.click_events: list[dict[str, Any]] = []

    def publish_search_performed(self, **payload: Any) -> None:
        if self.fail_search:
            raise RuntimeError("search publish failed")
        self.search_events.append(payload)

    def publish_search_clicked(self, **payload: Any) -> None:
        if self.fail_click:
            raise RuntimeError("click publish failed")
        self.click_events.append(payload)


class FakeDocumentStore:
    def __init__(
        self,
        *,
        search_hits: dict[str, list[SearchHit]] | None = None,
        documents: dict[str, Document] | None = None,
    ) -> None:
        self.search_hits = search_hits or {}
        self.documents = documents or {}
        self.search_calls: list[tuple[str, int, int]] = []

    def search(self, query: str, page: int, page_size: int) -> tuple[list[SearchHit], int, int]:
        self.search_calls.append((query, page, page_size))
        hits = self.search_hits.get(query, [])
        start = max(page - 1, 0) * page_size
        end = start + page_size
        return hits[start:end], len(hits), 11

    def get_document(self, document_id: str) -> Document | None:
        return self.documents.get(document_id)

    def get_documents(self, document_ids: list[str]) -> list[Document]:
        return [self.documents[document_id] for document_id in document_ids if document_id in self.documents]


class InMemoryRedis:
    def __init__(self) -> None:
        self.strings: dict[str, str] = {}
        self.sorted_sets: dict[str, dict[str, float]] = {}
        self.lists: dict[str, list[str]] = {}

    def get(self, key: str) -> str | None:
        return self.strings.get(key)

    def setex(self, key: str, ttl_seconds: int, value: str) -> None:
        self.strings[key] = value

    def ping(self) -> bool:
        return True

    def zincrby(self, key: str, amount: float, member: str) -> None:
        bucket = self.sorted_sets.setdefault(key, {})
        bucket[member] = bucket.get(member, 0.0) + amount

    def zrevrange(self, key: str, start: int, end: int, withscores: bool = False) -> list[Any]:
        ordered_items = sorted(
            self.sorted_sets.get(key, {}).items(),
            key=lambda item: (-item[1], item[0]),
        )
        sliced = ordered_items[start:] if end == -1 else ordered_items[start : end + 1]
        if withscores:
            return sliced
        return [member for member, _ in sliced]

    def lpush(self, key: str, value: str) -> None:
        bucket = self.lists.setdefault(key, [])
        bucket.insert(0, value)

    def ltrim(self, key: str, start: int, end: int) -> None:
        bucket = self.lists.setdefault(key, [])
        self.lists[key] = bucket[start:] if end == -1 else bucket[start : end + 1]

    def lrange(self, key: str, start: int, end: int) -> list[str]:
        bucket = self.lists.get(key, [])
        return bucket[start:] if end == -1 else bucket[start : end + 1]

    def scan_iter(self, match: str | None = None):
        keys = list(self.strings.keys()) + list(self.sorted_sets.keys()) + list(self.lists.keys())
        for key in dict.fromkeys(keys):
            if match is None or fnmatch.fnmatch(key, match):
                yield key

    def delete(self, *keys: str) -> None:
        for key in keys:
            self.strings.pop(key, None)
            self.sorted_sets.pop(key, None)
            self.lists.pop(key, None)
