# Task Log (완료된 작업 기록)

> 상세 작업 문서를 압축한 로그입니다.
> 진행 중·미결 항목은 `docs/project/06_pending_tasks.md` 참조.

---

## [완료] Backend API 구조 재편 (3계층 전환)
- 헥사고날(application/domain/infrastructure) → routers/services/repositories 3계층으로 재편
- `core/{config, database/, deps, security}` 정리, `infrastructure/` 제거
- DB 연결을 전역 변수에서 `app.state` 방식으로 이관
- 완료 시점: 2026-05-06 (ADR-001, ADR-003 반영)

## [완료] Socket.io + Change Stream 실시간 Push
- `core/socketio.py` 신규 — python-socketio 비동기 서버
- `core/changestream.py` 신규 — MongoDB Change Stream 구독, alerts/inventory_events emit
- `main.py` lifespan에 Change Stream 태스크 등록, FastAPI 위에 Socket.io 마운트
- 완료 시점: 2026-05-07 (ADR-008, ADR-010)

## [완료] Frontend API 피드백 반영 (DB 스키마)
- DDL: `capacity_settings.capacity → standard_qty` 컬럼명 변경
- DDL: `skus.sku_name_en` 추가 (다국어), `02_data.sql`에 영문명 6종 입력
- 거부 결정: meta envelope, is_stock_low boolean (07_decisions.md 기록)
- 완료 시점: 2026-05-07

## [완료] Frontend API 피드백 반영 (응답·로직)
- `core/deps.get_language` — Accept-Language 헤더 분기 (ko/en)
- denormalize 응답: 모든 표시용 응답에 ID + display_name 동봉
- `/dashboard/capacity` 재설계, `/dashboard/top-items` 단일 응답으로 통합
- `/dashboard/watchlist` 폐기, `/scope/zones` 신규 (worst stock_status 포함)
- §2.5 batches: `qty → batch_qty`, `slot_id` 제외 + section_id/section_name 노출
- 비율 필드 0~1 통일, `expired` 상태 (days_remaining ≤ 0) 추가
- 완료 시점: 2026-05-07 (ADR-005, ADR-011)

## [완료] 알림 스케줄러 (유통기한·재고)
- `requirements.txt`: APScheduler, pytz 추가
- DDL: `skus.warning_days`, `skus.critical_days` 추가 (NULL이면 alert_settings 기본값)
- `core/scheduler.py` + `core/alert_jobs.py` — site별 timezone 기준 자정 실행
- Redis 이전 상태 저장(`expiry_status:*`, `stock_status:*`) → 상태 변화 시에만 alerts insert
- 6단계 capacityRate 분류, expired/expiry_critical/expiry_warning/normal 4단계 expiry
- 완료 시점: 2026-05-07 (ADR-012)
