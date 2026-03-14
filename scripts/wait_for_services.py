from __future__ import annotations

import argparse
import time

import requests
from redis import Redis

from shared.config import Settings, get_settings
from shared.kafka_utils import check_kafka_bootstrap


def check_elasticsearch(settings: Settings) -> tuple[bool, str | None]:
    try:
        response = requests.get(
            f"{settings.elasticsearch_url}/_cluster/health",
            timeout=3,
        )
        response.raise_for_status()
        return True, None
    except Exception as exc:
        return False, str(exc)


def check_redis(settings: Settings) -> tuple[bool, str | None]:
    client = Redis.from_url(settings.redis_url, decode_responses=True)
    try:
        client.ping()
        return True, None
    except Exception as exc:
        return False, str(exc)
    finally:
        client.close()


def check_kafka(settings: Settings) -> tuple[bool, str | None]:
    return check_kafka_bootstrap(settings.kafka_bootstrap_servers)


CHECKERS = {
    "elasticsearch": check_elasticsearch,
    "redis": check_redis,
    "kafka": check_kafka,
}


def wait_for_services(
    settings: Settings,
    required_services: list[str],
    optional_services: list[str],
    timeout: int,
    interval: int,
) -> bool:
    deadline = time.time() + timeout

    while time.time() < deadline:
        missing_required: list[str] = []

        for service_name in required_services:
            ok, error = CHECKERS[service_name](settings)
            if ok:
                print(f"[wait] {service_name} ready")
            else:
                print(f"[wait] {service_name} not ready: {error}")
                missing_required.append(service_name)

        for service_name in optional_services:
            ok, error = CHECKERS[service_name](settings)
            if ok:
                print(f"[wait] optional {service_name} ready")
            else:
                print(f"[wait] optional {service_name} not ready yet: {error}")

        if not missing_required:
            return True

        time.sleep(interval)

    return False


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Wait for local services")
    parser.add_argument("--services", nargs="+", required=True)
    parser.add_argument("--optional", nargs="*", default=[])
    parser.add_argument("--timeout", type=int, default=60)
    parser.add_argument("--interval", type=int, default=3)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    settings = get_settings()
    ready = wait_for_services(
        settings=settings,
        required_services=args.services,
        optional_services=args.optional,
        timeout=args.timeout,
        interval=args.interval,
    )
    if ready:
        return 0

    print("[wait] timeout reached")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

