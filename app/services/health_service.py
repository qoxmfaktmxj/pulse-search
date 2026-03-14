from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from shared.config import Settings
from shared.kafka_utils import check_kafka_bootstrap


class AppHealthService:
    def __init__(
        self,
        settings: Settings,
        elasticsearch_client: Any,
        redis_client: Any,
    ) -> None:
        self.settings = settings
        self.elasticsearch_client = elasticsearch_client
        self.redis_client = redis_client

    def get_status(self) -> tuple[int, dict[str, object]]:
        elasticsearch_ok, elasticsearch_error = self._check_elasticsearch()
        redis_ok, redis_error = self._check_redis()
        kafka_ok, kafka_error = check_kafka_bootstrap(self.settings.kafka_bootstrap_servers)

        status = "ok"
        if not elasticsearch_ok:
            status = "down"
        elif not redis_ok or not kafka_ok:
            status = "degraded"

        http_status = 200 if elasticsearch_ok else 503
        payload = {
            "status": status,
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "components": {
                "elasticsearch": {
                    "required": True,
                    "ok": elasticsearch_ok,
                    "error": elasticsearch_error,
                },
                "redis": {
                    "required": False,
                    "ok": redis_ok,
                    "error": redis_error,
                },
                "kafka": {
                    "required": False,
                    "ok": kafka_ok,
                    "error": kafka_error,
                },
            },
        }
        return http_status, payload

    def _check_elasticsearch(self) -> tuple[bool, str | None]:
        try:
            return bool(self.elasticsearch_client.ping()), None
        except Exception as exc:
            return False, str(exc)

    def _check_redis(self) -> tuple[bool, str | None]:
        try:
            self.redis_client.ping()
            return True, None
        except Exception as exc:
            return False, str(exc)

