# ADR-045: MongoDB → MySQL 동기화 — Post-MVP로 보류

## 날짜
2026-05-17

## 상태
확정 (Post-MVP 보류)

## 배경

스캔 결과·재고 이벤트의 저장처가 두 갈래로 나뉜다:
- **MongoDB**: `scan_items` / `scan_sessions` / `inventory_events` / `batches` — 풍부한 SSS 응답 필드를 그대로 보존하기 좋음 (스키마 유연).
- **MySQL**: 정형 데이터(`sections`, `skus`, `users`) — 관계형 쿼리·집계에 강함.

운영 단계에서 *어떤 데이터를 어디에 두느냐*가 흔들리지 않으려면 동기화 전략이 필요한지, 또는 그대로 분리 유지할지 결정해야 했다.

특히 일부 운영 도구·관리자 화면에서 MySQL 기반 단순 조회를 선호한다면 MongoDB의 `scan_logs` 등을 MySQL에 미러링하는 흐름이 고려됨 (MongoDB Replica Set Change Stream 기반, ADR-008 인프라 활용).

## 결정

### MongoDB 풍부 저장 우선, 동기화는 Post-MVP
- E2E 안정화 이전 단계에서는 **MongoDB에 풍부하게 저장하는 데 집중**.
- `scan_items` / `scan_sessions`에 SSS 응답 원본 필드(visual_column_summary, label_bbox, save_status 등) **전부 보존**.
- MySQL로의 미러링 동기화는 **Post-MVP**로 미룬다.

### Change Stream 핸들러 추가 보류
- `backend/app/core/changestream.py`의 핸들러 구독 대상을 현재 수준(`inventory_events`, `batches`, `alerts`)으로 유지.
- `scan_logs` 등 추가 동기화 핸들러는 본 ADR로 보류.
- 인프라(MongoDB Replica Set + Change Stream, ADR-008)는 이미 갖춰져 있으므로 향후 활성화 시 빠르게 추가 가능.

### MongoDB 단독 응답
- 스캔 결과 조회 API(`/monitoring/scan-logs` 등)는 MongoDB에서 직접 조회.
- MySQL `scan_logs` 같은 미러링 테이블은 도입하지 않음.

## 이유

- **풍부 저장 우선**: SSS 응답 필드는 운영 시 디버깅·재현·분석에 가치가 큼. 동기화 시 일부 필드 손실 위험을 감수하기보다 원본 보존이 안전.
- **E2E 안정화 우선순위**: MVP 단계에서는 스캔·재고·알림 E2E 흐름의 안정화가 핵심. 동기화는 단순 부가 가치.
- **동기화 도입 시점은 운영 흐름 확정 후**: 어떤 데이터가 자주 MySQL 기반으로 조회되는지가 명확해진 다음에 미러링 대상을 정해야 의미 있음.
- **인프라는 준비됨**: ADR-008 Replica Set + Change Stream이 이미 운영 중이라 향후 활성화는 핸들러 추가만으로 가능.

## 영향 범위

- `backend/app/core/changestream.py` — 현 핸들러 그대로 유지 (`scan_logs` 등 추가 없음)
- MongoDB 컬렉션 — `scan_items`/`scan_sessions`에 원본 필드 보존 (스키마 유연성 활용)
- `/monitoring/scan-logs` 등 조회 엔드포인트 — MongoDB 직접 조회
- ADR-008 (Replica Set + Change Stream) — 본 ADR의 인프라 전제

## Post-MVP 검토 트리거

다음 중 하나가 발생하면 본 ADR을 재검토:
- 관리자 화면에서 MySQL 기반 스캔 이력 조회 요구가 빈번해질 때
- MongoDB 단독 조회 성능 한계가 운영에 영향
- BI·외부 분석 도구가 MySQL 기반 접근만 지원해 미러링 필수일 때
- 데이터 보존·아카이브 정책상 MySQL 필요할 때

## 관계
- ADR-008 (MongoDB Replica Set Change Stream) → 본 ADR의 인프라 전제
- ADR-041 (재고 절대값 reconcile) → MongoDB `inventory_events` 절대값 기반 → 동기화 시 그대로 미러링 가능
- ADR-044 (batch 단위) → MongoDB `batches` 풍부 저장 정합
