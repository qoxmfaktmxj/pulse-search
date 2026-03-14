from __future__ import annotations

from urllib.parse import quote_plus

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

from app.dependencies import AppServices, get_services
from shared.models import SearchResponse

router = APIRouter()

EXAMPLE_QUERIES = [
    "redis",
    "kafka",
    "elasticsearch",
    "analytics",
    "fallback",
]


@router.get("/", response_class=HTMLResponse, name="home")
def home(
    request: Request,
    q: str = Query(default=""),
    page: int = Query(default=1, ge=1),
    services: AppServices = Depends(get_services),
) -> HTMLResponse:
    if q.strip():
        results = services.search_service.search(
            query=q,
            page=page,
            page_size=services.settings.page_size,
        )
    else:
        results = SearchResponse(
            query="",
            page=1,
            page_size=services.settings.page_size,
            total=0,
            items=[],
        )

    page_numbers = list(range(1, results.page_count + 1)) if results.page_count else []
    return request.app.state.templates.TemplateResponse(
        request=request,
        name="search.html",
        context={
            "results": results,
            "encoded_query": quote_plus(results.query) if results.query else "",
            "page_numbers": page_numbers,
            "example_queries": EXAMPLE_QUERIES,
        },
    )


@router.get("/documents/{document_id}", response_class=HTMLResponse, name="document_detail")
def document_detail(
    document_id: str,
    request: Request,
    services: AppServices = Depends(get_services),
) -> HTMLResponse:
    document = services.document_service.get_document(document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    return request.app.state.templates.TemplateResponse(
        request=request,
        name="document.html",
        context={
            "document": document,
        },
    )


@router.get("/documents/{document_id}/click", name="track_document_click")
def track_document_click(
    document_id: str,
    request: Request,
    query: str | None = Query(default=None),
    services: AppServices = Depends(get_services),
) -> RedirectResponse:
    services.document_service.record_click(document_id=document_id, query=query)
    target_url = request.url_for("document_detail", document_id=document_id)
    return RedirectResponse(target_url, status_code=303)


@router.get("/dashboard", response_class=HTMLResponse, name="dashboard")
def dashboard(
    request: Request,
    services: AppServices = Depends(get_services),
) -> HTMLResponse:
    dashboard_data = services.dashboard_service.get_dashboard_data()
    return request.app.state.templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "dashboard": dashboard_data,
        },
    )


@router.get("/health", name="health")
def health(services: AppServices = Depends(get_services)) -> JSONResponse:
    http_status, payload = services.health_service.get_status()
    return JSONResponse(payload, status_code=http_status)
