# ADR-047: DCA DB 의존성 제거 — BE REST API + asyncio 변수 전환

## 날짜
2026-05-18

## 상태
확정 (구현 완료)

## 배경

초기 구조에서 DCA(`onpremise/embedded/device_control_api`)는 다음과 같이 DB에 직접 접근하고 있었다:
- **MySQL**: section 좌표 조회 (`aiomysql` pool, `section_repo_mysql.py`)
- **Redis**: `person_count` 캐시 (plotter_id별 인원수)

DCA는 운영 시 사외(병원·약국)에 배치되므로 DB와의 직접 연결이 다음 문제를 일으킨다:
- **보안**: 클라우드 MySQL(3306) / Redis(6379) 포트를 외부에서 접근 가능하게 노출해야 함.
- **드라이버 의존성**: DCA가 `aiomysql`, `redis-py` 등을 직접 들고 있어 컨테이너 비대화 + 스키마 변경 시 BE/DCA 양쪽 코드 동시 수정 필요.
- **장애 도메인 혼합**: DB 장애가 DCA 모션 제어 흐름에 직접 영향.

## 결정

### MySQL 직접 접근 제거 — BE REST 호출로 전환
- DCA의 `section_repo_mysql.py` 폐기 → `section_repo_http.py`로 교체.
- section 좌표 조회는 BE의 `GET /api/v1/internal/sections/{section_id}` 호출 (내부 endpoint, 무인증).
- BE 응답: `{section_id, section_no, x_mm, y_mm, z_mm}`.

### Redis 캐시 제거 — asyncio 변수로 통합
- `person_count` Redis 키 폐기.
- `queue_service.py`에서 `dict[str, int]` (plotter_id → count)와 `dict[str, asyncio.Queue]`로 인메모리 보관.
- 단일 프로세스 가정이므로 동시성 충분.

### DCA 환경변수·드라이버 정리
- `.env`에서 `MYSQL_*`, `REDIS_*` 환경변수 제거.
- `aiomysql`, `redis-py` 의존성 완전 제거.
- `BACKEND_URL` 환경변수가 DCA의 외부 의존 채널을 단일화.

## 이유

- **보안**: DB 포트 외부 노출을 제거. 인터넷 접근 가능한 채널은 BE의 HTTPS 한 곳으로 단일화.
- **드라이버 비대화 해소**: DCA 컨테이너에 DB 드라이버 불필요.
- **스키마 변경의 격리**: sections 테이블 스키마가 바뀌어도 BE만 갱신하면 됨. DCA는 BE 응답 컨트랙트만 보면 됨.
- **BE Redis 충돌 확인**: BE가 Redis에서 사용하는 키는 `jwt:blacklist`, `expiry_status:*`, `stock_status:*`로 한정. DCA의 `person_count` 키와 충돌 없음을 grep 검증 후 제거 결정.

## 영향 범위

- `onpremise/embedded/device_control_api/app/repositories/section_repo_http.py` (신규)
- `onpremise/embedded/device_control_api/app/repositories/section_repo_mysql.py` (폐기)
- `onpremise/embedded/device_control_api/app/services/queue_service.py` — asyncio 변수 기반 person_count
- `onpremise/embedded/device_control_api/app/core/config.py` — MYSQL/REDIS 설정 제거, BACKEND_URL 추가
- `onpremise/embedded/device_control_api/app/core/deps.py` — aiomysql pool 빌드 제거
- `backend/app/api/v1/internal.py` — `GET /internal/sections/{section_id}` 핸들러 신규 (+ by-no, by-mapping, CRUD 7종)
- `onpremise/embedded/device_control_api/requirements.txt` — aiomysql/redis 의존성 제거
- `docker-compose.yml` / Jenkins — DCA 환경변수 정리

## 검증

본 ADR은 작성 시점에 이미 구현 완료:
- `section_repo_http.py` 존재 (mysql 버전 부재) — DCA 코드 트리 검증
- `queue_service.py`에 `self._queues: dict[str, asyncio.Queue]` + person_count asyncio 변수 패턴 확인 — Redis 호출 없음
- BE `GET /internal/sections/{section_id}` 엔드포인트 동작 — `04_api_endpoints.md` 등록됨

## 폐기 처리
- `section_repo_mysql.py` 삭제됨 (`feature/dca-db-removal` 브랜치에 보존되지 않음 — 단순 삭제)
- DCA Redis `person_count:*` 키 — 운영 Redis에서 정리 (별도 작업)
