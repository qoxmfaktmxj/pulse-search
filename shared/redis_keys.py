from __future__ import annotations

import hashlib


SEARCH_CACHE_PREFIX = "pulse:search_cache:"
TRENDING_QUERIES_KEY = "pulse:analytics:trending_queries"
TOP_CLICKED_DOCUMENTS_KEY = "pulse:analytics:top_clicked_documents"
RECENT_EVENTS_KEY = "pulse:analytics:recent_events"


def search_cache_prefix() -> str:
    return SEARCH_CACHE_PREFIX


def search_cache_key(query: str, page: int, page_size: int) -> str:
    normalized_query = " ".join(query.strip().lower().split())
    raw_key = f"{normalized_query}|{page}|{page_size}"
    return f"{SEARCH_CACHE_PREFIX}{hashlib.sha1(raw_key.encode('utf-8')).hexdigest()}"

