# PulseSearch

PulseSearch는 검색 기능 뒤에서 어떤 일이 벌어지는지 한 번에 보여주기 위해 만든 로컬 데모 앱입니다.  
검색은 Elasticsearch가 처리하고, 같은 검색은 Redis에 잠깐 캐시합니다.  
사용자가 검색하거나 결과를 클릭하면 Kafka로 이벤트를 보내고, 워커가 그 이벤트를 읽어서 인기 검색어와 많이 눌린 문서를 Redis에 집계합니다.  

한마디로 정리하면, "검색 -> 캐시 -> 이벤트 발행 -> 실시간 집계" 흐름을 눈으로 확인할 수 있는 예제입니다.

## 이 앱에서 볼 수 있는 것

- Elasticsearch 기반 full-text 검색
- Redis TTL 캐시
- Kafka 검색/클릭 이벤트 발행
- Kafka consumer 기반 집계 처리
- 인기 검색어 / 상위 클릭 문서 대시보드
- Redis나 Kafka가 잠깐 불안정해도 검색 화면은 최대한 계속 동작하는 처리

## 왜 이런 구성을 썼나

이 프로젝트는 기능 자체보다도 역할 분리가 잘 보이도록 만드는 데 초점을 맞췄습니다.

- `Elasticsearch`: 검색 결과의 원본
- `Redis`: 빠른 캐시와 집계 저장소
- `Kafka`: 사용자 행동 이벤트 전달
- `FastAPI`: 웹 화면과 API를 가장 단순하게 만들기 좋은 선택
- `Jinja2`: 서버 렌더링 UI를 빠르게 구성하기 좋은 선택

화면은 화려하지 않아도 괜찮고, 대신 각 컴포넌트가 왜 필요한지가 분명하게 보이도록 했습니다.

## 사용한 기술

### 애플리케이션
- Python 3.11
- FastAPI
- Jinja2
- Uvicorn

### 데이터 / 메시징
- Elasticsearch 8.x
- Redis 7
- Apache Kafka 3.7 단일 브로커

### 실행 환경
- Docker
- Docker Compose
- Makefile
- pytest

## 서비스 구성

- `app`
  - 검색 페이지, 상세 페이지, 대시보드 제공
  - Elasticsearch에서 검색
  - Redis 캐시 조회/저장
  - Kafka로 이벤트 발행
- `worker`
  - Kafka 이벤트 소비
  - Redis sorted set 집계 갱신
  - 최근 이벤트 기록
  - 워커 헬스 엔드포인트 제공
- `redis`
  - 검색 결과 캐시
  - 인기 검색어 / 상위 클릭 문서 집계 저장
- `elasticsearch`
  - 검색 대상 문서 저장
- `kafka`
  - `search.performed`, `search.clicked` 토픽 운영

## 데이터 흐름

### 검색할 때
1. 사용자가 검색어를 입력합니다.
2. 앱이 Redis에서 같은 검색 결과가 있는지 먼저 확인합니다.
3. 캐시가 없으면 Elasticsearch에서 검색합니다.
4. 결과를 Redis에 TTL로 저장합니다.
5. `search.performed` 이벤트를 Kafka에 발행합니다.

### 결과를 클릭할 때
1. 사용자가 검색 결과를 클릭합니다.
2. 앱이 `search.clicked` 이벤트를 Kafka에 발행합니다.
3. 상세 페이지로 이동합니다.
4. 워커가 클릭 이벤트를 읽어서 Redis 집계를 갱신합니다.

### 대시보드를 볼 때
1. 워커가 쌓아둔 Redis 집계를 읽습니다.
2. 클릭 문서 ID는 Elasticsearch에서 제목을 찾아 붙입니다.
3. 인기 검색어, 상위 클릭 문서, 최근 이벤트를 화면에 보여줍니다.

## Kafka 토픽과 Redis 키

### Kafka 토픽
- `search.performed`
- `search.clicked`

### Redis 키
- `pulse:search_cache:{sha1}`: 검색 결과 캐시
- `pulse:analytics:trending_queries`: 인기 검색어 sorted set
- `pulse:analytics:top_clicked_documents`: 상위 클릭 문서 sorted set
- `pulse:analytics:recent_events`: 최근 이벤트 list

## 화면 구성

- `/`
  - 검색 입력창
  - 페이지네이션
  - 검색 결과 목록
  - 캐시 hit 여부 표시
- `/documents/{id}`
  - 문서 상세 화면
- `/dashboard`
  - 인기 검색어
  - 많이 클릭된 문서
  - 최근 이벤트
  - 캐시 상태
- `/health`
  - 앱 헬스 체크
- `http://localhost:8081/health`
  - 워커 헬스 체크

## 화면 예시

### 검색 결과 화면

`redis` 검색어를 입력했을 때 결과 목록, 응답 시간, 페이지 정보, Redis 캐시 hit 여부를 한 번에 보여줍니다.

![PulseSearch 검색 결과](./docs/screenshots/search-results.png)

### 분석 대시보드

검색 이벤트와 클릭 이벤트가 워커를 거쳐 집계된 뒤, 인기 검색어와 상위 클릭 문서, 최근 이벤트 로그로 정리됩니다.

![PulseSearch 대시보드](./docs/screenshots/dashboard.png)

## 빠르게 실행하기

### 1. 전체 스택 실행

```bash
make up
```

실행 후 접속:
- 앱: [http://localhost:8000](http://localhost:8000)
- 워커 헬스: [http://localhost:8081/health](http://localhost:8081/health)
- Elasticsearch: [http://localhost:9200](http://localhost:9200)

### 2. 샘플 데이터 넣기

```bash
make seed
```

이 명령은 아래 작업을 합니다.

- Elasticsearch 인덱스 재생성
- 샘플 문서 60개 색인
- Redis 캐시 / 분석 키 초기화

### 3. 데모 흐름 실행

```bash
make demo
```

데모 스크립트는 실제로 검색 요청과 클릭 요청을 보내고, 마지막에 대시보드와 헬스 상태를 확인합니다.

### 4. 종료

```bash
make down
```

## 테스트 방법

### 자동 테스트

```bash
make test
```

포함된 테스트:

- `tests/test_search_service.py`
  - 검색 서비스가 캐시를 우선 보는지
  - 캐시가 실패해도 Elasticsearch 검색은 계속 되는지
- `tests/test_analytics.py`
  - Redis 집계 로직이 검색어/클릭 수를 제대로 올리는지
- `tests/test_app_smoke.py`
  - 검색 화면, 클릭 리다이렉트, 대시보드, 헬스 체크가 기본적으로 연결되는지

### 수동 확인

아래 순서로 보면 이 앱이 무엇을 보여주려는지 가장 빨리 이해할 수 있습니다.

1. `make up`
2. `make seed`
3. 브라우저에서 `redis`, `kafka`, `analytics` 같은 검색어를 각각 한 번씩 검색
4. 검색 결과 몇 개를 눌러 상세 페이지로 이동
5. `/dashboard`에서 인기 검색어와 클릭 순위가 바뀌는지 확인
6. 같은 검색어를 다시 입력해서 캐시 hit 표시가 뜨는지 확인

## 프로젝트 구조

```text
app/
  main.py
  routes.py
  dependencies.py
  services/
  templates/
  static/
worker/
  main.py
shared/
  config.py
  elasticsearch_store.py
  analytics.py
  kafka_utils.py
  sample_data.py
scripts/
  wait_for_services.py
  seed.py
  demo.py
tests/
docker-compose.yml
Dockerfile
Makefile
```

## 개발할 때 참고할 점

- 검색 결과의 기준 데이터는 Elasticsearch입니다.
- Redis는 캐시와 집계 저장소 역할만 합니다.
- Kafka는 이벤트 전달만 담당합니다.
- 앱은 Redis나 Kafka가 잠깐 내려가도 검색/상세 페이지 자체는 최대한 유지하도록 구현했습니다.
- 반대로 Elasticsearch가 내려가면 검색 기능은 의미가 없기 때문에 앱 헬스에서 필수 의존성으로 봅니다.

## 문제 생겼을 때 먼저 볼 것

### 앱이 안 뜰 때

```bash
docker compose ps
docker compose logs app
```

### 검색이 안 될 때

```bash
docker compose logs elasticsearch
```

그리고 필요하면 아래도 같이 확인합니다.

```bash
curl http://localhost:8000/health
curl http://localhost:9200/_cluster/health
```

### 대시보드가 비어 있을 때

```bash
docker compose logs worker
docker compose logs redis
```

워커가 이벤트를 아직 처리하지 않았거나, Redis가 비어 있을 가능성이 큽니다.

### 캐시가 안 보일 때

- 캐시 TTL은 기본 60초입니다.
- 너무 늦게 확인하면 키가 이미 만료됐을 수 있습니다.

## 일부러 단순하게 둔 부분

- 인증 없음
- 권한 처리 없음
- Kafka 멀티 브로커 없음
- Elasticsearch 고급 튜닝 없음
- 운영용 재처리 전략 없음

이 저장소는 운영 제품이 아니라, 각 기술이 어떤 자리에서 쓰이는지를 설명하기 위한 데모에 가깝습니다.
