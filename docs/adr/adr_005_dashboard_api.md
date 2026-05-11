# ADR-005: 대시보드 API 비동기 분리 (/dashboard/*)

- **상태**: 확정
- **날짜**: 2026-05-06

## 배경

대시보드 화면의 KPI 카드 4개와 하단 위젯 3개를 단일 API로 제공하는 방식을 검토했다.

## 문제

```
- 단일 API: 느린 쿼리 하나가 전체를 블로킹
- 사용자가 빈 화면을 오래 봄
- 각 카드의 쿼리 속도가 다름 (빠름/보통/느림)
```

## 결정

**7개 독립 엔드포인트로 분리 + 프론트 Promise.all 병렬 호출**

```
GET /dashboard/inbound       → Inbound KPI
GET /dashboard/outbound      → Outbound KPI
GET /dashboard/validity      → Validity KPI
GET /dashboard/capacity      → Capacity KPI
GET /dashboard/top-items     → Top 5
GET /dashboard/validity-list → Validity List
GET /dashboard/watchlist     → Stock Watchlist
```

- `/dashboard/*` 네임스페이스: 화면 종속이 아닌 집계 API 명확화
- 드릴다운 시 동일 API에 파라미터만 추가하여 재사용

## 결과

- 빠른 쿼리부터 순서대로 렌더링 가능
- 각 카드 독립적으로 에러 처리 가능