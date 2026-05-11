# 05. 데이터베이스 설계

세 가지 저장소를 용도별로 분리하여 운영한다.

| 저장소 | 역할 |
|---|---|
| **MySQL 8** (History Store) | 마스터 데이터, 집계·이력, 정형 데이터, JOIN 필요 데이터 |
| **MongoDB 6** (Event Store, Replica Set rs0) | 실시간 이벤트, 쓰기 빈도 높은 데이터, Change Stream 대상 |
| **Redis 7** (Cache / Dedup) | 알림 상태, JWT 블랙리스트, 중복 방지 키 |

---

## 1. MySQL — `aura` DB

### 테이블 목록 (16개)

| # | 테이블 | 분류 | 설명 |
|---|---|---|---|
| 1 | `sites` | 마스터 | 현장(창고) 정보 |
| 2 | `zones` | 마스터 | Zone 정보 (물리 좌표 포함) |
| 3 | `sections` | 마스터 | Section 정보 |
| 4 | `plotters` | 마스터 | 플로터(이동형 OAK-D Pro) — ADR-015 |
| 5 | `plotter_sections` | 매핑 | 플로터-Section N:M — ADR-015 |
| 6 | `slots` | 마스터 | Slot 정보 (그리드 좌표 + 물리 좌표) |
| 7 | `skus` | 마스터 | SKU 마스터 (다국어, SKU별 유통기한 임계값) |
| 8 | `users` | 계정 | 사용자 계정 |
| 9 | `zone_permissions` | 계정 | 사용자별 Zone 권한 |
| 10 | `capacity_settings` | 설정 | SKU별 기준 수량 (`standard_qty`) |
| 11 | `alert_settings` | 설정 | 알림 임계값 |
| 12 | `monthly_consumption` | 집계 | SKU별 월간 소모량 |
| 13 | `kpi_snapshots` | 집계 | KPI 수치 이력 |
| 14 | `image_assets` | 이력 | S3 이미지 URL 관리 |
| 15 | `purchase_orders` | 이력 | 발주 문서 (Post-MVP) |
| 16 | `purchase_order_items` | 이력 | 발주 항목 (Post-MVP) |

### 공간 계층
```
Zone → Section → Slot → Batch (Mongo)

※ Rack 레이어 미도입 — plotters + plotter_sections 매핑으로 대체 (ADR-015)
```

---

### 1.1 `sites`
```sql
CREATE TABLE sites (
  site_id     VARCHAR(36)  PRIMARY KEY,
  site_name   VARCHAR(100) NOT NULL,
  address     VARCHAR(255),
  timezone    VARCHAR(50)  NOT NULL DEFAULT 'Asia/Seoul',
  is_active   BOOLEAN      NOT NULL DEFAULT TRUE,
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
```

### 1.2 `zones`
```sql
CREATE TABLE zones (
  zone_id      VARCHAR(36)  PRIMARY KEY,
  site_id      VARCHAR(36)  NOT NULL,
  zone_name    VARCHAR(100) NOT NULL,
  description  VARCHAR(255),
  -- 플로터 축 범위 (실측 후 확정)
  x_max_mm     INT,
  y_max_mm     INT,
  z_min_mm     INT,
  z_max_mm     INT,
  z_optimal_mm INT,
  is_active    BOOLEAN      NOT NULL DEFAULT TRUE,
  created_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (site_id) REFERENCES sites(site_id)
);
```

### 1.3 `sections`
```sql
CREATE TABLE sections (
  section_id   VARCHAR(36)  PRIMARY KEY,
  zone_id      VARCHAR(36)  NOT NULL,
  site_id      VARCHAR(36)  NOT NULL,
  section_name VARCHAR(100) NOT NULL,
  description  VARCHAR(255),
  is_active    BOOLEAN      NOT NULL DEFAULT TRUE,
  created_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (zone_id) REFERENCES zones(zone_id),
  FOREIGN KEY (site_id) REFERENCES sites(site_id)
);
```

### 1.4 `plotters` (ADR-015)
```sql
CREATE TABLE plotters (
  plotter_id   VARCHAR(36)  PRIMARY KEY,
  site_id      VARCHAR(36)  NOT NULL,
  plotter_name VARCHAR(100) NOT NULL,
  status       ENUM('idle','scanning','error','offline')
                            NOT NULL DEFAULT 'offline',
  created_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (site_id) REFERENCES sites(site_id)
);
```

### 1.5 `plotter_sections` — N:M 매핑 (ADR-015)
```sql
CREATE TABLE plotter_sections (
  plotter_id  VARCHAR(36)  NOT NULL,
  section_id  VARCHAR(36)  NOT NULL,
  priority    INT          NOT NULL DEFAULT 1,    -- 낮을수록 우선
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (plotter_id, section_id),
  FOREIGN KEY (plotter_id) REFERENCES plotters(plotter_id),
  FOREIGN KEY (section_id) REFERENCES sections(section_id)
);
```
- 플로터 1대 ↔ Section 여러 개
- Section 1개 ↔ 플로터 여러 대
- 현장 확장 시 행 추가만으로 매핑 변경

### 1.6 `slots`
```sql
CREATE TABLE slots (
  slot_id            VARCHAR(36)  PRIMARY KEY,
  section_id         VARCHAR(36)  NOT NULL,
  zone_id            VARCHAR(36)  NOT NULL,
  site_id            VARCHAR(36)  NOT NULL,
  slot_name          VARCHAR(50)  NOT NULL,
  position_x         INT,                          -- 그리드 가로
  position_y         INT,                          -- 그리드 세로
  -- 플로터 이동 기준 좌표 (mm, 캘리브레이션 후 등록)
  start_x_mm         INT,
  start_y_mm         INT,
  start_z_mm         INT,
  z_axis_baseline_mm INT,                         -- 빈 슬롯 기준 Z (Depth 계산용)
  is_active          BOOLEAN      NOT NULL DEFAULT TRUE,
  created_at         DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at         DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (section_id) REFERENCES sections(section_id),
  FOREIGN KEY (zone_id)    REFERENCES zones(zone_id),
  FOREIGN KEY (site_id)    REFERENCES sites(site_id)
);
```

### 1.7 `skus`
```sql
CREATE TABLE skus (
  sku_id        VARCHAR(36)   PRIMARY KEY,
  site_id       VARCHAR(36)   NOT NULL,
  sku_code      VARCHAR(100)  NOT NULL,
  sku_name      VARCHAR(200)  NOT NULL,
  sku_name_en   VARCHAR(200)  NULL,                -- 다국어 영문명 (ADR-011)
  category      VARCHAR(100),
  unit          VARCHAR(50),
  width_mm      DECIMAL(8,2),
  depth_mm      DECIMAL(8,2),
  height_mm     DECIMAL(8,2),
  safety_stock  INT           NOT NULL DEFAULT 0,
  warning_days  INT           NULL DEFAULT NULL,   -- NULL이면 alert_settings 기본값 (ADR-012)
  critical_days INT           NULL DEFAULT NULL,
  is_active     BOOLEAN       NOT NULL DEFAULT TRUE,
  created_at    DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_site_sku_code (site_id, sku_code),
  FOREIGN KEY (site_id) REFERENCES sites(site_id)
);
```

### 1.8 `users` / `zone_permissions`
```sql
CREATE TABLE users (
  user_id        VARCHAR(36)  PRIMARY KEY,
  site_id        VARCHAR(36)  NOT NULL,
  username       VARCHAR(100) NOT NULL UNIQUE,
  email          VARCHAR(200) NOT NULL UNIQUE,
  password_hash  VARCHAR(255) NOT NULL,
  role           VARCHAR(50)  NOT NULL,             -- super_admin | ops_manager | field_manager | ai_monitor
  is_active      BOOLEAN      NOT NULL DEFAULT TRUE,
  is_first_login BOOLEAN      NOT NULL DEFAULT TRUE,
  last_login_at  DATETIME,
  created_by     VARCHAR(36),
  created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (site_id) REFERENCES sites(site_id)
);

CREATE TABLE zone_permissions (
  id         BIGINT      AUTO_INCREMENT PRIMARY KEY,
  user_id    VARCHAR(36) NOT NULL,
  zone_id    VARCHAR(36) NOT NULL,
  granted_by VARCHAR(36) NOT NULL,
  granted_at DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_user_zone (user_id, zone_id),
  FOREIGN KEY (user_id) REFERENCES users(user_id),
  FOREIGN KEY (zone_id) REFERENCES zones(zone_id)
);
```

권한 단위는 **Zone 유지** — section/rack 단위 권한 미도입 (ADR-015 결정 4).

### 1.9 `capacity_settings` / `alert_settings`
```sql
CREATE TABLE capacity_settings (
  id           BIGINT      AUTO_INCREMENT PRIMARY KEY,
  site_id      VARCHAR(36) NOT NULL,
  sku_id       VARCHAR(36) NOT NULL,
  slot_id      VARCHAR(36),                        -- NULL이면 SKU 전체 기준
  standard_qty INT         NOT NULL,                -- ADR-011 (capacity → standard_qty)
  updated_by   VARCHAR(36) NOT NULL,
  updated_at   DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  created_at   DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_site_sku_slot (site_id, sku_id, slot_id),
  FOREIGN KEY (site_id) REFERENCES sites(site_id),
  FOREIGN KEY (sku_id)  REFERENCES skus(sku_id),
  FOREIGN KEY (slot_id) REFERENCES slots(slot_id)
);

CREATE TABLE alert_settings (
  id              BIGINT      AUTO_INCREMENT PRIMARY KEY,
  site_id         VARCHAR(36) NOT NULL,
  alert_type      VARCHAR(50) NOT NULL,
  threshold_value INT         NOT NULL,
  threshold_unit  VARCHAR(20) NOT NULL,             -- days | qty | percent | fps
  is_active       BOOLEAN     NOT NULL DEFAULT TRUE,
  updated_by      VARCHAR(36) NOT NULL,
  updated_at      DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  created_at      DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_site_alert_type (site_id, alert_type),
  FOREIGN KEY (site_id) REFERENCES sites(site_id)
);
```

### `alert_settings` 초기값
```
expiry_warning   30 days      stock_overstock 105 percent
expiry_critical   7 days      stock_watch      95 percent
out_of_stock      0 qty       stock_warning    70 percent
fps_low          25 fps       stock_critical   20 percent
ocr_accuracy_low 80 percent
```

### 1.10 집계·이력 테이블
- `monthly_consumption` (`site_id, sku_id, year, month` UNIQUE)
- `kpi_snapshots` (`site_id, snapshot_date` UNIQUE)
- `image_assets` (S3 URL 관리, `asset_type + reference_id` 인덱스)
- `purchase_orders` / `purchase_order_items` (Post-MVP)

### 1.11 ERD 요약
```
sites
 ├─ zones
 │   └─ sections ── plotter_sections ── plotters
 │        └─ slots
 ├─ skus ── capacity_settings
 ├─ alert_settings
 ├─ users ── zone_permissions → zones
 ├─ monthly_consumption → skus
 ├─ kpi_snapshots
 ├─ image_assets
 └─ purchase_orders ── purchase_order_items → skus
```

### 1.12 시드 데이터 (개발용)
```
site-001       AURA 병원 창고
admin          username=admin, password=Admin1234!
zone-A,B       2개
sec-A1,A2,B1,B2  4개
slot-X#-#      각 Section당 3개 (총 12개)
plotter-001    전체 4 Section 담당 (priority 1~4)
sku-001~006    아스피린/타이레놀/이부프로펜/아목시실린/오메프라졸/세티리진
capacity_settings  sku 별 standard_qty=20 (sku-004,005=15)
```

---

## 2. MongoDB — `aura` DB

### 컬렉션 목록 (9개)

| # | 컬렉션 | 설명 | Change Stream |
|---|---|---|---|
| 1 | `inventory_events` | 입출고(피킹/보충) 이벤트 | ✅ insert |
| 2 | `batches` | 슬롯별 배치 현황 (FEFO) | ✅ update/insert |
| 3 | `scan_sessions` | 스캔 세션 단위 기록 | — |
| 4 | `scan_items` | 스캔 항목 (item 단위) | — |
| 5 | `alerts` | 알림 이벤트 | ✅ insert |
| 6 | `scan_logs` | 스캔 실패·저신뢰 로그 | — |
| 7 | `motion_logs` | 모션 감지 실패·오탐 로그 | — |
| 8 | `zone_access_events` | Zone 진입·이탈 이벤트 | — |
| 9 | `detection_metrics` | AI 감지 메트릭 (TTL 30일) | — |

---

### 2.1 `batches`

슬롯별 배치 현황. FEFO 판정의 기준 데이터.

```json
{
  "site_id":    "site-001",
  "zone_id":    "zone-A",
  "section_id": "sec-A1",
  "slot_id":    "slot-A1-1",
  "sku_id":     "sku-001",
  "batches": [
    {
      "batch_id":      "batch-001",
      "expiry_date":   "2026-06-01T00:00:00Z",
      "qty":           5,
      "registered_at": "...",
      "source":        "manual"          // manual | scan
    }
  ],
  "total_qty":       13,
  "fefo_status":     "compliant",        // compliant | violation | unknown
  "last_updated_at": "..."
}
```

`batches[]` 는 항상 `expiry_date` 오름차순. 가장 앞이 `batch_1` (FEFO 1순위).

**인덱스**
```
{ site_id: 1, slot_id: 1 }                  // unique
{ site_id: 1, sku_id: 1 }
{ "batches.expiry_date": 1 }
{ fefo_status: 1 }
```

---

### 2.2 `inventory_events`

```json
{
  "event_id":      "evt_scan_xxxxxxxxx",
  "site_id":       "site-001",
  "event_type":    "picking",          // picking | replenishment
  "zone_id":       "zone-A",
  "section_id":    "sec-A1",
  "slot_id":       "slot-A1-1",
  "sku_id":        "sku-001",
  "scan_id":       1715350000000,
  "before_qty":    8,
  "after_qty":     5,
  "delta_qty":     -3,
  "fefo_compliant": true,
  "detected_by":   "system",
  "batches_affected": ["batch-001", "batch-002"],
  "created_at":    "..."
}
```

**인덱스**
```
{ site_id: 1, created_at: -1 }
{ sku_id: 1, created_at: -1 }
{ slot_id: 1, created_at: -1 }
{ event_type: 1, created_at: -1 }
```

---

### 2.3 `scan_sessions` / `scan_items`

```json
// scan_sessions
{
  "scan_id":               1715350000000,
  "site_id":               "site-001",
  "zone_id":               "zone-A",
  "section_id":            "sec-A1",
  "status":                "FINISHED",   // RUNNING | FINISHED | FAILED
  "section_total_quantity": 36,
  "identified_quantity":    34,
  "unknown_quantity":        2,
  "read_success_count":     34,
  "read_fail_count":         2,
  "fefo_violation_count":    0,
  "started_at":  "...",
  "finished_at": "...",
  "created_at":  "..."
}
```

```json
// scan_items
{
  "scan_id":         1715350000000,
  "section_id":      "sec-A1",
  "item_id":         1,
  "slot_id":         "slot-A1-1",
  "sku_id":          "sku-001",
  "barcode":         "8801234567001",
  "ocr_text":        "ABC-123 EXP 2026-08-30",
  "expiry_date":     "2026-08-30",
  "read_success":    true,
  "read_method":     "barcode",
  "sku_identified":  true,
  "confidence":      0.94,
  "created_at":      "...",
  "updated_at":      "..."
}
```

**인덱스**
```
scan_sessions: { scan_id: 1 } unique, { site_id, section_id, created_at: -1 }
scan_items   : { scan_id, item_id } unique, { section_id, created_at: -1 }
```

---

### 2.4 `alerts`

```json
{
  "alert_id":   "alert_xxxxxxxxxxxx",
  "site_id":    "site-001",
  "alert_type": "expiry_warning",        // 아래 표 참조
  "status":     "unread",                 // unread | read | dismissed
  "target": {
    "sku_id":         "sku-001",
    "slot_id":        "slot-A1-1",
    "batch_id":       "batch-001",
    "days_remaining": 25
  },
  "message":    "유통기한 25일 남음",
  "created_at": "..."
}
```

**alert_type**
```
expiry_warning, expiry_critical, expired
stock_watch, stock_warning, stock_critical, out_of_stock, stock_overstock
fefo_violation
```

**인덱스**
```
{ site_id: 1, status: 1, created_at: -1 }
{ site_id: 1, alert_type: 1, created_at: -1 }
{ "target.sku_id": 1, created_at: -1 }
```

---

### 2.5 `scan_logs` (저신뢰 + 매핑 실패)

ADR-017 기준: confidence 80% 미만 슬롯은 본 컬렉션에 기록 후 배치 갱신 스킵.

```json
{
  "scan_id":        1715350000000,
  "site_id":        "site-001",
  "zone_id":        "zone-A",
  "section_id":     "sec-A1",
  "slot_id":        "slot-A1-1",
  "item_id":        2,
  "failure_reason": "confidence_low",     // confidence_low | sku_mapping_failed | barcode_unreadable | ...
  "barcode":        null,
  "ocr_text":       "??? EXP",
  "confidence":     0.42,
  "retry_count":    0,
  "created_at":     "..."
}
```

---

### 2.6 기타 컬렉션
- `motion_logs` — 모션 감지 실패·오탐 (`log_type`: false_positive / false_negative / low_confidence)
- `zone_access_events` — Zone 진입·이탈, dwell_time_sec
- `detection_metrics` — fps / latency / detection_accuracy / barcode_accuracy / gpu_usage. **TTL 30일**

### Change Stream 활용 요약

| 컬렉션 | 트리거 | Push 대상 |
|---|---|---|
| `inventory_events` | insert | `inventory_update` emit |
| `batches` | update / insert | `inventory_update` emit |
| `alerts` | insert | `alert` emit |

---

## 3. Redis 상태 키

```
expiry_status:{site_id}:{sku_id}:{batch_id}
  value: normal | expiry_warning | expiry_critical | expired

stock_status:{site_id}:{sku_id}:{slot_id}
  value: normal | watch | warning | critical | out_of_stock | overstock

jwt_blacklist:{jti}                 # 로그아웃 시 등록, JWT 만료 시각까지 TTL
```

스케줄러는 이 키와 비교하여 **상태 변화 시에만** alerts insert (ADR-012).

---

## 4. 추후 고려사항

| 항목 | 메모 |
|---|---|
| `monthly_consumption`, `kpi_snapshots` 파티셔닝 | 누적 후 `snapshot_date` 기준 |
| MongoDB 샤딩 | 다중 site 확장 시 `site_id` 기준 |
| Change Stream resume token | 네트워크 단절 시 유실 방지, Redis에 저장 |
| 감사 로그 | 설정 변경 이력 저장 정책 미확정 |
| TTL 인덱스 확장 | `scan_logs` 등 보관 기간 검토 |
