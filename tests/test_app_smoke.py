from __future__ import annotations

from fastapi.testclient import TestClient

from app.dependencies import AppServices
from app.main import create_app
from shared.config import get_settings
from shared.models import DashboardData, Document, RankingEntry, SearchHit, SearchResponse


class StubSearchService:
    def search(self, query: str, page: int, page_size: int) -> SearchResponse:
        return SearchResponse(
            query=query,
            page=page,
            page_size=page_size,
            total=1,
            items=[
                SearchHit(
                    id="doc-001",
                    title="Redis Cache Guide",
                    summary="search smoke result",
                    category="Caching",
                    score=5.0,
                )
            ],
            took_ms=9,
            from_cache=False,
        )


class StubDocumentService:
    def __init__(self) -> None:
        self.clicked: list[tuple[str, str | None]] = []

    def get_document(self, document_id: str) -> Document | None:
        return Document(
            id=document_id,
            title="Redis Cache Guide",
            summary="document smoke result",
            content="detail body",
            category="Caching",
            tags=["redis", "cache"],
        )

    def record_click(self, document_id: str, query: str | None) -> None:
        self.clicked.append((document_id, query))


class StubDashboardService:
    def get_dashboard_data(self) -> DashboardData:
        return DashboardData(
            top_queries=[RankingEntry(key="redis", label="redis", score=3)],
            top_documents=[
                RankingEntry(
                    key="doc-001",
                    label="Redis Cache Guide",
                    score=2,
                    detail_url="/documents/doc-001",
                )
            ],
            cache_stats={"status": "ok", "cached_query_count": 1, "ttl_seconds": 60},
        )


class StubHealthService:
    def get_status(self) -> tuple[int, dict[str, object]]:
        return 200, {"status": "ok"}


def test_app_smoke_flow() -> None:
    document_service = StubDocumentService()
    services = AppServices(
        settings=get_settings(),
        search_service=StubSearchService(),
        document_service=document_service,
        dashboard_service=StubDashboardService(),
        health_service=StubHealthService(),
    )
    app = create_app(services)

    with TestClient(app) as client:
        home_response = client.get("/")
        search_response = client.get("/?q=redis")
        click_response = client.get(
            "/documents/doc-001/click?query=redis",
            follow_redirects=False,
        )
        dashboard_response = client.get("/dashboard")
        health_response = client.get("/health")

    assert home_response.status_code == 200
    assert "PulseSearch" in home_response.text
    assert search_response.status_code == 200
    assert "Redis Cache Guide" in search_response.text
    assert click_response.status_code == 303
    assert click_response.headers["location"].endswith("/documents/doc-001")
    assert dashboard_response.status_code == 200
    assert "Top Search Queries" in dashboard_response.text
    assert health_response.json()["status"] == "ok"
    assert document_service.clicked == [("doc-001", "redis")]

