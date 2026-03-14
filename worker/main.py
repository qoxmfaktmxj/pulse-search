from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone

from redis import Redis

from shared.analytics import AnalyticsStore
from shared.config import Settings, get_settings
from shared.health_server import start_health_server
from shared.kafka_utils import build_consumer, check_kafka_bootstrap, ensure_topics

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("pulse-worker")
logging.getLogger("kafka").setLevel(logging.WARNING)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class WorkerStatus:
    settings: Settings
    redis_client: Redis
    started_at: str = field(default_factory=utc_now_iso)
    processed_count: int = 0
    last_processed_at: str | None = None
    last_error: str | None = None
    running: bool = False

    def snapshot(self) -> dict[str, object]:
        kafka_ok, kafka_error = check_kafka_bootstrap(self.settings.kafka_bootstrap_servers)
        redis_ok, redis_error = self._check_redis()
        status = "ok" if self.running and kafka_ok and redis_ok else "degraded"
        return {
            "status": status,
            "http_status": 200 if self.running and kafka_ok and redis_ok else 503,
            "started_at": self.started_at,
            "processed_count": self.processed_count,
            "last_processed_at": self.last_processed_at,
            "last_error": self.last_error,
            "components": {
                "kafka": {"ok": kafka_ok, "error": kafka_error},
                "redis": {"ok": redis_ok, "error": redis_error},
            },
        }

    def _check_redis(self) -> tuple[bool, str | None]:
        try:
            self.redis_client.ping()
            return True, None
        except Exception as exc:
            return False, str(exc)


def process_message(
    *,
    topic: str,
    payload: dict[str, object],
    analytics_store: AnalyticsStore,
    settings: Settings,
) -> None:
    if topic == settings.search_topic:
        analytics_store.record_search(str(payload.get("query", "")), payload)
        return

    if topic == settings.click_topic:
        document_id = str(payload.get("document_id", "")).strip()
        if document_id:
            analytics_store.record_click(document_id, payload)
        return

    logger.warning("Unknown topic received: %s", topic)


def main() -> int:
    settings = get_settings()
    redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
    analytics_store = AnalyticsStore(redis_client, recent_events_limit=settings.recent_events_limit)
    status = WorkerStatus(settings=settings, redis_client=redis_client)
    health_server = start_health_server(
        settings.worker_health_host,
        settings.worker_health_port,
        status.snapshot,
    )
    consumer = None

    try:
        ensure_topics(settings)
        consumer = build_consumer(settings)
        status.running = True
        logger.info("Worker started. Waiting for events...")

        while True:
            polled_records = consumer.poll(timeout_ms=1000, max_records=1)
            if not polled_records:
                continue

            for _, messages in polled_records.items():
                for message in messages:
                    try:
                        process_message(
                            topic=message.topic,
                            payload=message.value,
                            analytics_store=analytics_store,
                            settings=settings,
                        )
                        consumer.commit()
                        status.processed_count += 1
                        status.last_processed_at = utc_now_iso()
                        status.last_error = None
                    except Exception as exc:
                        status.last_error = str(exc)
                        logger.warning("Failed to process message: %s", exc)
                        time.sleep(2)
    except KeyboardInterrupt:
        logger.info("Worker interrupted and shutting down.")
    finally:
        status.running = False
        health_server.shutdown()
        if consumer is not None:
            consumer.close()
        redis_client.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
