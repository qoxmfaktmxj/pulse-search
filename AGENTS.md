# AGENTS.md

이 저장소에서 Codex가 작업할 때는 아래 규칙을 우선합니다.

## 작업 원칙

- 항상 현재 코드와 실행 흐름을 먼저 확인하고 추측하지 않습니다.
- 요청과 직접 관련 없는 리팩토링은 하지 않습니다.
- 변경은 가능한 한 작은 단위로 나눠서 진행합니다.
- 새 의존성 추가는 정말 필요한 경우에만 합니다.
- 코드 수정 후에는 가능한 범위에서 테스트, 헬스체크, 실행 검증을 먼저 시도합니다.

## 저장소 구조

- `app/`: FastAPI 웹 앱과 Jinja2 템플릿
- `worker/`: Kafka consumer와 워커 헬스 서버
- `shared/`: 설정, 모델, Elasticsearch/Redis/Kafka 공용 로직
- `scripts/`: wait, seed, demo 같은 운영 스크립트
- `tests/`: 단위 테스트와 스모크 테스트

## 실행 규칙

- 기본 실행 순서:
  1. `make up`
  2. `make seed`
  3. `make demo`
  4. 필요 시 `make test`
- 로컬 스택은 반드시 `docker-compose.yml` 기준으로 맞춥니다.
- 앱 기본 URL은 `http://localhost:8000`, 워커 헬스 URL은 `http://localhost:8081/health`입니다.

## 구현 규칙

- 검색 결과의 진실 원본은 Elasticsearch입니다.
- 검색 캐시는 Redis TTL 키를 사용합니다.
- 검색 이벤트 토픽은 `search.performed`, 클릭 이벤트 토픽은 `search.clicked`입니다.
- 워커는 Kafka 이벤트를 소비해 Redis sorted set을 갱신합니다.
- Redis나 Kafka가 일시적으로 불가해도 앱 검색/상세 페이지는 실패시키지 않습니다.
- 대시보드 데이터가 비어 있더라도 검색 기능을 깨지 않도록 유지합니다.

## 변경 시 주의점

- 검색/클릭 이벤트 payload 형식을 바꾸면 워커와 테스트를 함께 수정합니다.
- Redis 키 이름을 바꾸면 README와 대시보드 설명도 같이 수정합니다.
- Docker Compose 서비스 이름을 바꾸면 Makefile, demo script, README 명령을 함께 갱신합니다.
- 샘플 데이터 개수나 색인 구조를 바꾸면 `scripts/seed.py`와 README의 설명을 같이 수정합니다.

## 검증 우선순위

- 먼저 `make test`
- 그다음 `make seed`
- 마지막으로 브라우저 또는 `make demo`로 검색/클릭/대시보드 흐름 확인
