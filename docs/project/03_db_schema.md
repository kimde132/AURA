# 03. DB 스키마

## MySQL (aura DB)

### 테이블 목록 (20개)
```
customers, regions                              # 최상위 계층 (고객사 → 지역)
sites, zones, sections                          # 현장 → 구역 → 섹션
skus, users, zone_permissions                   # SKU 마스터·계정·권한
capacity_settings, alert_settings               # 기준값·임계값
monthly_consumption, kpi_snapshots              # 집계·이력
image_assets, purchase_orders, purchase_order_items, refill_requests  # 외부 자산·발주·보충
plotters, plotter_sections                      # 플로터 마스터·N:M 매핑
camera_roi_mappings, password_reset_requests    # 정형 매핑·리셋 요청
```

### 계층 구조 (customers → regions → sites → zones → sections)

```
customers (C-1: AURA Hospital Group)
   └── regions (R-1: Korea, customer_id=C-1)
         └── sites (site-001, region_id=R-1)
               └── zones (zone-A, zone-B)
                     └── sections (S-1 ~ S-4)
```

`/auth/me`의 access_scope 4단계(`customer_ids` / `region_ids` / `warehouse_ids` / `zone_ids`)가 이 계층에서 산출됨. `auth_repo.get_user_by_id`가 4단계 LEFT JOIN으로 customer_name/region_name까지 채움.

### 주요 변경사항
```
skus
  + sku_name_en VARCHAR(200) NULL  (다국어)
  + warning_days INT NULL          (SKU별 유통기한 경고 임계값, NULL=alert_settings 사용)
  + critical_days INT NULL         (SKU별 유통기한 위험 임계값, NULL=alert_settings 사용)
  + is_temp BOOLEAN NOT NULL DEFAULT FALSE  (미등록 바코드 자동 생성 임시 SKU 플래그)
  - width_mm / depth_mm / height_mm  (ADR-025 갱신 2026-05-19 영구 폐기, 컬럼 제거 — depth 기반 수량 계산 폐기)

capacity_settings
  capacity → standard_qty (컬럼명 변경)
  slot_id  → section_id   (ADR-020, slot 제거)

plotters (신규, ADR-015)
  플로터 마스터 (이동형 OAK-D Pro 카메라)

plotter_sections (신규, ADR-015)
  플로터-Section N:M 매핑 (priority 포함)

slots (제거, ADR-020)
  → section_id 가 재고 관리 최소 단위
```

### sections 테이블 구조 (ADR-015 정규화, 2026-05-19)
```
section_id   INT          PK AUTO_INCREMENT  -- SSS section_id 전달용 (DB PK)
section_name VARCHAR(100) NOT NULL           -- 표시용
section_code VARCHAR(20)  NOT NULL UK        -- AI 임베딩용 짧은 코드 S-N (ADR-030)
zone_id      VARCHAR(36)  NOT NULL FK → zones
x_mm         DECIMAL(7,1) NULL               -- 절대 좌표 X (mm)
y_mm         DECIMAL(7,1) NULL               -- 절대 좌표 Y (mm)
z_mm         DECIMAL(7,1) NULL               -- Z 오프셋 (NULL이면 move_z 스킵)
camera_id    VARCHAR(50)  NULL               -- 담당 고정 카메라
last_scanned_at DATETIME  NULL               -- NULL=초기 스캔 (ADR-042)
is_active    BOOLEAN      NOT NULL DEFAULT TRUE
created_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
updated_at   DATETIME     NULL ON UPDATE CURRENT_TIMESTAMP

정규화: section_no, plotter_id는 plotter_sections로 이전 (ADR-015 N:M 완전 표현).
미포함 (Deprecated): image_roi_x1/y1/x2/y2, site_id, description, shelf_depth_mm
```

### camera_roi_mappings 테이블 구조 (현행)
```
id          BIGINT       PK AUTO_INCREMENT
site_id     VARCHAR(36)  NOT NULL FK → sites
camera_id   VARCHAR(50)  NOT NULL
plotter_id  VARCHAR(36)  NOT NULL FK → plotters
zone_id     VARCHAR(36)  NULL     FK → zones
section_id  INT          NULL     FK → sections
description VARCHAR(200) NULL
created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
updated_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP

UNIQUE KEY (camera_id, plotter_id)
```

### plotters 테이블 구조
```
plotter_id    VARCHAR(36)  PK
site_id       VARCHAR(36)  FK → sites
plotter_name  VARCHAR(100) NOT NULL
status        VARCHAR(20)  NOT NULL DEFAULT 'idle'
                           -- idle | scanning | error | offline
created_at    DATETIME
updated_at    DATETIME
```

### plotter_sections 테이블 구조 (ADR-015 정규화)
```
plotter_id  VARCHAR(36)  PK_FK → plotters
section_id  INT          PK_FK → sections
section_no  INT          NOT NULL    -- 임베디드 goto_sec.num (plotter 시점 식별자)
priority    INT          NOT NULL DEFAULT 1
                         -- 동일 Section 다수 플로터 담당 시 우선순위
created_at  DATETIME

PRIMARY KEY (plotter_id, section_id)
UNIQUE KEY uq_plotter_section_no (plotter_id, section_no)
```

### alert_settings 초기값
```
expiry_warning:  30일
expiry_critical: 7일
stock_overstock: 105%
stock_watch:     95%
stock_warning:   70%
stock_critical:  20%
out_of_stock:    0 qty
fps_low:         25fps
ocr_accuracy_low: 80%
```

### skus 초기 데이터
```
sku-001: 아스피린 500mg / Aspirin 500mg
sku-002: 타이레놀 500mg / Tylenol 500mg
sku-003: 이부프로펜 200mg / Ibuprofen 200mg
sku-004: 아목시실린 250mg / Amoxicillin 250mg
sku-005: 오메프라졸 20mg / Omeprazole 20mg
sku-006: 세티리진 10mg / Cetirizine 10mg
```

### capacity_settings 초기값
```
모든 SKU: standard_qty = 20 (sku-004, sku-005는 15)
section_id = NULL (SKU 전체 기준)
```

---

## MongoDB (aura DB)

### 컬렉션 목록 (9개)
```
inventory_events  → 재고 변동 이력
batches           → Section·SKU 단위 배치 현황 (FEFO)
scan_sessions     → 스캔 세션
scan_items        → 스캔 항목 (분석 서버 item_id 단위, ADR-020)
alerts            → 알림
scan_logs         → 스캔 실패 로그
motion_logs       → 모션 감지 로그
zone_access_events → Zone 접근 이벤트
detection_metrics → AI 감지 메트릭 (TTL 30일)
```

### scan_items 도큐먼트 구조 (v2 — save_status 추가)
```json
{
  "scan_id": 1716098400000,
  "section_id": 1,
  "item_id": 1,
  "sku_id": "sku-001",
  "barcode": "8801234567890",
  "expiry_date": "2026-06-01",
  "read_success": true,
  "sku_identified": true,
  "read_method": "barcode",
  "reason": null,
  "quantity": 1,
  "retry_count": 0,
  "save_status": "CONFIRMED",
  "save_reason": null,
  "column_status": "SAFE_COLUMN",
  "created_at": "...",
  "updated_at": "..."
}
```
`save_status` 값: `CONFIRMED` | `PENDING` | `RETRY_REQUIRED` | `SKIPPED`  
`column_status` 값: `SAFE_COLUMN` | `RETRY_COLUMN` | `CLIPPED_COLUMN` | `PAST_CLIPPED_COLUMN`  
저장 대상: `save_status = "CONFIRMED"` 인 아이템만 저장 (v1 하위 호환: 필드 없을 경우 `CONFIRMED` 처리)

### batches 도큐먼트 구조 (ADR-020 — slot_id 제거)
```json
{
  "site_id": "site-001",
  "zone_id": "zone-A",
  "section_id": 1,
  "sku_id": "sku-001",
  "batches": [
    {
      "batch_id": "batch-001",
      "expiry_date": "2026-06-01T00:00:00Z",
      "qty": 5,
      "registered_at": "...",
      "source": "manual"
    }
  ],
  "total_qty": 13,
  "fefo_status": "compliant",
  "last_updated_at": "..."
}
```
UNIQUE key: `(site_id, section_id, sku_id)` — 한 섹션에 같은 SKU 의 배치 묶음 1개.

### alerts 도큐먼트 구조
```json
{
  "alert_id": "alert_xxx",
  "site_id": "site-001",
  "alert_type": "expiry_warning",
  "severity": "warning",
  "title": "유통기한 경고",
  "status": "pending",
  "target": {
    "sku_id": "sku-001",
    "section_id": 1,
    "batch_id": "batch-001",
    "days_remaining": 25
  },
  "message": "유통기한 25일 남음",
  "created_at": "..."
}
```
`status` 허용값: `pending` | `in_process` | `completed` | `cancelled`

### Redis 상태 키
```
expiry_status:{site_id}:{sku_id}:{batch_id}
  value: normal | expiry_warning | expiry_critical | expired

stock_status:{site_id}:{sku_id}:{section_id}
  value: normal | watch | warning | critical | out_of_stock | overstock
```
