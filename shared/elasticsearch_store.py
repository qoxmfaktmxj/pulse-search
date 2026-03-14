from __future__ import annotations

from elastic_transport import ApiError
from elasticsearch import Elasticsearch, NotFoundError, helpers

from shared.models import Document, SearchHit


class ElasticsearchDocumentStore:
    def __init__(self, client: Elasticsearch, index_name: str) -> None:
        self.client = client
        self.index_name = index_name

    def ensure_index(self, recreate: bool = False) -> None:
        index_exists = self.client.indices.exists(index=self.index_name)

        if recreate and index_exists:
            self.client.indices.delete(index=self.index_name)
            index_exists = False

        if index_exists:
            return

        try:
            self.client.indices.create(
                index=self.index_name,
                settings={
                    "number_of_shards": 1,
                    "number_of_replicas": 0,
                },
                mappings={
                    "properties": {
                        "title": {"type": "text"},
                        "summary": {"type": "text"},
                        "content": {"type": "text"},
                        "category": {"type": "keyword"},
                        "tags": {
                            "type": "text",
                            "fields": {"keyword": {"type": "keyword"}},
                        },
                    }
                },
            )
        except ApiError as exc:
            if getattr(exc, "error", "") != "resource_already_exists_exception":
                raise

    def bulk_index(self, documents: list[Document]) -> None:
        actions = [
            {
                "_index": self.index_name,
                "_id": document.id,
                "_source": document.model_dump(mode="json", exclude={"id"}),
            }
            for document in documents
        ]
        helpers.bulk(self.client, actions)
        self.client.indices.refresh(index=self.index_name)

    def search(
        self,
        query: str,
        page: int,
        page_size: int,
    ) -> tuple[list[SearchHit], int, int | None]:
        start = max(page - 1, 0) * page_size
        response = self.client.search(
            index=self.index_name,
            body={
                "from": start,
                "size": page_size,
                "query": {
                    "multi_match": {
                        "query": query,
                        "fields": ["title^3", "summary^2", "content", "tags^2"],
                        "fuzziness": "AUTO",
                    }
                },
            },
        )
        raw_hits = response["hits"]["hits"]
        total_hits = response["hits"]["total"]["value"]
        hits = [
            SearchHit(
                id=hit["_id"],
                title=hit["_source"]["title"],
                summary=hit["_source"]["summary"],
                category=hit["_source"]["category"],
                score=hit.get("_score"),
            )
            for hit in raw_hits
        ]
        return hits, total_hits, response.get("took")

    def get_document(self, document_id: str) -> Document | None:
        try:
            response = self.client.get(index=self.index_name, id=document_id)
        except NotFoundError:
            return None
        return Document(id=response["_id"], **response["_source"])

    def get_documents(self, document_ids: list[str]) -> list[Document]:
        if not document_ids:
            return []

        response = self.client.mget(index=self.index_name, ids=document_ids)
        documents: list[Document] = []
        for item in response["docs"]:
            if not item.get("found"):
                continue
            documents.append(Document(id=item["_id"], **item["_source"]))
        return documents
