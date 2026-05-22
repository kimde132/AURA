# MongoDB 컬렉션 모델 명세

> AURA 프로젝트 도큐먼트 데이터베이스 (MongoDB 6.0, `aura` database, replica set `rs0`)
> 정본: `infra/mongodb/init-indexes.js`, `infra/mongodb/init-data.js`

## 1. 개요

### 1-1. 역할
- **스캔 결과·이벤트·로그·풍부 저장**
- 스키마 유연성 (SSS 응답 변화 흡수)
- batches 배열 같은 nested 구조
- **Change Stream**으로 실시간 변경 감지

### 1-2. 운영 환경
| 항목 | 값 |
|---|---|
| 엔진 | MongoDB 6.0 (`mongo:6`) |
| 구성 | **Replica Set `rs0`** (단일 노드, Change Stream 활성화) |
| 인증 | keyFile + admin 계정 |
| Database | `aura` |
| 컬렉션 수 | 10개 |

### 1-3. 컬렉션 목록

| 카테고리 | 컬렉션 | 시드 행 수 |
|---|---|---|
| 재고 | batches, inventory_events | 18·~78 |
| 스캔 이력 | scan_sessions, scan_items, scan_logs | ~30·~120·~12 |
| 이벤트·알림 | zone_access_events, alerts | ~40·16 |
| AI 모니터링 | motion_logs, detection_metrics | ~20·84 |
| 설정 | calibrations | 2 |

## 2. 컬렉션 관계 다이어그램

```mermaid
erDiagram
    batches ||--o{ batches_array : "embedded"
    inventory_events ||--o{ batches_affected : "embedded array"
    scan_sessions ||--o{ scan_items : "via scan_id"
    scan_sessions ||--o{ scan_logs : "via scan_id"
    scan_sessions ||--o| inventory_events : "via scan_id (선택)"
    alerts }o--|| sites : "cross-ref MySQL"
    batches }o--|| sites : "cross-ref MySQL"
    batches }o--|| sku : "cross-ref MySQL skus"
    batches }o--|| sections : "cross-ref MySQL sections"

    batches {
        ObjectId _id
        VARCHAR site_id "cross-ref MySQL sites"
        VARCHAR zone_id "cross-ref MySQL zones"
        INT section_id "cross-ref MySQL sections"
        VARCHAR sku_id "cross-ref MySQL skus"
        INT total_qty
        VARCHAR fefo_status
        DATETIME last_updated_at
        ARRAY batches "embedded batch entries"
    }

    inventory_events {
        ObjectId _id
        VARCHAR event_id
        VARCHAR site_id
        VARCHAR zone_id
        INT section_id
        VARCHAR sku_id
        VARCHAR event_type "picking | replenishment"
        INT before_qty
        INT after_qty
        INT delta_qty
        BOOLEAN fefo_compliant
        VARCHAR detected_by
        INT scan_id "cross-ref scan_sessions (선택)"
        DATETIME created_at
        ARRAY batches_affected "5필드 dict array"
    }

    scan_sessions {
        ObjectId _id
        INT scan_id
        VARCHAR site_id
        VARCHAR zone_id
        INT section_id
        VARCHAR plotter_id
        VARCHAR status "ACCEPTED|SCANNING|FINISHED|ABORTED"
        VARCHAR trigger_source "access|manual"
        DATETIME started_at
        DATETIME finished_at
        INT section_total_quantity
        INT identified_quantity
        INT unknown_quantity
        BOOLEAN is_initial_scan
        ARRAY status_history
    }

    scan_items {
        ObjectId _id
        INT scan_id
        INT section_id
        INT item_id
        VARCHAR sku_id
        VARCHAR barcode
        VARCHAR ocr_text
        VARCHAR expiry_date "YYYY-MM-DD"
        BOOLEAN read_success
        VARCHAR read_method "barcode|ocr"
        BOOLEAN sku_identified
        INT retry_count
        DATETIME created_at
        DATETIME updated_at
    }

    scan_logs {
        ObjectId _id
        INT scan_id
        VARCHAR site_id
        VARCHAR zone_id
        INT section_id
        VARCHAR failure_reason
        DECIMAL confidence
        INT retry_count
        VARCHAR raw_ocr_text
        DATETIME created_at
    }

    zone_access_events {
        ObjectId _id
        VARCHAR site_id
        VARCHAR zone_id
        VARCHAR camera_id
        VARCHAR event_type "PLOTTER_ENTER|PLOTTER_EXIT"
        INT person_count
        BOOLEAN access_confirmed
        INT dwell_time_sec
        DATETIME created_at
    }

    alerts {
        ObjectId _id
        VARCHAR alert_id
        VARCHAR site_id
        VARCHAR alert_type "stock_warning|stock_critical|out_of_stock|stock_overstock|expiry_warning|expiry_critical|fefo_violation|scan_anomaly|system_health"
        VARCHAR severity "info|warning|critical"
        VARCHAR title
        VARCHAR message
        DOCUMENT target
        VARCHAR status "pending|in_process|completed"
        DATETIME created_at
        DATETIME read_at
        DATETIME completed_at
    }

    motion_logs {
        ObjectId _id
        VARCHAR log_id
        VARCHAR site_id
        VARCHAR zone_id
        VARCHAR camera_id
        VARCHAR log_type "false_positive|low_confidence|false_negative"
        DECIMAL detection_confidence
        VARCHAR motion_pattern
        DATETIME created_at
    }

    detection_metrics {
        ObjectId _id
        VARCHAR site_id
        VARCHAR component
        VARCHAR metric_type "fps|barcode_accuracy|detection_accuracy"
        DECIMAL value
        DECIMAL threshold
        BOOLEAN is_below_threshold
        DATETIME measured_at
    }

    calibrations {
        ObjectId _id
        VARCHAR site_id
        VARCHAR camera_id
        DOCUMENT camera_resolution
        ARRAY plotters
        ARRAY sections
        DATETIME updated_at
    }
```

## 3. 컬렉션 상세

### 3-1. `batches` — 재고 정본 (site·zone·section·sku 단위)

**용도**: 현재 재고 상태. (site, zone, section, sku) 단위로 1 doc. expiry_date별 batch 배열로 보관 (ADR-044).

**Document 구조**:
```javascript
{
  _id: ObjectId,
  site_id: "site-001",
  zone_id: "zone-A",
  section_id: 1,                          // INT (ADR-028)
  sku_id: "sku-001",                      // MySQL skus 참조
  total_qty: 15,                          // batches[] qty 합산
  fefo_status: "compliant" | "violated" | "unknown",
  last_updated_at: ISODate,
  batches: [                              // expiry_date별 batch 배열
    {
      batch_id: "batch-1001a",
      expiry_date: "2026-08-20",          // YYYY-MM-DD string (ADR-044 + 형식 통일)
      qty: 15,
      registered_at: ISODate,
      source: "manual" | "scan"
    },
    // 더 많은 batch...
  ]
}
```

**인덱스**:
- `{site_id: 1, zone_id: 1, section_id: 1, sku_id: 1}` UNIQUE
- `{site_id: 1, last_updated_at: -1}`
- `{site_id: 1, "batches.expiry_date": 1}` (FEFO 정렬)

### 3-2. `inventory_events` — 재고 변동 이벤트

**용도**: picking·replenishment delta 이벤트. 절대값 reconcile (ADR-041) 결과로 발생.

**Document 구조**:
```javascript
{
  _id: ObjectId,
  event_id: "evt-0001",
  site_id: "site-001",
  zone_id: "zone-A",
  section_id: 1,
  sku_id: "sku-001",
  event_type: "picking" | "replenishment",
  before_qty: 20,                         // reconcile 전
  after_qty: 17,                          // reconcile 후
  delta_qty: -3,                          // after - before (음수 picking)
  fefo_compliant: true,                   // FEFO 위반 시 false
  detected_by: "system",
  scan_id: 1716200000001,                 // (선택) 매칭되는 scan_sessions.scan_id
  created_at: ISODate,
  batches_affected: [                     // dict 5필드 정합 (이전 string list legacy 폐기)
    {
      batch_id: "batch-1001a",
      expiry_date: "2026-08-20",
      qty_before: 20,
      qty_after: 17,
      qty_delta: -3
    }
  ]
}
```

**인덱스**:
- `{site_id: 1, created_at: -1}`
- `{sku_id: 1, created_at: -1}`
- `{site_id: 1, section_id: 1, created_at: -1}`
- `{event_id: 1}` UNIQUE

### 3-3. `scan_sessions` — 스캔 세션 메타

**용도**: 한 스캔의 시작·종료·상태 추적. DCA가 `_handle_section_finish`에서 finalize.

**Document 구조**:
```javascript
{
  _id: ObjectId,
  scan_id: 1716200000001,                 // INT (ADR-028)
  site_id: "site-001",
  zone_id: "zone-A",
  section_id: 1,
  plotter_id: "plotter-001",
  status: "ACCEPTED" | "SCANNING" | "ANALYZING" | "FINISHED" | "ABORTED",
  trigger_source: "access" | "manual",    // 자동(AI) vs 수동(BE /scans)
  started_at: ISODate,
  finished_at: ISODate | null,
  section_total_quantity: 17,             // SSS detected_item_count
  identified_quantity: 17,                // sku 매핑 성공 개수
  unknown_quantity: 0,                    // 매핑 실패 또는 read_fail
  is_initial_scan: false,                 // last_scanned_at IS NULL 판정 (ADR-042)
  read_success_count: 17,
  read_fail_count: 0,
  fefo_violation_count: 0,
  detected_item_count: 17,
  confirmed_count: 17,
  pending_count: 0,
  retry_count_total: 0,
  skipped_count: 0,
  status_history: [
    {status: "ACCEPTED", at: ISODate, ...},
    {status: "FINISHED", at: ISODate, summary: {...}}
  ]
}
```

**인덱스**:
- `{scan_id: 1}` UNIQUE
- `{site_id: 1, section_id: 1, finished_at: -1}` (Last Scan Information)
- `{site_id: 1, status: 1, finished_at: -1}`

### 3-4. `scan_items` — 스캔 결과 item 단위

**용도**: 한 scan_session 안의 각 detected item. SSS 응답 items를 doc per item으로 보존.

**Document 구조**:
```javascript
{
  _id: ObjectId,
  scan_id: 1716200000001,
  section_id: 1,
  item_id: 1,                             // SSS 응답 내 item_id
  sku_id: "sku-001" | null,
  barcode: "8809999999999",
  ocr_text: "타이레놀 500mg",
  expiry_date: "2026-08-20" | null,
  read_success: true,
  read_method: "barcode" | "ocr",
  sku_identified: true,
  retry_count: 0,
  created_at: ISODate,
  updated_at: ISODate
}
```

**인덱스**:
- `{scan_id: 1, item_id: 1}` UNIQUE
- `{scan_id: 1}` (find_scan_items 조회)

### 3-5. `scan_logs` — 스캔 실패·이상 로그

**용도**: `read_failed`, `sku_mapping_failed`, `barcode_unreadable`, `image_blurry`, `auto_created_sku` 등 실패 사유 기록.

**Document 구조**:
```javascript
{
  _id: ObjectId,
  scan_id: 1716200000001,
  site_id: "site-001",
  zone_id: "zone-A",
  section_id: 1,
  failure_reason: "ocr_low_confidence",
  confidence: 0.52,
  retry_count: 2,
  raw_ocr_text: "AMOXIC1LL1N",
  created_at: ISODate
}
```

**인덱스**:
- `{scan_id: 1}`
- `{site_id: 1, created_at: -1}`

### 3-6. `zone_access_events` — PLOTTER_ENTER/EXIT 누적

**용도**: AI 카메라가 사람 감지 시 발행. 분석용·DCA 게이팅용.

**Document 구조**:
```javascript
{
  _id: ObjectId,
  site_id: "site-001",
  zone_id: "zone-A",
  camera_id: "camera-001",
  event_type: "PLOTTER_ENTER" | "PLOTTER_EXIT",
  person_count: 1,
  access_confirmed: true,
  dwell_time_sec: 120,
  created_at: ISODate
}
```

**인덱스**:
- `{site_id: 1, zone_id: 1, created_at: -1}`
- `{created_at: -1}` (aggregation)

### 3-7. `alerts` — 재고·유통기한·시스템 알림

**용도**: 알림 라이프사이클 (`pending` → `in_process` → `completed`). Change Stream으로 FE 즉시 전파.

**Document 구조**:
```javascript
{
  _id: ObjectId,
  alert_id: "alert-0001",
  site_id: "site-001",
  alert_type: "stock_warning" | "stock_critical" | "out_of_stock"
            | "stock_overstock" | "expiry_warning" | "expiry_critical"
            | "fefo_violation" | "scan_anomaly" | "system_health",
  severity: "info" | "warning" | "critical",
  title: "재고 임박",
  message: "타이레놀 500mg 재고 부족 (현재 3/4)",
  status: "pending" | "in_process" | "completed",
  target: {
    sku_id: "sku-001",
    display_name: "타이레놀 500mg",
    section_id: 1,
    zone_id: "zone-A",
    zone_name: "처방약",
    section_name: "항생제 코너",
    current_qty: 3,
    standard_qty: 4,
    capacity_rate: 0.75,
    batch_id: "batch-1001a" | null
  },
  created_at: ISODate,
  read_at: ISODate | null,
  completed_at: ISODate | null
}
```

**인덱스**:
- `{alert_id: 1}` UNIQUE
- `{site_id: 1, status: 1, created_at: -1}`
- `{site_id: 1, alert_type: 1, status: 1}`

### 3-8. `motion_logs` — AI 카메라 모니터링

**용도**: false_positive·low_confidence 등 AI 인식 품질 로그. detection_metrics와 짝.

**Document 구조**:
```javascript
{
  _id: ObjectId,
  log_id: "motion-0001",
  site_id: "site-001",
  zone_id: "zone-A",
  camera_id: "camera-001",
  log_type: "false_positive" | "low_confidence" | "false_negative",
  detection_confidence: 0.62,
  motion_pattern: "shadow" | "partial_occlusion" | "lighting_change" | "fast_motion" | ...,
  created_at: ISODate
}
```

**인덱스**:
- `{site_id: 1, created_at: -1}`

### 3-9. `detection_metrics` — AI 메트릭 시계열

**용도**: 일자별 site별 fps·barcode_accuracy·detection_accuracy. KPI 그래프용.

**Document 구조**:
```javascript
{
  _id: ObjectId,
  site_id: "site-001",
  component: "ai-detector",
  metric_type: "fps" | "barcode_accuracy" | "detection_accuracy",
  value: 28.5,
  threshold: 25.0,
  is_below_threshold: false,
  measured_at: ISODate
}
```

**인덱스**:
- `{site_id: 1, metric_type: 1, measured_at: -1}`

### 3-10. `calibrations` — 카메라 ROI 픽셀 좌표 (ADR-034)

**용도**: 카메라 해상도 + 플로터·섹션별 픽셀 ROI 보관. MySQL `camera_roi_mappings`는 ID 매핑, pixel 좌표는 여기.

**Document 구조**:
```javascript
{
  _id: ObjectId,
  site_id: "site-001",
  camera_id: "camera-001",
  camera_resolution: { width: 1920, height: 1080 },
  plotters: [
    { plotter_id: "plotter-001", region: {x:100, y:100, w:800, h:600} }
  ],
  sections: [
    { section_code: "S-1", region: {x:100, y:100, w:200, h:200} },
    // ...
  ],
  updated_at: ISODate
}
```

**인덱스**:
- `{site_id: 1, camera_id: 1}` UNIQUE

## 4. Cross-DB 참조 (논리적, FK 없음)

MongoDB의 다음 필드는 **MySQL과 ID로만 연결**됩니다 (외래 참조는 BE 코드 책임):

| MongoDB 필드 | MySQL 참조 | 비고 |
|---|---|---|
| `site_id` (모든 컬렉션) | `sites.site_id` | 권한·multi-tenancy 키 |
| `zone_id` (대부분) | `zones.zone_id` | |
| `section_id` (batches·events·scan_*) | `sections.section_id` | ADR-028 INT 통일 |
| `sku_id` (batches·events·scan_items) | `skus.sku_id` | barcode 매핑 결과 |
| `plotter_id` (scan_sessions·calibrations) | `plotters.plotter_id` | |
| `user_id` (alerts.target — 필요 시) | `users.user_id` | |

FK 제약은 없으므로 BE 코드에서 정합성 보장:
- `_map_sku`: barcode → `skus` 조회 → 결과로 sku_id 결정
- `find_sections`: MongoDB doc의 section_id로 `sections` join

## 5. Change Stream 활용

### 5-1. 구독 컬렉션 (3개)
```python
# backend/app/core/changestream.py
db.inventory_events.watch([{"$match":{"operationType":"insert"}}])
db.batches.watch([{"$match":{"operationType":{"$in":["insert","update","replace"]}}}], full_document="updateLookup")
db.alerts.watch([{"$match":{"operationType":"insert"}}])
```

### 5-2. Socket.io 전파
| Change Stream | emit 이벤트 | room |
|---|---|---|
| inventory_events insert | `inventory_update` (type=inventory_event) | `site_{site_id}` |
| batches insert/update/replace | `inventory_update` (type=batches) | `site_{site_id}` |
| alerts insert | `alert` | `site_{site_id}` |

**multi-tenancy**: site별 room 격리. 다른 site 사용자에게 안 보임.

## 6. 마이그레이션 이력

| 날짜 | 파일 | 내용 |
|---|---|---|
| 2026-05-20 | `infra/mongodb/migrations/20260520_scan_id_int_unify.js` | scan_id string → int 통일 (ADR-028/030) |
| 2026-05-21 | `infra/mongodb/migrations/20260521_expiry_date_to_string.js` | batches[].expiry_date / batches_affected[].expiry_date datetime → 'YYYY-MM-DD' string. legacy string list → dict 5 필드 변환 |

모든 마이그레이션 **멱등** — 이미 변환된 doc 자동 skip.

## 7. 관련 ADR

- ADR-028 / 030 — section_id·scan_id INT 통일
- ADR-033 — event_type (PLOTTER_ENTER/EXIT)
- ADR-041 — 절대값 reconcile
- ADR-042 — 초기 스캔 분기
- ADR-044 — batch by expiry_date (배열 임베디드)
- ADR-009 — Pushgateway (관제, 미활성)
- ADR-012 — 알림 발송 정책

## 8. 변경 이력

| 날짜 | 변경 |
|---|---|
| 2026-05-19 | 초안 — 9 컬렉션 |
| 2026-05-20 | scan_items / zone_access_events 추가 — 10 컬렉션 |
| 2026-05-21 | expiry_date string 통일 + 산출물 제출용 분리 |
