from __future__ import annotations

import time

import requests


def wait_for_http(url: str, timeout: int = 90) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            response = requests.get(url, timeout=5)
            if response.ok:
                return
        except requests.RequestException:
            pass
        time.sleep(2)
    raise RuntimeError(f"Timed out waiting for {url}")


def main() -> int:
    base_url = "http://app:8000"
    worker_url = "http://worker:8081/health"

    wait_for_http(f"{base_url}/health")
    wait_for_http(worker_url)

    session = requests.Session()

    search_urls = [
        f"{base_url}/?q=redis",
        f"{base_url}/?q=kafka",
        f"{base_url}/?q=analytics",
        f"{base_url}/?q=redis&page=2",
    ]
    for url in search_urls:
        response = session.get(url, timeout=10)
        response.raise_for_status()
        print(f"Visited {url} -> {response.status_code}")

    click_urls = [
        f"{base_url}/documents/doc-007/click?query=redis",
        f"{base_url}/documents/doc-013/click?query=kafka",
        f"{base_url}/documents/doc-019/click?query=analytics",
    ]
    for url in click_urls:
        response = session.get(url, timeout=10, allow_redirects=False)
        if response.status_code != 303:
            raise RuntimeError(f"Unexpected click redirect response: {response.status_code}")
        print(f"Clicked {url} -> {response.status_code}")

    time.sleep(4)

    dashboard_response = session.get(f"{base_url}/dashboard", timeout=10)
    dashboard_response.raise_for_status()

    app_health = session.get(f"{base_url}/health", timeout=10).json()
    worker_health = session.get(worker_url, timeout=10).json()

    print("App health:", app_health["status"])
    print("Worker health:", worker_health["status"])
    print("Dashboard snippet:")
    print(dashboard_response.text[:700])

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

