from __future__ import annotations

from shared.models import Document


TOPIC_BLUEPRINTS = [
    {
        "category": "Search",
        "keyword": "elasticsearch",
        "headline": "relevance tuning",
        "audience": "product teams",
        "tags": ["elasticsearch", "relevance", "search"],
    },
    {
        "category": "Caching",
        "keyword": "redis",
        "headline": "cache hit strategy",
        "audience": "backend teams",
        "tags": ["redis", "cache", "latency"],
    },
    {
        "category": "Streaming",
        "keyword": "kafka",
        "headline": "event pipeline",
        "audience": "platform teams",
        "tags": ["kafka", "streaming", "events"],
    },
    {
        "category": "Analytics",
        "keyword": "dashboard",
        "headline": "search analytics",
        "audience": "operations teams",
        "tags": ["analytics", "dashboard", "ranking"],
    },
    {
        "category": "Commerce",
        "keyword": "product discovery",
        "headline": "catalog search",
        "audience": "commerce teams",
        "tags": ["products", "catalog", "search"],
    },
    {
        "category": "Editorial",
        "keyword": "content search",
        "headline": "article discovery",
        "audience": "media teams",
        "tags": ["content", "articles", "search"],
    },
    {
        "category": "Reliability",
        "keyword": "fallback",
        "headline": "graceful degradation",
        "audience": "SRE teams",
        "tags": ["reliability", "fallback", "operations"],
    },
    {
        "category": "Performance",
        "keyword": "latency",
        "headline": "fast responses",
        "audience": "frontend teams",
        "tags": ["latency", "performance", "ux"],
    },
    {
        "category": "Recommendations",
        "keyword": "trending",
        "headline": "popular queries",
        "audience": "growth teams",
        "tags": ["trending", "ranking", "growth"],
    },
    {
        "category": "Operations",
        "keyword": "monitoring",
        "headline": "service health",
        "audience": "support teams",
        "tags": ["monitoring", "health", "support"],
    },
]


def build_sample_documents() -> list[Document]:
    documents: list[Document] = []
    counter = 1

    for blueprint in TOPIC_BLUEPRINTS:
        for variant in range(1, 7):
            doc_id = f"doc-{counter:03d}"
            title = (
                f"{blueprint['keyword'].title()} {blueprint['headline'].title()} "
                f"Guide {variant}"
            )
            summary = (
                f"{blueprint['audience']}를 위한 {blueprint['keyword']} 실전 메모. "
                f"PulseSearch 데모에서 검색, 캐시, 이벤트 흐름을 설명합니다."
            )
            content = (
                f"{title}는 {blueprint['audience']}가 이해하기 쉬운 예시 문서입니다. "
                f"본문에는 {blueprint['keyword']}, {blueprint['headline']}, "
                f"redis cache, kafka analytics, elasticsearch query 같은 키워드를 반복해 "
                "검색 정확도를 높였습니다. 문서 클릭과 검색 이벤트가 어떻게 집계되고 "
                "대시보드에 반영되는지 설명하며, 로컬 개발 환경에서 재현 가능한 절차도 포함합니다."
            )
            documents.append(
                Document(
                    id=doc_id,
                    title=title,
                    summary=summary,
                    content=content,
                    category=blueprint["category"],
                    tags=blueprint["tags"] + [f"variant-{variant}"],
                )
            )
            counter += 1

    return documents

