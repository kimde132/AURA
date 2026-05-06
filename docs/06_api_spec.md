# Backend API 명세

> 문서 유형: 내부 개발용
> 대상: 프론트엔드, 백엔드 개발자
> 연관 문서: 03_기능_명세.md, 04_mongodb_collections.md, 05_mysql_erd.md
> 실제 구현 시 FastAPI 자동 생성 Swagger로 대체

---

## 공통 사항

### Base URL
```
https://{domain}/api/v1
```

### 인증
모든 API는 JWT 토큰 인증이 필요하다. 로그인 API(/auth/login)를 제외한 모든 요청에 아래 헤더를 포함한다.

```
Authorization: Bearer {access_token}
```

### 공통 응답 형식

**성공**
```json
{
  "success": true,
  "data": { ... },
  "message": null
}
```

**실패**
```json
{
  "success": false,
  "data": null,
  "message": "에러 메시지"
}
```

### HTTP 상태코드

| 코드 | 설명 |
|---|---|
| 200 | 성공 |
| 201 | 생성 성공 |
| 400 | 잘못된 요청 |
| 401 | 인증 실패 |
| 403 | 권한 없음 |
| 404 | 리소스 없음 |
| 409 | 중복 충돌 |
| 500 | 서버 오류 |

### 데이터 Scope
사용자 역할에 따라 조회 가능한 데이터 범위가 자동으로 적용된다.

| 역할 | Scope |
|---|---|
| super_admin | 전체 site |
| ops_manager | 소속 site → 전체 zone |
| field_manager | 소속 site → 배정된 zone만 |
| ai_monitor | 소속 site → 기술 콘솔 전용 |

---

## 1. 인증 (Auth)

---

### POST /auth/login
**로그인 및 JWT 토큰 발급** (F-043)

**Request**
```json
{
  "username": "admin01",
  "password": "password123"
}
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "access_token": "eyJhbGci...",
    "token_type": "bearer",
    "expires_in": 3600,
    "is_first_login": false
  }
}
```

> `is_first_login: true`이면 프론트엔드에서 비밀번호 변경 화면으로 강제 이동한다.

---

### POST /auth/logout
**로그아웃 (토큰 무효화)**

**Response 200**
```json
{ "success": true, "data": null }
```

---

### PATCH /auth/password
**비밀번호 변경** (F-043)

**Request**
```json
{
  "current_password": "old_password",
  "new_password": "new_password123"
}
```

**Response 200**
```json
{ "success": true, "data": null }
```

---

## 2. 재고 관리 (Inventory)

> 대시보드 KPI 카드는 각각 독립 API로 분리되어 있다. 프론트엔드에서 Promise.all로 병렬 호출하여 빠른 쿼리부터 순서대로 렌더링한다.
> `/dashboard/*`는 대시보드 전용 집계 API다. 드릴다운 시에도 동일 API에 파라미터(zone_id 등)만 추가하여 재사용한다.

---

### GET /dashboard/inbound
**Inbound KPI 카드** (F-D001)

**Query Parameters**
```
zone_id      string   optional
start_date   string   optional   ISO8601 (기본값: 오늘)
end_date     string   optional   ISO8601
compare_to   string   optional   prev_day | prev_week | prev_month
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "cases": 12,
    "units": 48,
    "change_rate": 8.3,
    "sparkline": [
      { "date": "2026-04-25", "units": 38 },
      { "date": "2026-04-26", "units": 42 },
      { "date": "2026-04-27", "units": 35 },
      { "date": "2026-04-28", "units": 50 },
      { "date": "2026-04-29", "units": 44 },
      { "date": "2026-04-30", "units": 41 },
      { "date": "2026-05-01", "units": 48 }
    ]
  }
}
```

---

### GET /dashboard/outbound
**Outbound KPI 카드** (F-D002)

**Query Parameters**
```
zone_id      string   optional
start_date   string   optional
end_date     string   optional
compare_to   string   optional   prev_day | prev_week | prev_month
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "cases": 18,
    "units": 72,
    "change_rate": -3.2,
    "sparkline": [
      { "date": "2026-04-25", "units": 65 },
      { "date": "2026-04-26", "units": 70 },
      { "date": "2026-04-27", "units": 68 },
      { "date": "2026-04-28", "units": 74 },
      { "date": "2026-04-29", "units": 69 },
      { "date": "2026-04-30", "units": 75 },
      { "date": "2026-05-01", "units": 72 }
    ]
  }
}
```

---

### GET /dashboard/validity
**Validity KPI 카드** (F-D003)

> 현재 시점 기준 고정값. 기간 필터 미적용.

**Query Parameters**
```
zone_id   string   optional
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "total_risk_count": 11,
    "critical_count": 3,
    "warning_count": 8,
    "new_since_yesterday": 2
  }
}
```

---

### GET /dashboard/capacity
**Capacity KPI 카드** (F-D004)

> 현재 재고 기준 고정값. 기간 필터 미적용.

**Query Parameters**
```
zone_id   string   optional
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "utilized_pct": 76.4,
    "below_baseline_count": 3,
    "items": [
      {
        "sku_id": "SKU-001",
        "sku_name": "아스피린 500mg",
        "current_qty": 16,
        "capacity": 20,
        "utilized_pct": 80.0,
        "status": "normal"
      },
      {
        "sku_id": "SKU-002",
        "sku_name": "타이레놀 500mg",
        "current_qty": 3,
        "capacity": 20,
        "utilized_pct": 15.0,
        "status": "shortage"
      }
    ]
  }
}
```

> `status`: `normal` | `excess` (초과, 주황) | `shortage` (부족, 빨강)

---

### GET /dashboard/top-items
**Inbound / Outbound Top 5** (F-D005)

**Query Parameters**
```
type         string   required   inbound | outbound
zone_id      string   optional
start_date   string   optional
end_date     string   optional
limit        int      optional   default: 5
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "type": "outbound",
    "items": [
      {
        "sku_id": "SKU-001",
        "sku_name": "아스피린 500mg",
        "quantity": 126,
        "rank": 1
      }
    ]
  }
}
```

---

### GET /dashboard/validity-list
**Validity Top List** (F-D006)

> 현재 시점 기준 고정값. 기간 필터 미적용.

**Query Parameters**
```
zone_id   string   optional
limit     int      optional   default: 5
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "items": [
      {
        "sku_id": "SKU-001",
        "sku_name": "아스피린 500mg",
        "slot_id": "A-3",
        "zone_id": "zone_A",
        "days_remaining": 5,
        "qty": 5,
        "status": "critical"
      }
    ]
  }
}
```

---

### GET /dashboard/watchlist
**Stock Watchlist** (F-D007)

**Query Parameters**
```
zone_id      string   optional
start_date   string   optional
end_date     string   optional
limit        int      optional   default: 5
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "items": [
      {
        "sku_id": "SKU-002",
        "sku_name": "타이레놀 500mg",
        "status_type": "stock_low",
        "description": "잔여 수량 2개",
        "occurred_at": "2026-05-01T14:23:00Z"
      },
      {
        "sku_id": "SKU-003",
        "sku_name": "이부프로펜 200mg",
        "status_type": "capacity_excess",
        "description": "Capacity 초과 (105%)",
        "occurred_at": "2026-05-01T13:10:00Z"
      }
    ]
  }
}
```

> `status_type`: `stock_low` (빨간 점) | `capacity_excess` (주황 점) | `capacity_shortage` (파란 점)

---

### GET /inventory/stock
**SKU별 재고 현황 테이블** (F-009)

기존 `/inventory/dashboard` 통합 조회를 대체한다. 재고 현황 테이블 전용 엔드포인트다.

**Query Parameters**
```
zone_id      string   optional
section_id   string   optional
page         int      optional   default: 1
limit        int      optional   default: 20
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "items": [
      {
        "sku_id": "SKU-001",
        "sku_name": "아스피린 500mg",
        "slot_id": "A-3",
        "zone_id": "zone_A",
        "current_qty": 13,
        "monthly_consumption": 42,
        "capacity": 20,
        "capacity_status": -7,
        "safety_stock": 5,
        "shortage_qty": 0,
        "fefo_status": "compliant",
        "last_updated_at": "2026-05-01T14:23:00Z"
      }
    ],
    "total_count": 1
  }
}
```

> `capacity_status`: 양수 = 초과, 음수 = 부족
> `shortage_qty`: MAX(0, safety_stock - current_qty)

---

### GET /inventory/batches
**구역별 배치 현황 조회** (F-010)

**Query Parameters**
```
zone_id     string   optional
section_id  string   optional
slot_id     string   optional
sku_id      string   optional
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "items": [
      {
        "slot_id": "A-3",
        "zone_id": "zone_A",
        "section_id": "sec_A1",
        "sku_id": "SKU-001",
        "sku_name": "아스피린 500mg",
        "total_qty": 13,
        "batches": [
          {
            "batch_id": "batch_001",
            "expiry_date": "2026-06-01",
            "qty": 5,
            "is_priority": true
          },
          {
            "batch_id": "batch_002",
            "expiry_date": "2026-07-15",
            "qty": 8,
            "is_priority": false
          }
        ],
        "fefo_status": "compliant"
      }
    ]
  }
}
```

---

### GET /inventory/events
**재고 변화 이력 조회** (F-012)

**Query Parameters**
```
sku_id       string   optional
zone_id      string   optional
event_type   string   optional   picking | replenishment
start_date   string   optional   ISO8601
end_date     string   optional   ISO8601
page         int      optional   default: 1
limit        int      optional   default: 20 / max: 100
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "items": [
      {
        "event_id": "evt_20260501_001",
        "event_type": "picking",
        "sku_id": "SKU-001",
        "sku_name": "아스피린 500mg",
        "slot_id": "A-3",
        "zone_id": "zone_A",
        "before_qty": 8,
        "after_qty": 5,
        "delta_qty": -3,
        "fefo_compliant": true,
        "detected_by": "system",
        "created_at": "2026-05-01T14:23:00Z"
      }
    ],
    "total_count": 1,
    "page": 1,
    "limit": 20
  }
}
```

---

### POST /inventory/manual
**수동 재고 보정** (F-014)

**Request**
```json
{
  "sku_id": "SKU-001",
  "slot_id": "A-3",
  "adjusted_qty": 10,
  "reason": "실물 확인 후 보정"
}
```

**Response 201**
```json
{
  "success": true,
  "data": {
    "event_id": "evt_manual_001",
    "before_qty": 13,
    "after_qty": 10,
    "adjusted_by": "user_001",
    "created_at": "2026-05-01T14:30:00Z"
  }
}
```

---

### POST /inventory/inbound
**수동 입고 등록** (F-014)

**Request**
```json
{
  "sku_id": "SKU-001",
  "slot_id": "A-3",
  "expiry_date": "2026-09-01",
  "qty": 10
}
```

**Response 201**
```json
{
  "success": true,
  "data": {
    "batch_id": "batch_003",
    "sku_id": "SKU-001",
    "slot_id": "A-3",
    "expiry_date": "2026-09-01",
    "qty": 10,
    "registered_by": "user_001",
    "created_at": "2026-05-01T14:35:00Z"
  }
}
```

---

## 3. 유통기한·FEFO (Expiry)

---

### GET /expiry/batches
**유통기한 결과 조회** (F-001)

**Query Parameters**
```
zone_id      string   optional
sku_id       string   optional
status       string   optional   normal | warning | critical | expired
sort         string   optional   expiry_asc(default) | expiry_desc
page         int      optional   default: 1
limit        int      optional   default: 20
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "items": [
      {
        "sku_id": "SKU-001",
        "sku_name": "아스피린 500mg",
        "slot_id": "A-3",
        "batch_id": "batch_001",
        "expiry_date": "2026-06-01",
        "days_remaining": 31,
        "qty": 5,
        "status": "warning",
        "is_priority": true
      }
    ],
    "total_count": 1
  }
}
```

---

### GET /expiry/risk-items
**위험 품목 분류 조회** (F-002, F-003)

**Query Parameters**
```
zone_id   string   optional
status    string   optional   warning | critical | expired
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "summary": {
      "normal_count": 42,
      "warning_count": 8,
      "critical_count": 3,
      "expired_count": 1
    },
    "items": [
      {
        "sku_id": "SKU-001",
        "sku_name": "아스피린 500mg",
        "slot_id": "A-3",
        "days_remaining": 5,
        "qty": 5,
        "status": "critical"
      }
    ]
  }
}
```

---

### GET /expiry/fefo/compliance
**FEFO 준수율 조회** (F-005)

**Query Parameters**
```
start_date   string   required   ISO8601
end_date     string   required   ISO8601
zone_id      string   optional
period       string   optional   daily | weekly | monthly
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "overall_rate": 94.5,
    "compliant_count": 189,
    "total_count": 200,
    "trend": [
      {
        "date": "2026-05-01",
        "rate": 96.0,
        "compliant_count": 48,
        "total_count": 50
      }
    ]
  }
}
```

---

### GET /expiry/fefo/violations
**FEFO 위반 현황 조회** (F-006)

**Query Parameters**
```
start_date   string   required
end_date     string   required
zone_id      string   optional
sku_id       string   optional
page         int      optional   default: 1
limit        int      optional   default: 20
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "total_violations": 11,
    "items": [
      {
        "event_id": "evt_20260501_005",
        "sku_id": "SKU-001",
        "sku_name": "아스피린 500mg",
        "slot_id": "A-3",
        "zone_id": "zone_A",
        "violation_type": "picking",
        "expected_expiry": "2026-06-01",
        "actual_expiry": "2026-07-15",
        "created_at": "2026-05-01T10:00:00Z"
      }
    ]
  }
}
```

---

### GET /expiry/fefo/by-zone
**구역별 FEFO 준수율 조회** (F-008)

**Query Parameters**
```
zone_id      string   required
start_date   string   optional
end_date     string   optional
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "zone_id": "zone_A",
    "compliance_rate": 94.5,
    "violation_count": 3,
    "violations": [
      {
        "event_id": "evt_20260501_005",
        "sku_name": "아스피린 500mg",
        "slot_id": "A-3",
        "created_at": "2026-05-01T10:00:00Z"
      }
    ]
  }
}
```

---

## 4. 운영 통계 (Analytics)

---

### GET /analytics/consumption
**재고 소모량 집계** (F-015)

**Query Parameters**
```
sku_id       string   optional
zone_id      string   optional
year         int      required
month        int      optional
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "items": [
      {
        "sku_id": "SKU-001",
        "sku_name": "아스피린 500mg",
        "year": 2026,
        "month": 5,
        "total_qty": 42,
        "picking_count": 18
      }
    ]
  }
}
```

---

### GET /analytics/outbound-frequency
**출고 빈도 분석** (F-016)

**Query Parameters**
```
zone_id      string   optional
start_date   string   required
end_date     string   required
period       string   optional   daily | weekly | monthly
limit        int      optional   default: 10
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "items": [
      {
        "sku_id": "SKU-001",
        "sku_name": "아스피린 500mg",
        "picking_count": 42,
        "total_qty": 126,
        "rank": 1
      }
    ]
  }
}
```

---

### GET /analytics/zone-access
**Zone별 접근 빈도** (F-017)

**Query Parameters**
```
start_date   string   required
end_date     string   required
zone_id      string   optional
period       string   optional   daily | weekly | monthly
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "items": [
      {
        "zone_id": "zone_A",
        "zone_name": "Zone A",
        "access_count": 128,
        "confirmed_count": 95,
        "avg_dwell_time_sec": 42,
        "trend": [
          { "date": "2026-05-01", "count": 18 }
        ]
      }
    ]
  }
}
```

---

### GET /analytics/stats
**종합 운영 통계** (F-018)

**Query Parameters**
```
start_date   string   required
end_date     string   required
period       string   optional   daily | weekly | monthly
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "expiry": {
      "warning_count": 8,
      "critical_count": 3,
      "expired_count": 1
    },
    "fefo": {
      "compliance_rate": 94.5,
      "violation_count": 11
    },
    "inventory": {
      "total_picking": 200,
      "total_replenishment": 45,
      "shortage_count": 3
    }
  }
}
```

---

### GET /analytics/events
**운영 이벤트 로그 조회** (F-019)

**Query Parameters**
```
category     string   optional   inventory | motion | system | user
keyword      string   optional
start_date   string   optional
end_date     string   optional
zone_id      string   optional
page         int      optional   default: 1
limit        int      optional   default: 20
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "items": [
      {
        "event_id": "evt_20260501_001",
        "category": "inventory",
        "event_type": "picking",
        "description": "아스피린 500mg (A-3) 3개 출고",
        "zone_id": "zone_A",
        "sku_id": "SKU-001",
        "created_by": "system",
        "created_at": "2026-05-01T14:23:00Z"
      }
    ],
    "total_count": 1,
    "page": 1,
    "limit": 20
  }
}
```

---

### GET /analytics/kpi
**KPI 대시보드** (F-020)

**Query Parameters**
```
start_date   string   required
end_date     string   required
period       string   optional   daily | weekly | monthly
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "inventory_accuracy": 97.8,
    "fefo_compliance": 94.5,
    "ocr_success_rate": 96.2,
    "detection_accuracy": 98.1,
    "false_positive_rate": 1.9,
    "trend": [
      {
        "date": "2026-05-01",
        "inventory_accuracy": 97.5,
        "fefo_compliance": 95.0
      }
    ]
  }
}
```

---

## 5. 알림 (Alerts)

---

### GET /alerts
**알림 목록 조회**

**Query Parameters**
```
status       string   optional   unread | read | dismissed
alert_type   string   optional
severity     string   optional   info | warning | critical
page         int      optional   default: 1
limit        int      optional   default: 20
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "unread_count": 3,
    "items": [
      {
        "alert_id": "alert_001",
        "alert_type": "expiry_critical",
        "severity": "critical",
        "title": "유통기한 위험 알림",
        "message": "아스피린 500mg (A-3) 유통기한 5일 이내",
        "target": {
          "sku_id": "SKU-001",
          "slot_id": "A-3"
        },
        "status": "unread",
        "created_at": "2026-05-01T14:23:00Z"
      }
    ],
    "total_count": 1
  }
}
```

---

### PATCH /alerts/{alert_id}
**알림 상태 변경 (읽음 처리)**

**Request**
```json
{
  "status": "read"
}
```

**Response 200**
```json
{ "success": true, "data": null }
```

---

### GET /alerts/settings
**알림 설정 조회**

**Response 200**
```json
{
  "success": true,
  "data": {
    "items": [
      {
        "alert_type": "expiry_warning",
        "threshold_value": 30,
        "threshold_unit": "days",
        "is_active": true
      }
    ]
  }
}
```

---

### PATCH /alerts/settings/{alert_type}
**알림 설정 변경**

**Request**
```json
{
  "threshold_value": 14,
  "is_active": true
}
```

**Response 200**
```json
{ "success": true, "data": null }
```

---

## 6. AI 모니터링 (Monitoring)

> 이 그룹은 ai_monitor 역할만 접근 가능하다.

---

### GET /monitoring/scan-logs
**OCR 최종 실패 로그 조회** (F-033)

**Query Parameters**
```
failure_reason   string   optional
zone_id          string   optional
start_date       string   optional
end_date         string   optional
page             int      optional   default: 1
limit            int      optional   default: 20
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "items": [
      {
        "scan_id": 101,
        "slot_id": "A-3",
        "zone_id": "zone_A",
        "failure_reason": "barcode_unreadable",
        "confidence": 0.42,
        "retry_count": 3,
        "raw_ocr_text": "아스??린",
        "failure_image_url": "s3://...",
        "created_at": "2026-05-01T14:23:00Z"
      }
    ],
    "total_count": 1
  }
}
```

---

### GET /monitoring/ocr-accuracy
**바코드 인식 정확도 시각화** (F-034)

**Query Parameters**
```
start_date   string   required
end_date     string   required
period       string   optional   hourly | daily
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "avg_confidence": 0.912,
    "success_rate": 96.2,
    "failure_count": 14,
    "distribution": [
      { "range": "0.9-1.0", "count": 482 },
      { "range": "0.8-0.9", "count": 123 },
      { "range": "0.0-0.8", "count": 14 }
    ],
    "trend": [
      { "date": "2026-05-01", "success_rate": 96.5 }
    ]
  }
}
```

---

### GET /monitoring/motion-logs
**모션 감지 실패 로그 조회** (F-035)

**Query Parameters**
```
log_type     string   optional   false_positive | false_negative | low_confidence
zone_id      string   optional
start_date   string   optional
end_date     string   optional
page         int      optional   default: 1
limit        int      optional   default: 20
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "items": [
      {
        "log_id": "log_001",
        "zone_id": "zone_A",
        "log_type": "false_positive",
        "detection_confidence": 0.61,
        "motion_pattern": "walking",
        "failure_clip_url": "s3://...",
        "created_at": "2026-05-01T14:23:00Z"
      }
    ],
    "total_count": 1
  }
}
```

---

### GET /monitoring/metrics
**AI 탐지·처리 속도 메트릭 조회** (F-034, F-035, F-036)

**Query Parameters**
```
metric_type   string   required   fps | latency | detection_accuracy | barcode_accuracy | gpu_usage
component     string   optional   motion_inference | device_control_api
start_date    string   required
end_date      string   required
period        string   optional   minutely | hourly | daily
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "metric_type": "fps",
    "component": "motion_inference",
    "avg_value": 28.5,
    "min_value": 22.1,
    "max_value": 30.0,
    "threshold": 25.0,
    "below_threshold_count": 3,
    "trend": [
      {
        "timestamp": "2026-05-01T14:00:00Z",
        "value": 28.5,
        "is_below_threshold": false
      }
    ]
  }
}
```

---

### GET /monitoring/device-status
**장비 상태 모니터링** (F-037)

**Response 200**
```json
{
  "success": true,
  "data": {
    "devices": [
      {
        "component": "depth_camera",
        "name": "OAK-D Pro",
        "status": "online",
        "temperature_c": 42.5,
        "memory_usage_pct": 68.2,
        "last_heartbeat_at": "2026-05-01T14:23:00Z"
      },
      {
        "component": "motor_controller",
        "name": "Jetson",
        "status": "online",
        "temperature_c": 55.1,
        "memory_usage_pct": 72.4,
        "last_heartbeat_at": "2026-05-01T14:23:00Z"
      }
    ]
  }
}
```

---

### GET /monitoring/system-logs
**시스템 로그 조회** (F-038)

**Query Parameters**
```
category     string   optional   ai_inference | system_hardware
keyword      string   optional
start_date   string   optional
end_date     string   optional
page         int      optional   default: 1
limit        int      optional   default: 20
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "items": [
      {
        "log_id": "syslog_001",
        "category": "ai_inference",
        "log_type": "fps_low",
        "message": "FPS 22.1 — 기준값(25.0) 이하",
        "component": "motion_inference",
        "created_at": "2026-05-01T14:23:00Z"
      }
    ],
    "total_count": 1
  }
}
```

---

## 7. 관리자 (Admin)

> 이 그룹은 super_admin, ops_manager 역할만 접근 가능하다.

---

### GET /admin/users
**사용자 목록 조회** (F-041)

**Response 200**
```json
{
  "success": true,
  "data": {
    "items": [
      {
        "user_id": "user_001",
        "username": "admin01",
        "email": "admin@site.com",
        "role": "ops_manager",
        "is_active": true,
        "last_login_at": "2026-05-01T09:00:00Z",
        "created_at": "2026-01-01T00:00:00Z"
      }
    ]
  }
}
```

---

### POST /admin/users
**사용자 생성** (F-041)

**Request**
```json
{
  "username": "field01",
  "email": "field01@site.com",
  "role": "field_manager",
  "site_id": "site_001"
}
```

**Response 201**
```json
{
  "success": true,
  "data": {
    "user_id": "user_002",
    "username": "field01",
    "temporary_password": "Temp1234!"
  }
}
```

---

### PATCH /admin/users/{user_id}
**사용자 정보 수정 / 비활성화** (F-041)

**Request**
```json
{
  "email": "new@site.com",
  "is_active": false
}
```

**Response 200**
```json
{ "success": true, "data": null }
```

---

### GET /admin/users/{user_id}/permissions
**사용자 Zone 권한 조회** (F-042)

**Response 200**
```json
{
  "success": true,
  "data": {
    "user_id": "user_002",
    "zone_permissions": [
      { "zone_id": "zone_A", "zone_name": "Zone A" }
    ]
  }
}
```

---

### POST /admin/users/{user_id}/permissions
**사용자 Zone 권한 부여** (F-042)

**Request**
```json
{
  "zone_ids": ["zone_A", "zone_B"]
}
```

**Response 201**
```json
{ "success": true, "data": null }
```

---

### DELETE /admin/users/{user_id}/permissions/{zone_id}
**사용자 Zone 권한 제거** (F-042)

**Response 200**
```json
{ "success": true, "data": null }
```

---

### GET /admin/skus
**SKU 마스터 목록 조회**

**Query Parameters**
```
keyword   string   optional   SKU명 검색
page      int      optional   default: 1
limit     int      optional   default: 20
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "items": [
      {
        "sku_id": "SKU-001",
        "sku_code": "880123",
        "sku_name": "아스피린 500mg",
        "category": "해열진통제",
        "unit": "정",
        "width_mm": 60.0,
        "depth_mm": 40.0,
        "height_mm": 20.0,
        "safety_stock": 5,
        "is_active": true
      }
    ],
    "total_count": 1
  }
}
```

---

### POST /admin/skus
**SKU 등록**

**Request**
```json
{
  "sku_code": "880124",
  "sku_name": "타이레놀 500mg",
  "category": "해열진통제",
  "unit": "정",
  "width_mm": 55.0,
  "depth_mm": 38.0,
  "height_mm": 18.0,
  "safety_stock": 10
}
```

**Response 201**
```json
{
  "success": true,
  "data": {
    "sku_id": "SKU-002",
    "sku_name": "타이레놀 500mg"
  }
}
```

---

### GET /admin/capacity-settings
**Capacity 설정 조회**

**Query Parameters**
```
sku_id   string   optional
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "items": [
      {
        "sku_id": "SKU-001",
        "sku_name": "아스피린 500mg",
        "slot_id": "A-3",
        "capacity": 20,
        "updated_at": "2026-04-01T00:00:00Z"
      }
    ]
  }
}
```

---

### PATCH /admin/capacity-settings
**Capacity 설정 변경**

**Request**
```json
{
  "sku_id": "SKU-001",
  "slot_id": "A-3",
  "capacity": 25
}
```

**Response 200**
```json
{ "success": true, "data": null }
```

---

## 8. 내부 수신 API (Internal)

> On-Premise Device Control API에서 호출하는 엔드포인트다. 외부 클라이언트에서는 접근하지 않는다.

---

### POST /internal/scan/result
**스캔 결과 수신 (SECTION_FINISH 시)** (F-028 연계)

Device Control API가 분석 서버로부터 `SECTION_FINISH`를 수신한 후 최종 스캔 결과를 전송한다.

**Request**
```json
{
  "scan_id": 101,
  "site_id": "site_001",
  "zone_id": "zone_A",
  "section_id": "sec_A1",
  "detected_item_count": 36,
  "read_success_count": 34,
  "read_fail_count": 2,
  "items": [
    {
      "item_id": 1,
      "sku": null,
      "barcode": "0075300094713",
      "ocr_text": "ABC-123 EXP 2026-08-30",
      "expiry_date": "2026-08-30",
      "read_success": true,
      "read_method": "barcode",
      "quantity": 1
    },
    {
      "item_id": 2,
      "sku": null,
      "barcode": null,
      "ocr_text": null,
      "expiry_date": null,
      "read_success": false,
      "read_method": null,
      "quantity": 1,
      "reason": "read_failed"
    }
  ],
  "slot_depth": [
    {
      "item_id": 1,
      "depth_map_url": "s3://...",
      "z_position_mm": 450
    }
  ],
  "image_before_url": "s3://bucket/scan_101_before.jpg",
  "image_after_url": "s3://bucket/scan_101_after.jpg"
}
```

> `slot_depth`는 SSAFY 측 Depth 계산을 위한 추가 요청 필드다. 기업측 협의 완료 전까지 블로커.

**Backend API 처리 순서**
```
1. scan_sessions 생성 (status: RUNNING)
2. items[] → scan_items에 저장
3. 각 item의 barcode로 SKU 마스터 매핑 시도
   → 성공: sku_id 확정, sku_identified: true
   → 실패: ocr_text로 보조 매핑 시도
     → 성공: sku_id 확정, sku_identified: true
     → 실패: UNKNOWN, sku_identified: false → scan_logs 기록
4. Depth Map + Z축 위치로 수량 delta 산출
5. batches 컬렉션 갱신 (FEFO 순서 유지)
6. inventory_events 생성
7. inventory_snapshots 생성 (MySQL)
8. scan_sessions 업데이트 (status: FINISHED, 집계값 저장)
9. Change Stream → Web Dashboard Push
```

**Response 201**
```json
{
  "success": true,
  "data": {
    "scan_id": 101,
    "section_total_quantity": 36,
    "identified_quantity": 34,
    "unknown_quantity": 2,
    "event_ids": ["evt_20260501_001"],
    "fefo_violations": []
  }
}
```

---

### POST /internal/scan/item-update
**retry 결과로 개별 item 갱신** (F-028 연계)

분석 서버 retry 응답으로 특정 item의 판독 결과가 갱신될 때 호출한다.

**Request**
```json
{
  "scan_id": 101,
  "section_id": "sec_A1",
  "item": {
    "item_id": 2,
    "sku": null,
    "barcode": "0075300094713",
    "ocr_text": "ABC-123 EXP 2026-09-10",
    "expiry_date": "2026-09-10",
    "read_success": true,
    "read_method": "ocr",
    "quantity": 1
  }
}
```

**Backend API 처리 순서**
```
1. scan_items에서 item_id 기준으로 도큐먼트 조회
2. barcode → ocr_text 순서로 SKU 매핑 재시도
3. scan_items 갱신 (sku_id, sku_identified, read_method)
4. 매핑 실패 시 scan_logs 기록
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "item_id": 2,
    "sku_id": "SKU-002",
    "sku_identified": true
  }
}
```