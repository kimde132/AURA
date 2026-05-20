# ERD — MySQL + MongoDB

> 데이터 모델 다이어그램. MySQL은 마스터·정형·이력, MongoDB는 스캔 결과·이벤트·로그·풍부 저장.
> 정본: `infra/mysql/init/01_ddl.sql`, `infra/mongodb/init-indexes.js` + 도큐먼트 본문은 BE repo 코드.

## 1. MySQL — 마스터·정형 데이터

```mermaid
erDiagram
    customers ||--o{ regions : "1:N"
    regions ||--o{ sites : "1:N"
    sites ||--o{ zones : "1:N"
    sites ||--o{ plotters : "1:N"
    sites ||--o{ skus : "1:N"
    sites ||--o{ users : "1:N"
    sites ||--o{ capacity_settings : "1:N"
    sites ||--o{ alert_settings : "1:N"
    sites ||--o{ monthly_consumption : "1:N"
    sites ||--o{ kpi_snapshots : "1:N"
    sites ||--o{ image_assets : "1:N"
    sites ||--o{ purchase_orders : "1:N"
    sites ||--o{ refill_requests : "1:N"
    sites ||--o{ camera_roi_mappings : "1:N"

    zones ||--o{ sections : "1:N"
    zones ||--o{ zone_permissions : "1:N"
    zones ||--o{ camera_roi_mappings : "1:N"

    sections ||--o{ plotter_sections : "1:N"
    sections ||--o{ capacity_settings : "1:N"
    sections ||--o{ camera_roi_mappings : "1:N"

    plotters ||--o{ plotter_sections : "1:N"
    plotters ||--o{ camera_roi_mappings : "1:N"

    skus ||--o{ capacity_settings : "1:N"
    skus ||--o{ monthly_consumption : "1:N"
    skus ||--o{ purchase_order_items : "1:N"
    skus ||--o{ refill_requests : "1:N"

    users ||--o{ zone_permissions : "1:N"
    users ||--o{ refill_requests : "1:N (requested_by)"
    users ||--o{ password_reset_requests : "1:N"

    purchase_orders ||--o{ purchase_order_items : "1:N"

    customers {
        VARCHAR customer_id PK
        VARCHAR customer_name
        BOOLEAN is_active
    }
    regions {
        VARCHAR region_id PK
        VARCHAR customer_id FK
        VARCHAR region_name
    }
    sites {
        VARCHAR site_id PK
        VARCHAR region_id FK
        VARCHAR site_name
        VARCHAR timezone
    }
    zones {
        VARCHAR zone_id PK
        VARCHAR site_id FK
        VARCHAR zone_name
        INT x_max_mm
        INT y_max_mm
        INT z_optimal_mm
    }
    sections {
        INT section_id PK "AUTO_INCREMENT"
        VARCHAR section_code UK "S-N (ADR-030/032)"
        VARCHAR zone_id FK
        DECIMAL x_mm
        DECIMAL y_mm
        DECIMAL z_mm
        VARCHAR camera_id
        DATETIME last_scanned_at "NULL=초기 스캔 (ADR-042)"
    }
    plotters {
        VARCHAR plotter_id PK
        VARCHAR site_id FK
        VARCHAR plotter_name
        ENUM status "idle|scanning|error|offline"
    }
    plotter_sections {
        VARCHAR plotter_id PK_FK
        INT section_id PK_FK
        INT section_no "UK (plotter_id, section_no) — goto_sec.num"
        INT priority
    }
    skus {
        VARCHAR sku_id PK
        VARCHAR site_id FK
        VARCHAR sku_code "UK (site_id, sku_code)"
        VARCHAR sku_name
        VARCHAR sku_name_en "다국어"
        VARCHAR barcode
        BOOLEAN is_temp "F6 — 미등록 자동 SKU"
        INT safety_stock
        INT warning_days "NULL=alert_settings 기본"
        INT critical_days "NULL=alert_settings 기본"
    }
    users {
        VARCHAR user_id PK
        VARCHAR site_id FK
        VARCHAR username UK
        VARCHAR email UK
        VARCHAR role "super_admin|ops_manager|field_manager|ai_monitor"
        BOOLEAN is_first_login
    }
    zone_permissions {
        BIGINT id PK
        VARCHAR user_id FK
        VARCHAR zone_id FK
        VARCHAR granted_by
    }
    capacity_settings {
        BIGINT id PK
        VARCHAR site_id FK
        VARCHAR sku_id FK
        INT section_id FK "NULL=SKU 전체 기준"
        INT standard_qty
    }
    alert_settings {
        BIGINT id PK
        VARCHAR site_id FK
        VARCHAR alert_type "UK (site_id, alert_type)"
        INT threshold_value
        VARCHAR threshold_unit
    }
    monthly_consumption {
        BIGINT id PK
        VARCHAR site_id FK
        VARCHAR sku_id FK
        SMALLINT year
        TINYINT month
        INT total_qty
        INT picking_count
    }
    kpi_snapshots {
        BIGINT id PK
        VARCHAR site_id FK
        DATE snapshot_date
        DECIMAL inventory_accuracy
        DECIMAL fefo_compliance
        DECIMAL ocr_success_rate
        DECIMAL detection_accuracy
    }
    image_assets {
        BIGINT id PK
        VARCHAR site_id FK
        VARCHAR asset_type "scan"
        VARCHAR reference_id "scan_id (F5)"
        VARCHAR s3_url "S3 key"
        INT file_size_kb
    }
    purchase_orders {
        VARCHAR order_id PK
        VARCHAR site_id FK
        VARCHAR status "pending|..."
        TEXT note
    }
    purchase_order_items {
        BIGINT id PK
        VARCHAR order_id FK
        VARCHAR sku_id FK
        INT recommended_qty
        INT approved_qty
        DATE estimated_stockout
    }
    refill_requests {
        VARCHAR request_id PK
        VARCHAR site_id FK
        VARCHAR sku_id FK
        INT requested_qty
        VARCHAR status "pending|in_review|approved|rejected"
        VARCHAR requested_by FK
        VARCHAR handled_by FK
    }
    camera_roi_mappings {
        BIGINT id PK
        VARCHAR site_id FK
        VARCHAR camera_id
        VARCHAR plotter_id FK "F4 — 타입 불일치"
        VARCHAR zone_id FK
        INT section_id FK
    }
    password_reset_requests {
        VARCHAR request_id PK
        VARCHAR user_id FK
        VARCHAR username_or_email
        VARCHAR status "pending|completed"
    }
```

---

## 2. MongoDB — 스캔·이벤트·로그

```mermaid
erDiagram
    inventory_events {
        ObjectId _id PK
        VARCHAR site_id "cross-ref MySQL sites"
        VARCHAR sku_id "cross-ref MySQL skus"
        INT section_id "cross-ref MySQL sections"
        VARCHAR event_type "picking|replenishment"
        INT delta
        INT scan_qty
        INT before_qty
        DATETIME created_at
    }
    batches {
        ObjectId _id PK
        VARCHAR site_id
        VARCHAR zone_id
        INT section_id
        VARCHAR sku_id
        ARRAY batches "[{batch_id, expiry_date, qty, ...}]"
        INT total_qty
        VARCHAR fefo_status
        DATETIME last_updated_at
    }
    scan_sessions {
        ObjectId _id PK
        BIGINT scan_id UK "DCA 발급 또는 BE 발급"
        VARCHAR site_id
        INT section_id
        VARCHAR zone_id
        VARCHAR status "accepted|moving|scanning|analyzing|finished|error"
        ARRAY status_history "[{status, ts, current_action, error_message}]"
        VARCHAR trigger_source "access|manual"
        DATETIME finished_at
        INT section_total_quantity
        INT identified_quantity
        INT unknown_quantity
    }
    scan_items {
        ObjectId _id PK
        BIGINT scan_id "FK 의미 scan_sessions.scan_id"
        INT item_id "UK (scan_id, item_id)"
        INT section_id
        VARCHAR sku_id "nullable — 매핑 실패 시 null"
        VARCHAR barcode "GS1-128 (ADR-043)"
        DATE expiry_date "AI(17) 또는 SSS expiry"
        BOOLEAN read_success
        BOOLEAN sku_identified
        VARCHAR read_method "barcode|ocr|null"
        INT quantity
        INT retry_count
        VARCHAR save_status "CONFIRMED|PENDING|RETRY_REQUIRED|SKIPPED"
        VARCHAR column_status "SAFE_COLUMN|RETRY_COLUMN|CLIPPED_COLUMN|..."
        OBJECT label_bbox
        OBJECT barcode_bbox
        BOOLEAN needs_retry
    }
    alerts {
        ObjectId _id PK
        VARCHAR alert_id UK
        VARCHAR site_id
        VARCHAR alert_type "expiry_warning|expiry_critical|stock_*|..."
        VARCHAR severity "warning|critical"
        VARCHAR title
        VARCHAR status "pending|in_process|completed|cancelled"
        OBJECT target "{sku_id, section_id, batch_id, days_remaining}"
        VARCHAR message
    }
    scan_logs {
        ObjectId _id PK
        VARCHAR site_id
        BIGINT scan_id
        INT item_id
        INT section_id
        VARCHAR failure_reason
        DATETIME created_at
    }
    motion_logs {
        ObjectId _id PK
        VARCHAR site_id
        VARCHAR zone_id
        VARCHAR log_type
        DATETIME created_at
    }
    zone_access_events {
        ObjectId _id PK
        VARCHAR site_id
        VARCHAR zone_id
        VARCHAR camera_id
        BOOLEAN access_confirmed
        INT dwell_time_sec
        DATETIME created_at
    }
    detection_metrics {
        ObjectId _id PK
        VARCHAR site_id
        VARCHAR metric_type
        VARCHAR component
        FLOAT value
        BOOLEAN is_below_threshold
        DATETIME measured_at "TTL 30일"
    }

    scan_sessions ||--o{ scan_items : "scan_id (논리 관계)"
    scan_sessions ||--o{ scan_logs : "scan_id (논리 관계)"
    batches ||--o{ inventory_events : "section+sku 단위 갱신 흐름"
```

---

## 3. Cross-DB 참조 (논리적)

MongoDB의 다음 필드는 **MySQL과 ID로만 연결**됩니다 (FK 제약 없음, 외래 참조는 BE 코드 책임):

| MongoDB 필드 | MySQL 참조 | 비고 |
|---|---|---|
| `site_id` (모든 컬렉션) | `sites.site_id` | |
| `zone_id` | `zones.zone_id` | |
| `section_id` (INT) | `sections.section_id` | ADR-028/030 — INT 통일 |
| `sku_id` | `skus.sku_id` | |
| `camera_id` | `camera_roi_mappings.camera_id` | string 식별자 (PK 아님) |
| `target.batch_id` (alerts) | `batches.batches[].batch_id` (embedded) | MongoDB 내부 임베디드 참조 |

추가로:
- `image_assets.reference_id` (MySQL) → MongoDB `scan_sessions.scan_id` (논리 참조) — 현재 단일 컬럼이라 frame 단위 추적은 S3 key에 임베드 (`scan_image_upload_dca.md` §2-3).

---

## 4. 발견된 정합 이슈 (검증 단계)

ERD 작성 중 코드와 ADR·docs 사이 다음 불일치가 보입니다. 사용자와 함께 결정 후 정리.

| # | 위치 | 발견 | 영향 |
|---|---|---|---|
| **F1** | ~~`01_ddl.sql:145-147`~~ | ~~`skus.width_mm` / `depth_mm` / `height_mm` 컬럼~~ → **해소됨 (2026-05-20)**: DDL/seed/BE 코드에서 3 컬럼 제거 + `infra/mysql/migrations/20260520_skus_drop_physical_dimensions.sql` 운영 마이그레이션 추가. ADR-025 정합 완료. | ✅ 컬럼 제거 적용 |
| **F2** | ~~ADR-044 vs init-indexes.js~~ | 재검토 결과 **불일치 아님**. ADR-044가 정의한 batch 단위는 *임베디드 entry 단위*(`batches[]` 배열 element)이고, MongoDB doc 수준 unique `(site_id, section_id, sku_id)`는 init-indexes.js와 정합. ADR-044 본문에 doc vs 임베디드 구분 추가로 해소. | ✅ 본문 보강 완료 |
| **F3** | ~~`01_ddl.sql:87`~~ | ~~`sections.plotter_id` 비정규화·FK 제약 없음~~ → **해소됨 (2026-05-19)**: `section_no`/`plotter_id`를 `plotter_sections`로 이전. ADR-015 N:M 완전 표현. plan: `docs/plan/sections_normalization.md` | ✅ 정규화 적용 |
| **F4** | ~~`01_ddl.sql` plotter_id 타입~~ | F3 정규화 작업으로 `sections.plotter_id` 컬럼 자체가 제거되어 **자동 해소**. plotters / camera_roi_mappings / plotter_sections 모두 VARCHAR(36)으로 통일. | ✅ F3로 자동 해소 |
| **F5** | `01_ddl.sql:278-288` | `image_assets.reference_id VARCHAR(100)` 단일 컬럼. scan_image_upload plan에서 S3 key에 `section_id`/`frame_id`를 임베드하는 방향으로 결정. DDL 변경 없음(설계 의도). 다만 DDL/실 운영상 컬럼 추가가 필요해질 가능성 있음 — plan §7 후속. | 🟢 의도된 상태, 추가 처리는 미래 |
| **F6** | ~~`01_ddl.sql:150` skus.is_temp 미명시~~ | **해소됨 (2026-05-19)**: `03_db_schema.md` skus 주요 변경사항에 `is_temp` 한 줄 추가. | ✅ 문서 보강 완료 |
| **F7** | ~~scan_sessions 도큐먼트~~ | ~~`scan_id` 타입 string/int 혼재~~ → **해소됨 (2026-05-20)**: DCA `motion_service`·`scan_repo_memory`·헬퍼 시그니처를 int로 통일 (SSS analysis 호출 시점만 `str(scan_id)` 명시). BE 측 이미 int 정합. `infra/mongodb/20260520_scan_id_int_unify.js` 운영 마이그레이션 추가. ADR-028/030 정합. | ✅ int 통일 적용 |

## 5. 변경 이력

| 날짜 | 변경 |
|---|---|
| 2026-05-19 | 초안 작성 — MySQL 20 테이블 + MongoDB 9 컬렉션. 정합 이슈 F1~F7 발견 |
| 2026-05-19 | F3 해소 — sections 정규화 적용. section_no/plotter_id를 plotter_sections로 이전 |
| 2026-05-19 | F2/F4/F6 해소 — ADR-044 본문 보강(doc vs 임베디드), F3 정규화로 F4 자동 해소, 03_db_schema skus 변경사항 is_temp 추가 |
| 2026-05-20 | F1/F7 해소 — skus 물리치수 3 컬럼 제거 + scan_id int 통일. erd_followup_cleanup plan 폐기. 모든 정합 이슈 ✅ 종결 |
