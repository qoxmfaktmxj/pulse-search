from __future__ import annotations

import json
from typing import Any

from kafka import KafkaConsumer, KafkaProducer
from kafka.admin import KafkaAdminClient, NewTopic
from kafka.errors import NoBrokersAvailable, TopicAlreadyExistsError

from shared.config import Settings
from shared.models import SearchClickedEvent, SearchPerformedEvent


def ensure_topics(settings: Settings) -> None:
    admin_client = KafkaAdminClient(
        bootstrap_servers=settings.kafka_bootstrap_servers,
        client_id="pulse-search-admin",
    )
    try:
        existing_topics = set(admin_client.list_topics())
        topics_to_create = []
        for topic_name in (settings.search_topic, settings.click_topic):
            if topic_name not in existing_topics:
                topics_to_create.append(
                    NewTopic(
                        name=topic_name,
                        num_partitions=1,
                        replication_factor=1,
                    )
                )
        if topics_to_create:
            admin_client.create_topics(new_topics=topics_to_create, validate_only=False)
    except TopicAlreadyExistsError:
        return
    finally:
        admin_client.close()


def check_kafka_bootstrap(bootstrap_servers: list[str]) -> tuple[bool, str | None]:
    try:
        admin_client = KafkaAdminClient(
            bootstrap_servers=bootstrap_servers,
            client_id="pulse-search-health",
        )
        admin_client.list_topics()
        admin_client.close()
        return True, None
    except NoBrokersAvailable:
        return False, "Kafka broker unavailable"
    except Exception as exc:
        return False, str(exc)


def build_producer(settings: Settings) -> KafkaProducer:
    return KafkaProducer(
        bootstrap_servers=settings.kafka_bootstrap_servers,
        value_serializer=lambda value: json.dumps(value).encode("utf-8"),
        acks="all",
        retries=3,
        linger_ms=10,
    )


def build_consumer(settings: Settings) -> KafkaConsumer:
    return KafkaConsumer(
        settings.search_topic,
        settings.click_topic,
        bootstrap_servers=settings.kafka_bootstrap_servers,
        value_deserializer=lambda raw: json.loads(raw.decode("utf-8")),
        auto_offset_reset="earliest",
        enable_auto_commit=False,
        max_poll_records=1,
        group_id=settings.kafka_consumer_group,
    )


class KafkaEventPublisher:
    def __init__(self, producer: KafkaProducer, search_topic: str, click_topic: str) -> None:
        self.producer = producer
        self.search_topic = search_topic
        self.click_topic = click_topic

    def publish_search_performed(
        self,
        *,
        query: str,
        page: int,
        page_size: int,
        total_hits: int,
        page_result_count: int,
        from_cache: bool,
    ) -> None:
        event = SearchPerformedEvent(
            query=query,
            page=page,
            page_size=page_size,
            total_hits=total_hits,
            page_result_count=page_result_count,
            from_cache=from_cache,
        )
        self.publish(self.search_topic, event.model_dump(mode="json"))

    def publish_search_clicked(self, *, document_id: str, query: str | None) -> None:
        event = SearchClickedEvent(document_id=document_id, query=query)
        self.publish(self.click_topic, event.model_dump(mode="json"))

    def publish(self, topic: str, payload: dict[str, Any]) -> None:
        future = self.producer.send(topic, payload)
        future.get(timeout=5)

