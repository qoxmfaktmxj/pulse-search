from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache


def _env_int(name: str, default: int) -> int:
    raw_value = os.getenv(name)
    if raw_value is None or raw_value == "":
        return default
    return int(raw_value)


def _env_list(name: str, default: str) -> list[str]:
    raw_value = os.getenv(name, default)
    return [item.strip() for item in raw_value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    app_host: str
    app_port: int
    worker_health_host: str
    worker_health_port: int
    redis_url: str
    elasticsearch_url: str
    kafka_bootstrap_servers: list[str]
    search_index_name: str
    cache_ttl_seconds: int
    search_topic: str
    click_topic: str
    page_size: int
    dashboard_limit: int
    recent_events_limit: int
    kafka_consumer_group: str


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings(
        app_host=os.getenv("APP_HOST", "0.0.0.0"),
        app_port=_env_int("APP_PORT", 8000),
        worker_health_host=os.getenv("WORKER_HEALTH_HOST", "0.0.0.0"),
        worker_health_port=_env_int("WORKER_HEALTH_PORT", 8081),
        redis_url=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
        elasticsearch_url=os.getenv("ELASTICSEARCH_URL", "http://localhost:9200"),
        kafka_bootstrap_servers=_env_list("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"),
        search_index_name=os.getenv("SEARCH_INDEX_NAME", "pulse_documents"),
        cache_ttl_seconds=_env_int("CACHE_TTL_SECONDS", 60),
        search_topic=os.getenv("SEARCH_TOPIC", "search.performed"),
        click_topic=os.getenv("CLICK_TOPIC", "search.clicked"),
        page_size=_env_int("PAGE_SIZE", 10),
        dashboard_limit=_env_int("DASHBOARD_LIMIT", 10),
        recent_events_limit=_env_int("RECENT_EVENTS_LIMIT", 20),
        kafka_consumer_group=os.getenv("KAFKA_CONSUMER_GROUP", "pulse-search-worker"),
    )

