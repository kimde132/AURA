# 불일치 최종 분석 결과

> 최초 작성: 2026-05-14 / 최신화: 2026-05-15

---

## 1. 불일치 목록

### CRITICAL — 전체 해소

| # | 개념 | 해소 내용 |
|---|------|---------|
| C1 | **sections.section_id 타입** | ✅ 전 레이어 int 통일 완료 (ADR-030) |
| C2 | **sections.is_active 컬럼** | ✅ DDL 추가 완료 |
| C3 | **event_type 값 집합** | ✅ PLOTTER_ENTER\|PLOTTER_EXIT 확정, ZONE_EXIT DCA 내부 변환 전용 (ADR-033) |
| C4 | **/internal/scan/result 타입 역전** | ✅ scan_id int, section_id int 통일 완료 |
| C5 | **capacity_settings.section_id 타입** | ✅ int 통일 완료 |

---

### WARNING — 해소/변경 항목

| # | 개념 | 상태 | 해소 내용 |
|---|------|------|---------|
| W1 | **/set-position API 스키마** | ✅ | ADR-031: /scan-queue(AI 서버) + /set-position(SSS) 분리 |
| W2 | **plotter_id nullable** | ✅ | null 불가 확정 (v5.1 수용) |
| W3 | **overview_z_mm 필드** | ✅ | DCA /analyze/retry에 Optional[float] 추가 완료 |
| W4 | **calibration_id 필드** | ✅ | DCA /analyze/overview + /analyze/retry에 Optional[str] 추가 완료 |
| W5 | **next_action 값: NEXT_AREA** | ⬜ | 기업 측 실사용 여부 미확인. 08_enterprise_spec에 미구현 주석 추가됨 |
| W6 | **scan_id 타입 혼재** | ✅ | int 통일 완료 |
| W7 | **inventory/stock uom/warehouse_id/location_label** | ✅ | 코드 변경 불필요 확인 (기존 매핑으로 커버) |
| W8 | **alerts.status 값 집합** | ✅ | 03_db_schema.md 문서 수정 완료 |
| W9 | **MOVE_RIGHT_SECTION / MOVE_UP_SECTION 매핑** | ✅ | _ACTION_TO_DIR 매핑 확정 완료 |
| W10 | **refill-requests 요청 필드** | ✅ | items: [{sku_id, requested_qty}] 통일 완료 |

---

### INFO — 해소/잔여 항목

| # | 내용 | 상태 |
|---|------|------|
| I1 | 03_db_schema.md의 scan_sessions.scan_id 타입 "string" → int 수정 | ✅ |
| I2 | 02_backend_structure.md 일부 필드명 미반영 (motion_event 등 DCA 구조 변경) | ⬜ |
| I3 | adr_027의 ZONE_ENTER 이벤트 타입 → ADR-033으로 제거 확정 | ✅ |

---

## 2. 잔여 미결 항목 (외부 의존)

| # | 항목 | 상태 | 비고 |
|---|------|------|------|
| W5 | NEXT_AREA | 외부 대기 | 기업 측 실사용 여부 확인 필요 |
| I2 | 02_backend_structure.md | 문서 작업 | DCA 구조 변경 반영 필요 (motion_service 역할 변경 등) |

---

## 3. 논리 vs 물리 매핑표 (확정)

| 논리 개념 | 물리 위치 | 타입 | 확정 상태 |
|---------|---------|------|---------|
| 선반 구역 식별자 | MySQL sections.section_id | INT | ✅ 전 레이어 int 통일 |
| 선반 구역 번호 | MySQL sections.section_no | INT | ✅ section_no 유지 |
| 스캔 세션 ID | DCA 내부 / MongoDB / 기업 API | int | ✅ int 통일 |
| 기업 AI 서버 접근 이벤트 | DCA /event/access, Cloud /internal/events/access | PLOTTER_ENTER\|PLOTTER_EXIT | ✅ v5.1 기준 확정; ZONE_EXIT는 DCA relay 내부 처리 |
| 분석 요청 section 식별 | DCA /analyze/overview, SSS | int | ✅ DB 기준 int 통일 |
| 설비 이동 명령 | MQTT goto_sec param | str | ✅ 내부 프로토콜 유지 |
| 재고 단위 필드 | skus.unit / 응답 uom | VARCHAR(50) | ✅ 기존 매핑으로 커버 |
