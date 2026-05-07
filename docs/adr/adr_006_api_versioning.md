# ADR-006: API 버전 관리 (/api/v1) 유지

- **상태**: 확정
- **날짜**: 2026-05-06

## 배경

`/api/v1/` prefix 필요 여부에 대한 논의가 있었다.

## 논의

```
제거 주장
  → 6주 프로젝트에서 v2 만들 일 없음
  → nginx 경로 관리 복잡

유지 주장
  → 기업 인계 코드 → DHL이 v2 만들 수 있음
  → 실제 기업들도 v1 장기 유지 (Stripe 10년+ v1)
  → 버전 없는 API가 오히려 미완성처럼 보임
  → 프론트 URL 변경 비용 발생
```

## 결정

**/api/v1 유지**

## 결과

- nginx proxy_pass 경로 `/api/` → `backend:8000/api/` 로 수정
- FastAPI docs_url을 `/api/v1/docs`로 변경