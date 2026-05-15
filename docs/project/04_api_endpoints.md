# 04. API 엔드포인트

## Base URL
```
https://k14s302.p.ssafy.io/api/v1
```

## 인증
```
POST  /auth/login                    → access_token 반환
POST  /auth/logout
PATCH /auth/password
GET   /auth/me                       → 현재 사용자 정보 + access_scope
POST  /auth/password-reset-requests  → 비밀번호 리셋 요청 (인증 없음)
```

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
GET  /inventory/stock                              → 재고 현황 (search/status/sort_by/order 파라미터)
GET  /inventory/stock/{sku_id}                     → 단건 SKU 재고 조회
GET  /inventory/stock/{sku_id}/trend               → 일자별 잔량 시계열 (period=7d|30d)
GET  /inventory/zones/{zone_id}/sections           → section 카드 그리드
GET  /inventory/zones/{zone_id}/sections/{section_id} → section 사이드 패널
GET  /inventory/batches                            → 배치 목록
GET  /inventory/events                             → 재고 이벤트 이력
POST /inventory/manual                             → 수동 재고 조정
POST /inventory/inbound                            → 수동 입고 등록
POST /inventory/refill-requests                    → 보충 요청 생성 (items: [{sku_id, requested_qty}])
GET  /inventory/refill-requests                    → 보충 요청 목록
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
GET /analytics/outbound-frequency → 출고 빈도
GET /analytics/zone-access        → Zone 접근 현황
GET /analytics/stats              → 통계 요약
GET /analytics/events             → 이벤트 목록
GET /analytics/kpi                → KPI 현황
```

## 알림
```
GET   /alerts                          → 알림 목록
PATCH /alerts/{alert_id}               → 알림 상태 변경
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
                      event_type: PLOTTER_ENTER | PLOTTER_EXIT
                      (ZONE_EXIT는 DCA relay 시 내부 변환 전용 — 외부 직접 전송 안 함)
```

## 관리자
```
GET/POST   /admin/users
PATCH      /admin/users/{user_id}
POST       /admin/users/{user_id}/reset-password          → 임시 비밀번호 재발급
GET/POST   /admin/users/{user_id}/permissions
DELETE     /admin/users/{user_id}/permissions/{zone_id}
GET        /admin/users/password-reset-requests           → 비밀번호 리셋 요청 목록
PATCH      /admin/users/password-reset-requests/{request_id} → 완료 처리
GET/POST   /admin/skus
GET/PATCH  /admin/capacity-settings
```

## 내부 (AI 서버 / Device Control API → Backend)
```
POST /internal/scan/result       → 스캔 결과 수신
POST /internal/scan/item-update  → 스캔 항목 업데이트
POST /internal/ai/settings-sync  → AI 서버 calibration body 수신 → MongoDB calibrations 저장 (ADR-034 B안)
                                   요청: {site_id, camera_id, calibration: {plotters, sections, camera_resolution}}
                                   응답: {timezone, delay_sec, section_mappings: [{section_code, section_id, section_no}]}
```

## Device Control API (온프레미스)
Base URL: http://localhost:8001 (개발: EC2 내부)
```
# AI 서버 전용
POST /event/access     → PLOTTER_ENTER | PLOTTER_EXIT 이벤트 수신
                         요청: {event_type, plotter_id, current_person_count, timestamp}
                         PLOTTER_EXIT → 클라우드 ZONE_EXIT relay
                         PLOTTER_ENTER → relay 생략 (person_count 캐시 갱신 전용)
POST /scan-queue       → 탐색할 section 목록 전달 (fire-and-forget, ADR-031)
                         요청: {sections: int[], plotter_id: str}

# 기업 분석 서버 전용
POST /set-position     → 기준점 이동 (ADR-031)
                         요청: {position_type: HOME|SECTION|CUSTOM, section_id: int, section_no: int}
POST /shot-image       → 촬영 후 JPEG 반환
POST /move             → 현재 위치 기준 미세 이동 (direction, distance_mm)
POST /analyze/overview → 이미지 + 컨텍스트 → SSS forward → next_action 응답
                         Form: scan_id, section_id, frame_id, zone_id, x/y/z_mm, camera_id, calibration_id
POST /analyze/retry    → retry 이미지 → SSS forward → 아이템 저장 → next_action 응답
                         Form: scan_id, section_id, target_item_id, retry_count, zone_id,
                               x/y/z_mm, camera_id, calibration_id, overview_x/y/z_mm

# Section 관리
GET    /sections             → 전체 Section 목록
GET    /sections/{section_id} → 단건 Section 조회
POST   /sections             → Section 생성
PUT    /sections/{section_id} → Section 수정
DELETE /sections/{section_id} → Section 삭제

# 내부 (Jetson → DCA)
POST /internal/snap → Jetson이 촬영 후 이미지 업로드 (multipart)
```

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

capacity_rate = currentQty / standard_qty
```

## 유통기한 상태 4단계
```
expired:         days_remaining <= 0
expiry_critical: 0 < days_remaining <= critical_days (기본 7)
expiry_warning:  critical_days < days_remaining <= warning_days (기본 30)
normal:          days_remaining > warning_days
```
