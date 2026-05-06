# MySQL ERD 설계

> 문서 유형: 내부 개발용
> 연관 문서: 02_시스템_아키텍처.md, 03_기능_명세.md, 04_mongodb_collections.md
> DB 구분: History Store (MySQL 8) — 마스터 데이터, 집계·이력, 정형 데이터

---

## 설계 원칙

- **MySQL**: 마스터 데이터, 집계·이력, 정형 데이터, JOIN이 필요한 관계형 데이터
- **MongoDB**: 실시간 이벤트, Change Stream 필요 데이터 (04_mongodb_collections.md 참조)
- **Redis**: Zone 상태 캐시, JWT 세션, 중복 이벤트 방지 키

---

## 테이블 목록

| # | 테이블명 | 분류 | 설명 |
|---|---|---|---|
| 1 | `sites` | 마스터 | 현장(창고) 정보 |
| 2 | `zones` | 마스터 | Zone 정보 |
| 3 | `sections` | 마스터 | Section 정보 |
| 4 | `slots` | 마스터 | Slot 정보 |
| 5 | `skus` | 마스터 | SKU 마스터 (상품 정보 + 사이즈) |
| 6 | `capacity_settings` | 설정 | SKU별 Capacity(Baseline) 설정 |
| 7 | `alert_settings` | 설정 | 알림 임계값 설정 |
| 8 | `users` | 계정 | 사용자 계정 |
| 9 | `zone_permissions` | 계정 | 사용자별 Zone 권한 |
| 10 | `monthly_consumption` | 집계 | SKU별 월간 소모량 |
| 11 | `kpi_snapshots` | 집계 | KPI 수치 이력 |
| 12 | `image_assets` | 이력 | S3 image URL 관리 |
| 13 | `purchase_orders` | 이력 | 발주 문서 (Post-MVP) |
| 14 | `purchase_order_items` | 이력 | 발주 항목 (Post-MVP) |

---

## 테이블 상세

---

### 1. `sites` — 현장 정보

MVP는 현장 1개이나 다중 현장 확장을 위해 설계 단계부터 포함한다. 모든 하위 테이블은 `site_id`를 외래키로 참조한다.

```sql
CREATE TABLE sites (
  site_id     VARCHAR(36)  PRIMARY KEY,           -- UUID
  site_name   VARCHAR(100) NOT NULL,
  address     VARCHAR(255),
  timezone    VARCHAR(50)  NOT NULL DEFAULT 'Asia/Seoul',
  is_active   BOOLEAN      NOT NULL DEFAULT TRUE,
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
```

---

### 2. `zones` — Zone 정보

```sql
CREATE TABLE zones (
  zone_id     VARCHAR(36)  PRIMARY KEY,
  site_id     VARCHAR(36)  NOT NULL,
  zone_name   VARCHAR(100) NOT NULL,               -- 예: Zone A
  description VARCHAR(255),

  -- 플로터 축 범위 (실제 물리 세계 mm 단위, 캘리브레이션 후 확정)
  x_max_mm    INT,                                 -- X축 최대 이동 거리
  y_max_mm    INT,                                 -- Y축 최대 이동 거리
  z_min_mm    INT,                                 -- Z축 최소 이격거리 (카메라 보호)
  z_max_mm    INT,                                 -- Z축 최대 이동 거리
  z_optimal_mm INT,                               -- Z축 최적 촬영 거리

  is_active   BOOLEAN      NOT NULL DEFAULT TRUE,
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

  FOREIGN KEY (site_id) REFERENCES sites(site_id)
);
```

---

### 3. `sections` — Section 정보

```sql
CREATE TABLE sections (
  section_id   VARCHAR(36)  PRIMARY KEY,
  zone_id      VARCHAR(36)  NOT NULL,
  site_id      VARCHAR(36)  NOT NULL,
  section_name VARCHAR(100) NOT NULL,              -- 예: SEC-A1
  description  VARCHAR(255),
  is_active    BOOLEAN      NOT NULL DEFAULT TRUE,
  created_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

  FOREIGN KEY (zone_id)  REFERENCES zones(zone_id),
  FOREIGN KEY (site_id)  REFERENCES sites(site_id)
);
```

---

### 4. `slots` — Slot 정보

```sql
CREATE TABLE slots (
  slot_id      VARCHAR(36)  PRIMARY KEY,
  section_id   VARCHAR(36)  NOT NULL,
  zone_id      VARCHAR(36)  NOT NULL,
  site_id      VARCHAR(36)  NOT NULL,
  slot_name    VARCHAR(50)  NOT NULL,              -- 예: A-3
  position_x   INT,                               -- 선반 내 가로 위치 (좌에서 몇 번째)
  position_y   INT,                               -- 선반 내 세로 위치 (위에서 몇 번째)

  -- 플로터 이동 기준 좌표 (실제 물리 세계 mm 단위)
  -- /set-position SECTION 호출 시 이 값을 참조
  start_x_mm   INT,                               -- Section 시작점 X좌표
  start_y_mm   INT,                               -- Section 시작점 Y좌표
  start_z_mm   INT,                               -- Section 촬영 Z좌표 (z_optimal_mm 기본값)

  z_axis_baseline_mm INT,                         -- 빈 슬롯 기준 Z축 값 (Depth 캘리브레이션용)
  is_active    BOOLEAN      NOT NULL DEFAULT TRUE,
  created_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

  FOREIGN KEY (section_id) REFERENCES sections(section_id),
  FOREIGN KEY (zone_id)    REFERENCES zones(zone_id),
  FOREIGN KEY (site_id)    REFERENCES sites(site_id)
);
```

---

### 5. `skus` — SKU 마스터

SKU 기본 정보와 Depth 계산에 필요한 사이즈를 통합한다. SKU 1개당 사이즈 1개(1:1 관계)이며, SKU 조회 시 항상 사이즈도 함께 필요하므로 단일 테이블로 관리한다.

```sql
CREATE TABLE skus (
  sku_id          VARCHAR(36)    PRIMARY KEY,
  site_id         VARCHAR(36)    NOT NULL,
  sku_code        VARCHAR(100)   NOT NULL,         -- 바코드 또는 내부 코드
  sku_name        VARCHAR(200)   NOT NULL,         -- 상품명
  category        VARCHAR(100),                   -- 상품 분류
  unit            VARCHAR(50),                    -- 단위 (개, 박스, 정 등)

  -- Depth 기반 수량 산출용 사이즈 마스터
  -- 수량 delta = 부피 delta ÷ (width_mm × depth_mm × height_mm)
  width_mm        DECIMAL(8,2),                   -- 가로 (mm)
  depth_mm        DECIMAL(8,2),                   -- 세로 (mm)
  height_mm       DECIMAL(8,2),                   -- 높이 (mm)

  safety_stock    INT            NOT NULL DEFAULT 0,  -- 안전 재고 기준 (F-013)
  is_active       BOOLEAN        NOT NULL DEFAULT TRUE,
  created_at      DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at      DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

  UNIQUE KEY uq_site_sku_code (site_id, sku_code),
  FOREIGN KEY (site_id) REFERENCES sites(site_id)
);
```

---

### 6. `capacity_settings` — SKU별 Capacity 설정

SKU별 적정 보유 수량 기준을 관리한다. Post-MVP에서 소비 패턴 예측(F-021) 연동 시 자동 조정 추천값이 이 테이블에 반영된다.

```sql
CREATE TABLE capacity_settings (
  id              BIGINT       AUTO_INCREMENT PRIMARY KEY,
  site_id         VARCHAR(36)  NOT NULL,
  sku_id          VARCHAR(36)  NOT NULL,
  slot_id         VARCHAR(36),                    -- NULL이면 SKU 전체 기준
  capacity        INT          NOT NULL,          -- 적정 보유 수량
  updated_by      VARCHAR(36)  NOT NULL,          -- 수정한 사용자 ID
  updated_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,

  UNIQUE KEY uq_site_sku_slot (site_id, sku_id, slot_id),
  FOREIGN KEY (site_id) REFERENCES sites(site_id),
  FOREIGN KEY (sku_id)  REFERENCES skus(sku_id),
  FOREIGN KEY (slot_id) REFERENCES slots(slot_id)
);
```

---

### 7. `alert_settings` — 알림 임계값 설정

알림 발송 기준값을 관리한다. 사이트별로 다른 기준을 적용할 수 있다.

```sql
CREATE TABLE alert_settings (
  id              BIGINT       AUTO_INCREMENT PRIMARY KEY,
  site_id         VARCHAR(36)  NOT NULL,
  alert_type      VARCHAR(50)  NOT NULL,          -- 알림 타입 (아래 목록 참조)
  threshold_value INT          NOT NULL,          -- 임계값
  threshold_unit  VARCHAR(20)  NOT NULL,          -- days | qty | percent
  is_active       BOOLEAN      NOT NULL DEFAULT TRUE,
  updated_by      VARCHAR(36)  NOT NULL,
  updated_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,

  UNIQUE KEY uq_site_alert_type (site_id, alert_type),
  FOREIGN KEY (site_id) REFERENCES sites(site_id)
);
```

**alert_type 기본값 예시**

| alert_type | threshold_value | threshold_unit | 설명 |
|---|---|---|---|
| `expiry_warning` | 30 | days | D-30 이내 유통기한 임박 경고 |
| `expiry_critical` | 7 | days | D-7 이내 유통기한 위험 |
| `stock_shortage` | 0 | qty | 안전 재고 이하 시 경고 |
| `fps_low` | 25 | fps | FPS 기준값 이하 시 알림 |
| `ocr_accuracy_low` | 80 | percent | OCR 정확도 임계값 |

---

### 8. `users` — 사용자 계정

```sql
CREATE TABLE users (
  user_id         VARCHAR(36)  PRIMARY KEY,
  site_id         VARCHAR(36)  NOT NULL,
  username        VARCHAR(100) NOT NULL UNIQUE,
  email           VARCHAR(200) NOT NULL UNIQUE,
  password_hash   VARCHAR(255) NOT NULL,
  role            VARCHAR(50)  NOT NULL,          -- super_admin | ops_manager | field_manager | ai_monitor
  is_active       BOOLEAN      NOT NULL DEFAULT TRUE,
  is_first_login  BOOLEAN      NOT NULL DEFAULT TRUE,  -- 최초 로그인 강제 변경 (F-043)
  last_login_at   DATETIME,
  created_by      VARCHAR(36),
  created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

  FOREIGN KEY (site_id)    REFERENCES sites(site_id)
);
```

**role 목록**

| 값 | 설명 |
|---|---|
| `super_admin` | 슈퍼어드민 |
| `ops_manager` | 운영 관리자 |
| `field_manager` | 현장 재고 관리자 |
| `ai_monitor` | AI 모니터링 담당자 |

---

### 9. `zone_permissions` — 사용자별 Zone 권한

현장 재고 관리자에게 특정 Zone의 열람 권한을 부여한다 (F-042).

```sql
CREATE TABLE zone_permissions (
  id          BIGINT      AUTO_INCREMENT PRIMARY KEY,
  user_id     VARCHAR(36) NOT NULL,
  zone_id     VARCHAR(36) NOT NULL,
  granted_by  VARCHAR(36) NOT NULL,              -- 권한 부여한 관리자 ID
  granted_at  DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,

  UNIQUE KEY uq_user_zone (user_id, zone_id),
  FOREIGN KEY (user_id) REFERENCES users(user_id),
  FOREIGN KEY (zone_id) REFERENCES zones(zone_id)
);
```

---

### 10. `monthly_consumption` — SKU별 월간 소모량

피킹 이벤트 발생 시 소모량을 누적 집계하여 월별로 저장한다. F-009(재고 현황 대시보드)의 금월 소모량 컬럼 데이터 소스.

```sql
CREATE TABLE monthly_consumption (
  id              BIGINT       AUTO_INCREMENT PRIMARY KEY,
  site_id         VARCHAR(36)  NOT NULL,
  sku_id          VARCHAR(36)  NOT NULL,
  year            SMALLINT     NOT NULL,          -- 예: 2026
  month           TINYINT      NOT NULL,          -- 1~12
  total_qty       INT          NOT NULL DEFAULT 0, -- 해당 월 총 소모량
  picking_count   INT          NOT NULL DEFAULT 0, -- 피킹 이벤트 횟수
  updated_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

  UNIQUE KEY uq_site_sku_ym (site_id, sku_id, year, month),
  FOREIGN KEY (site_id) REFERENCES sites(site_id),
  FOREIGN KEY (sku_id)  REFERENCES skus(sku_id)
);
```

---

### 11. `kpi_snapshots` — KPI 수치 이력

KPI 대시보드(F-020)에서 사용하는 핵심 지표를 주기적으로 스냅샷으로 저장한다.

```sql
CREATE TABLE kpi_snapshots (
  id                  BIGINT       AUTO_INCREMENT PRIMARY KEY,
  site_id             VARCHAR(36)  NOT NULL,
  snapshot_date       DATE         NOT NULL,      -- 집계 기준일
  inventory_accuracy  DECIMAL(5,2),               -- 재고 정확도 (%)
  fefo_compliance     DECIMAL(5,2),               -- FEFO 준수율 (%)
  ocr_success_rate    DECIMAL(5,2),               -- OCR 인식 성공률 (%)
  detection_accuracy  DECIMAL(5,2),               -- AI 탐지 정확도 (%)
  false_positive_rate DECIMAL(5,2),               -- 오탐률 (%)
  total_picking       INT,                        -- 총 출고 건수
  total_replenishment INT,                        -- 총 입고 건수
  fefo_violation_count INT,                       -- FEFO 위반 건수
  created_at          DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,

  UNIQUE KEY uq_site_date (site_id, snapshot_date),
  FOREIGN KEY (site_id) REFERENCES sites(site_id)
);
```

---

### 12. `image_assets` — S3 image URL 관리

S3에 저장된 이미지·영상의 URL을 관리한다. Backend API는 이 테이블의 URL을 통해 S3 이미지를 참조한다 (NF-020).

```sql
CREATE TABLE image_assets (
  id            BIGINT       AUTO_INCREMENT PRIMARY KEY,
  site_id       VARCHAR(36)  NOT NULL,
  asset_type    VARCHAR(50)  NOT NULL,            -- 이미지 유형 (아래 목록)
  reference_id  VARCHAR(100) NOT NULL,            -- 연관 ID (scan_id, event_id 등)
  s3_url        VARCHAR(500) NOT NULL,            -- S3 object URL
  file_size_kb  INT,                             -- 파일 크기 (KB)
  created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,

  INDEX idx_reference (asset_type, reference_id),
  FOREIGN KEY (site_id) REFERENCES sites(site_id)
);
```

**asset_type 목록**

| 값 | 설명 |
|---|---|
| `scan_before` | 플로터 촬영 Before 이미지 |
| `scan_after` | 플로터 촬영 After 이미지 |
| `ocr_failure` | OCR 최종 실패 원본 이미지 |
| `motion_failure` | 탐지 임계값 이하 장면 동영상 |

---

### 13. `purchase_orders` — 발주 문서 `Post-MVP`

소비 패턴 예측(F-021) 결과로 자동 생성된 발주 문서를 관리한다.

```sql
CREATE TABLE purchase_orders (
  order_id      VARCHAR(36)  PRIMARY KEY,
  site_id       VARCHAR(36)  NOT NULL,
  status        VARCHAR(20)  NOT NULL DEFAULT 'pending', -- pending | approved | rejected
  total_items   INT          NOT NULL DEFAULT 0,
  note          TEXT,
  created_by    VARCHAR(36)  NOT NULL,            -- system | user_id
  reviewed_by   VARCHAR(36),                     -- 승인/거부한 관리자 ID
  reviewed_at   DATETIME,
  reject_reason TEXT,
  created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

  FOREIGN KEY (site_id) REFERENCES sites(site_id)
);
```

---

### 14. `purchase_order_items` — 발주 항목 `Post-MVP`

발주 문서의 SKU별 상세 항목을 관리한다.

```sql
CREATE TABLE purchase_order_items (
  id                  BIGINT      AUTO_INCREMENT PRIMARY KEY,
  order_id            VARCHAR(36) NOT NULL,
  sku_id              VARCHAR(36) NOT NULL,
  recommended_qty     INT         NOT NULL,       -- 권장 발주 수량
  approved_qty        INT,                        -- 승인된 수량 (수정 승인 시)
  estimated_stockout  DATE,                       -- 예상 소진일
  created_at          DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,

  FOREIGN KEY (order_id) REFERENCES purchase_orders(order_id),
  FOREIGN KEY (sku_id)   REFERENCES skus(sku_id)
);
```

---

## 테이블 관계도 (ERD 요약)

```
sites
  ├── zones
  │     └── sections
  │           └── slots
  ├── skus
  │     └── capacity_settings
  ├── alert_settings
  ├── users
  │     └── zone_permissions → zones
  ├── monthly_consumption → skus
  ├── kpi_snapshots
  ├── image_assets
  └── purchase_orders
        └── purchase_order_items → skus
```

---

## 인덱스 전략 요약

| 테이블 | 주요 인덱스 | 용도 |
|---|---|---|
| `zones` | `site_id` | 현장별 Zone 목록 |
| `skus` | `site_id, sku_code` (UNIQUE) | 바코드 기반 SKU 조회 |
| `monthly_consumption` | `site_id, sku_id, year, month` (UNIQUE) | 월간 소모량 집계 |
| `kpi_snapshots` | `site_id, snapshot_date` (UNIQUE) | 날짜별 KPI 조회 |
| `image_assets` | `asset_type, reference_id` | scan_id 기반 이미지 조회 |
| `users` | `username`, `email` (UNIQUE) | 로그인 조회 |

---

## 추후 고려사항

- **파티셔닝**: `monthly_consumption`, `kpi_snapshots`는 데이터가 누적되면 `snapshot_date` 기준 파티셔닝 검토
- **soft delete**: 모든 마스터 테이블은 `is_active` 플래그로 논리 삭제. 물리 삭제 없음
- **감사 로그**: 설정 변경(`capacity_settings`, `alert_settings`) 이력은 MongoDB `alerts` 컬렉션의 사용자 로그로 관리