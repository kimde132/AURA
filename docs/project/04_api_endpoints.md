# 04. API 엔드포인트

## Base URL
```
클라우드 백엔드:  https://k14s302.p.ssafy.io/api/v1
Device Control:  http://localhost:8001  (개발: EC2 내부)
```

## 인증
```
POST  /auth/login                    → access_token 반환
POST  /auth/logout
PATCH /auth/password
GET   /auth/me                       → 현재 사용자 정보 + 4단계 접근 범위
POST  /auth/password-reset-requests  → 비밀번호 리셋 요청 (인증 없음)
```

### `/auth/me` 응답 구조
```json
{
  "user": {
    "user_id": "string",
    "name": "string",
    "email": "string",
    "role": "super_admin | ops_manager | field_manager | ai_monitor"
  },
  "access_scope": {
    "site_id":         "site-001",
    "site_name":       "AURA 병원 창고",
    "customer_ids":    ["C-1"],
    "customer_names":  ["AURA Hospital Group"],
    "region_ids":      ["R-1"],
    "region_names":    ["Korea"],
    "warehouse_ids":   ["site-001"],
    "warehouse_names": ["AURA 병원 창고"],
    "zone_ids":        ["zone-A", "zone-B"]  // null = 전체 접근 (super_admin은 zones 테이블 전체 반환)
  }
}
```
> customers/regions DDL은 추가됨 (customers → regions → sites 계층 FK). 별도 CRUD 엔드포인트 없음.

## 글로벌
```
GET /scope/zones    → zone 목록 + worst stock_status + section_count + low_stock_section_count
```

## 대시보드
```
GET /dashboard/inbound       → 입고 KPI (cases, units, change_rate 0~1)
GET /dashboard/outbound      → 출고 KPI
GET /dashboard/validity      → 유통기한 위험 현황 (base_days, delta_count)
GET /dashboard/capacity      → 재고 충족률 (scope_summary, alert_summary, top_attention_list)
GET /dashboard/top-items     → 입출고 Top5 (inbound+outbound 단일 응답)
GET /dashboard/validity-list → 유통기한 임박 목록
```

## 재고
```
GET  /inventory/stock                                  → 재고 현황 (search/status/sort_by/order 파라미터)
GET  /inventory/stock/{sku_id}                         → 단건 SKU 재고 조회
GET  /inventory/stock/{sku_id}/trend                   → 일자별 잔량 시계열 (period=7d|30d)
GET  /inventory/zones/{zone_id}/sections               → section 카드 그리드
                                                         응답: section_name, section_code, total_qty, standard_qty,
                                                               capacity_rate, stock_status, sku_count
GET  /inventory/zones/{zone_id}/sections/{section_id} → section 사이드 패널
                                                         응답: section_code, total_qty, standard_qty, capacity_rate,
                                                               stock_status, skus[], open_alert_count,
                                                               section_total_quantity, identified_quantity,
                                                               unknown_quantity, last_scan_at, scan_delta
                                                         (Q-2: 최근 FINISHED scan 요약 평탄화 — F6-1 정합)
GET  /inventory/events/{event_id}/snapshots          → scan_id 기반 image_assets presigned URL 목록
GET  /inventory/batches                                → 배치 목록
GET  /inventory/events                                 → 재고 이벤트 이력
POST /inventory/manual                                 → 수동 재고 조정
POST /inventory/inbound                                → 수동 입고 등록
POST /inventory/refill-requests                        → 보충 요청 생성 (items: [{sku_id, requested_qty}])
GET  /inventory/refill-requests                        → 보충 요청 목록
```

## 유통기한
```
GET /expiry/batches          → 배치별 유통기한
GET /expiry/risk-items       → 위험 품목
GET /expiry/fefo/compliance  → FEFO 준수율
GET /expiry/fefo/violations  → FEFO 위반 목록
GET /expiry/fefo/by-zone     → Zone별 FEFO 현황
```

## 운영 통계
```
GET /analytics/consumption        → 월별 소모량
                                    items[]: {sku_id, display_name, year, month,
                                              consumed_units, picking_count, rank}
                                    rank = sku별 consumed_units 합산 내림차순

GET /analytics/outbound-frequency → 출고 빈도
                                    items[]: {sku_id, display_name, picks, total_qty, rank}

GET /analytics/zone-access        → Zone 접근 현황
                                    items[]: {zone_id, zone_name, access_count,
                                              confirmed_count, avg_dwell_time_sec, trend[]}
                                    zone_name: zones 테이블 실 이름 (zone_id 아님)

GET /analytics/stats              → 통계 요약
                                    {
                                      expiry:   {warning_count, critical_count, expired_count},
                                      fefo_watch: {compliance_rate, violations, latest_issue},
                                      inventory: {total_picking, total_replenishment, shortage_count},
                                      inventory_accuracy: float
                                    }

GET /analytics/events             → 이벤트 목록
                                    items[]: {event_id, category, event_type, message,
                                              zone_id, sku_id, created_by, occurred_at}
                                    category: inventory | motion | system

GET /analytics/kpi                → KPI 현황
                                    {inventory_accuracy, fefo_compliance, ocr_success_rate,
                                     detection_accuracy, false_positive_rate, trend[]}
```

## 알림
```
GET   /alerts                          → 알림 목록
PATCH /alerts/{alert_id}               → 알림 상태 변경 (pending→in_process→completed|cancelled)
GET   /alerts/settings                 → 알림 임계값 설정
PATCH /alerts/settings/{alert_type}    → 임계값 수정
```

## 모니터링
```
GET /monitoring/scan-logs     → 스캔 실패 로그
GET /monitoring/ocr-accuracy  → OCR 정확도
GET /monitoring/motion-logs   → 모션 감지 로그
GET /monitoring/metrics       → AI 감지 메트릭 (MongoDB detection_metrics)
GET /monitoring/device-status → 장비 상태
GET /monitoring/system-logs   → 시스템 로그
```

## 이벤트
```
POST /events/access → 인원 감지 이벤트 수신 (클라우드 백엔드 relay 수신용)
                      요청: {event_type, camera_id, roi_id, timestamp}
                      event_type: PLOTTER_ENTER | PLOTTER_EXIT
                      (ZONE_EXIT는 DCA relay 내부 변환 전용 — 외부 직접 전송 안 함)
```

## 수동 스캔 트리거 (ADR-039)
```
POST /scans         → 운영자 수동 스캔 트리거
                      JWT 필수. role ∈ {operation_admin, site_admin}.
                      site_admin은 JWT zone_id가 대상 section.zone_id와 일치해야 함.
                      요청: {section_id}
                      처리: BE가 scan_id 생성 → DCA POST /scan-queue 호출
                            (scan_id 외부 주입, trigger_source="manual")
                      응답: 202 Accepted {scan_id, section_id, status:"accepted"}
                      Socket.io: scan_state 이벤트 발화 (status="accepted")
```

> 진행 단계는 Socket.io `scan_state` 채널로 실시간 전파: accepted → moving → scanning → analyzing → finished / error

## 관리자
```
GET/POST   /admin/users
PATCH      /admin/users/{user_id}
POST       /admin/users/{user_id}/reset-password              → 임시 비밀번호 재발급
GET/POST   /admin/users/{user_id}/permissions
DELETE     /admin/users/{user_id}/permissions/{zone_id}
GET        /admin/users/password-reset-requests               → 비밀번호 리셋 요청 목록
PATCH      /admin/users/password-reset-requests/{request_id} → 완료 처리
GET/POST   /admin/skus
GET        /admin/capacity-settings
PATCH      /admin/capacity-settings
```

## 내부 (AI 서버 / Device Control API → 클라우드 백엔드)
```
POST /internal/scan/result            → 스캔 결과 수신
POST /internal/scan/item-update       → 스캔 항목 업데이트
POST /internal/scan/state             → DCA가 스캔 진행 단계 push (ADR-039)
                                         요청: {scan_id, section_id, status, plotter_id?, zone_id?,
                                                trigger_source?, current_action?, error_message?, ts?}
                                         처리: scan_sessions.status_history[] push + 최신 status 갱신
                                              → Socket.io scan_state 이벤트 emit
                                         무인증 (/internal/* 정책 일관)
POST /internal/ai/settings-sync       → AI 서버 calibration body 수신 → MongoDB calibrations 저장 (ADR-034 B안)
                                         요청: {site_id, camera_id, calibration: {plotters, sections, camera_resolution}}
                                         응답: {timezone, delay_sec, section_mappings: [{section_code, section_id, section_no}]}
GET  /internal/sections/{section_id}  → DCA section 좌표 조회 (ADR-047)
                                         응답: {section_id, section_no, x_mm, y_mm, z_mm}
                                         무인증 (/internal/* 정책 일관)
POST /internal/scan/{scan_id}/image   → 스캔 이미지 업로드 (multipart, AI 서버/DCA → BE)
                                         요청: file=<JPEG bytes>, site_id, captured_at?
                                         처리: S3 PUT (key=scan-images/{scan_id}/{uuid}.{ext})
                                              + MySQL image_assets INSERT
                                         (scan_image_upload_dca.md 보강 시 section_id/frame_id form 추가 예정)
                                         무인증 (/internal/* 정책 일관)
```

---

## Device Control API (온프레미스)

### AI 서버 전용
```
POST /event/access  → PLOTTER_ENTER | PLOTTER_EXIT 이벤트 수신
                      요청: {event_type, plotter_id, current_person_count, timestamp}
                      PLOTTER_EXIT → 클라우드 ZONE_EXIT relay
                      PLOTTER_ENTER → relay 생략 (person_count 캐시 갱신 전용)
                      응답: 202 Accepted (fire-and-forget)

POST /scan-queue    → 탐색할 section 목록 전달 (ADR-031/039)
                      요청: {sections: int[], plotter_id: str, zone_id?: str,
                             scan_id?: int, trigger_source?: "access"|"manual"}
                      scan_id/trigger_source는 BE 수동 트리거 시 외부 주입.
                      미지정 시 DCA가 자체 생성(scan_id) / "access" 기본값.
                      응답: 202 Accepted {scan_id, status, sections, plotter_id, trigger_source}
                      진행 단계 push: BE POST /api/v1/internal/scan/state (5단계)
```

### 외부 클라이언트 수동 제어 (대시보드 / 캘리브레이션)
```
POST /set-position  → 기준점 이동 (ADR-031)
                      요청: {position_type: HOME|SECTION|CUSTOM, section_id: int, section_no: int}
                      큐 게이팅 적용 (인원 감지 중이면 대기)
POST /shot-image    → 촬영 후 JPEG 반환 (큐 게이팅 적용)
POST /move          → 현재 위치 기준 미세 이동 (큐 게이팅 적용)
                      요청: {direction: LEFT|RIGHT|UP|DOWN|FRONT|BACK, distance_mm: float}
                      FRONT/BACK(Z축)은 큐 미경유 즉시 실행
```
> `/analyze/overview`, `/analyze/retry` 엔드포인트 폐기 (ADR-039). DCA가 SSS를 직접 호출하는 방향으로 전환, SSS→DCA proxy 불필요.
> 위 엔드포인트들은 자동 스캔 루프에서 사용하지 않으며, 프론트 대시보드 수동 제어 / 미래 SSS 주도 전환 시 사용한다.

### 내부 디버그 / 관리자
```
POST /stop         → 즉시 정지 + z_home + homing 시퀀스 (큐 미경유)
GET  /get-position → 현재 XY 위치 조회
                     응답: {p_x: float, p_y: float, bool: bool}
                     ※ Z축은 Jetson 펌웨어 SSoT — 응답에 미포함 (docs/api/mqtt/protocol.md §3-7)
```
> `/move-z` 엔드포인트 폐기. Z축 이동은 `/move` direction=FRONT/BACK으로 통합 (ADR-039).  
> `/z-home` HTTP 엔드포인트 없음. z_home은 /stop 및 /shot-image 내부에서 자동 호출.

### Section 관리 (외부 클라이언트용, ADR-031)
```
GET    /sections              → 전체 Section 목록
GET    /sections/{section_id} → 단건 Section 조회
POST   /sections              → Section 생성
PUT    /sections/{section_id} → Section 수정 (좌표 x_mm/y_mm/z_mm 포함)
DELETE /sections/{section_id} → Section 삭제
```

### 내부 (Jetson → DCA)
```
POST /internal/snap → Jetson이 촬영 후 이미지 업로드 (multipart/form-data)
```

---

## 응답 구조
```json
{
  "success": true,
  "data": {...},
  "message": null
}
```

## 재고 상태 6단계
```
out_of_stock:  qty == 0
critical:      0 < capacity_rate < 0.20
warning:       0.20 <= capacity_rate < 0.70
watch:         0.70 <= capacity_rate < 0.95
normal:        0.95 <= capacity_rate <= 1.05
overstock:     capacity_rate > 1.05

capacity_rate = current_qty / standard_qty
```

## 유통기한 상태 4단계
```
expired:         days_remaining <= 0
expiry_critical: 0 < days_remaining <= critical_days (기본 7)
expiry_warning:  critical_days < days_remaining <= warning_days (기본 30)
normal:          days_remaining > warning_days
```

## 알림 상태 4단계
```
pending → in_process → completed | cancelled
```

## MQTT 액션별 타임아웃 (DCA ↔ Jetson, ADR-037)
```
goto_sec / goto_xy: 60s
homing:             30s
snap:               10s
z_home / move_z:     5s
stop / set_home / get_position: 3s
```
