# MySQL ERD 명세

> AURA 프로젝트 관계형 데이터베이스 (MySQL 8.0, `aura` schema, `utf8mb4_unicode_ci`)
> 정본: `infra/mysql/init/01_ddl.sql`

## 1. 개요

### 1-1. 역할
- **마스터·정형·이력 데이터** 저장
- 변경 빈도 낮고 관계가 정합되어야 하는 데이터
- 4단계 계층 권한 (customer → region → site → zone)
- 사용자·SKU·섹션 등 식별자 정본

### 1-2. 운영 환경
| 항목 | 값 |
|---|---|
| 엔진 | MySQL 8.0 (docker `mysql:8.0`) |
| 문자셋 | `utf8mb4` |
| Collation | `utf8mb4_unicode_ci` |
| 외래키 제약 | 모든 1:N·1:1 관계에 FK 강제 |
| 인덱스 | PK + 외래키 + 빈번 조회 컬럼 |

### 1-3. 테이블 목록 (16개)

| 카테고리 | 테이블 | 행 수 (시드) |
|---|---|---|
| 계층 | customers, regions, sites, zones, sections | 1·1·2·4·12 |
| 장치 | plotters, plotter_sections, camera_roi_mappings | 2·12·2 |
| 마스터 | skus, users, zone_permissions, capacity_settings | 18·4·1·20 |
| 이력·분석 | monthly_consumption, kpi_snapshots, image_assets, refill_requests | 108·60·5·0 |

## 2. ERD 다이어그램

```mermaid
erDiagram
    customers ||--o{ regions : "1:N"
    regions ||--o{ sites : "1:N"
    sites ||--o{ zones : "1:N"
    zones ||--o{ sections : "1:N"
    sites ||--o{ plotters : "1:N"
    sites ||--o{ skus : "1:N"
    sites ||--o{ users : "1:N"
    sites ||--o{ camera_roi_mappings : "1:N"
    sites ||--o{ monthly_consumption : "1:N"
    sites ||--o{ kpi_snapshots : "1:N"
    sites ||--o{ image_assets : "1:N"
    sites ||--o{ refill_requests : "1:N"

    plotters }o--o{ sections : "via plotter_sections (N:M)"
    plotter_sections }|--|| plotters : "FK"
    plotter_sections }|--|| sections : "FK"

    skus ||--o{ capacity_settings : "1:N"
    sections ||--o{ capacity_settings : "1:N"

    sections ||--o{ camera_roi_mappings : "1:1 (선택)"

    users ||--o{ zone_permissions : "1:N"
    zones ||--o{ zone_permissions : "1:N"

    skus ||--o{ monthly_consumption : "1:N"
    skus ||--o{ refill_requests : "1:N"

    customers {
        VARCHAR(36) customer_id PK
        VARCHAR(100) customer_name
        BOOLEAN is_active
        TIMESTAMP created_at
    }

    regions {
        VARCHAR(36) region_id PK
        VARCHAR(36) customer_id FK
        VARCHAR(100) region_name
        BOOLEAN is_active
    }

    sites {
        VARCHAR(36) site_id PK
        VARCHAR(36) region_id FK
        VARCHAR(100) site_name
        VARCHAR(255) address
        VARCHAR(50) timezone
        BOOLEAN is_active
    }

    zones {
        VARCHAR(36) zone_id PK
        VARCHAR(36) site_id FK
        VARCHAR(100) zone_name
        VARCHAR(255) description
        BOOLEAN is_active
    }

    sections {
        INT section_id PK
        VARCHAR(100) section_name
        VARCHAR(20) section_code
        VARCHAR(36) zone_id FK
        DATETIME last_scanned_at
    }

    plotters {
        VARCHAR(36) plotter_id PK
        VARCHAR(36) site_id FK
        VARCHAR(100) plotter_name
        VARCHAR(20) status
    }

    plotter_sections {
        VARCHAR(36) plotter_id FK
        INT section_id FK
        VARCHAR(10) section_no
        INT priority
    }

    skus {
        VARCHAR(36) sku_id PK
        VARCHAR(36) site_id FK
        VARCHAR(100) sku_code
        VARCHAR(200) sku_name
        VARCHAR(200) sku_name_en
        VARCHAR(50) category
        VARCHAR(20) unit
        INT safety_stock
        VARCHAR(30) barcode
        BOOLEAN is_temp
        BOOLEAN is_active
    }

    users {
        VARCHAR(36) user_id PK
        VARCHAR(36) site_id FK
        VARCHAR(50) username
        VARCHAR(100) display_name
        VARCHAR(100) email
        VARCHAR(255) password_hash
        VARCHAR(20) role
        BOOLEAN is_active
        BOOLEAN is_first_login
    }

    zone_permissions {
        VARCHAR(36) user_id FK
        VARCHAR(36) zone_id FK
        VARCHAR(36) granted_by
        TIMESTAMP granted_at
    }

    capacity_settings {
        VARCHAR(36) site_id FK
        VARCHAR(36) sku_id FK
        INT section_id FK
        INT standard_qty
        VARCHAR(36) updated_by
        TIMESTAMP updated_at
    }

    camera_roi_mappings {
        VARCHAR(36) site_id FK
        VARCHAR(50) camera_id
        VARCHAR(36) plotter_id
        VARCHAR(36) zone_id
        INT section_id
        VARCHAR(255) description
    }

    monthly_consumption {
        VARCHAR(36) site_id FK
        VARCHAR(36) sku_id FK
        INT year
        INT month
        INT total_qty
        INT picking_count
    }

    kpi_snapshots {
        VARCHAR(36) site_id FK
        DATE snapshot_date
        DECIMAL inventory_accuracy
        DECIMAL fefo_compliance
        DECIMAL ocr_success_rate
        DECIMAL detection_accuracy
        DECIMAL false_positive_rate
        INT total_picking
        INT total_replenishment
        INT fefo_violation_count
    }

    image_assets {
        VARCHAR(36) asset_id PK
        VARCHAR(36) site_id FK
        VARCHAR(100) reference_id
        VARCHAR(500) s3_key
        VARCHAR(50) image_type
        INT file_size
        TIMESTAMP captured_at
    }

    refill_requests {
        VARCHAR(36) request_id PK
        VARCHAR(36) site_id FK
        VARCHAR(36) sku_id FK
        INT requested_qty
        VARCHAR(255) reason
        VARCHAR(20) status
        VARCHAR(36) requested_by
        TIMESTAMP requested_at
        TIMESTAMP completed_at
    }
```

## 3. 테이블 명세

### 3-1. 계층 (Hierarchy)

#### `customers` — 최상위 고객사
| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| `customer_id` | VARCHAR(36) | PK | `C-1` 형태 |
| `customer_name` | VARCHAR(100) | NOT NULL | `DHL Hospital Group` |
| `is_active` | BOOLEAN | DEFAULT TRUE | |
| `created_at` | TIMESTAMP | DEFAULT NOW() | |

#### `regions` — 고객사 산하 지역
| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| `region_id` | VARCHAR(36) | PK | `R-1` 형태 |
| `customer_id` | VARCHAR(36) | FK → customers, NOT NULL | |
| `region_name` | VARCHAR(100) | NOT NULL | `Korea`, `Singapore` |
| `is_active` | BOOLEAN | DEFAULT TRUE | |

#### `sites` — 운영 현장 (병원·약국)
| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| `site_id` | VARCHAR(36) | PK | `site-001` 형태 |
| `region_id` | VARCHAR(36) | FK → regions, NOT NULL | |
| `site_name` | VARCHAR(100) | NOT NULL | `한사랑종합병원` |
| `address` | VARCHAR(255) | | |
| `timezone` | VARCHAR(50) | DEFAULT `Asia/Seoul` | |
| `is_active` | BOOLEAN | DEFAULT TRUE | |

#### `zones` — site 내 구역 (처방·OTC·종합·비타민)
| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| `zone_id` | VARCHAR(36) | PK | `zone-A` 형태 |
| `site_id` | VARCHAR(36) | FK → sites, NOT NULL | |
| `zone_name` | VARCHAR(100) | NOT NULL | `처방약` |
| `description` | VARCHAR(255) | | |

#### `sections` — zone 내 진열 섹션
| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| `section_id` | INT | PK, AUTO_INCREMENT | 1~12 (ADR-028 INT 통일) |
| `section_name` | VARCHAR(100) | NOT NULL | `항생제 코너` |
| `section_code` | VARCHAR(20) | | `S-1`, `S-7` |
| `zone_id` | VARCHAR(36) | FK → zones, NOT NULL | |
| `last_scanned_at` | DATETIME | NULL | ADR-042 초기 스캔 판정 |

### 3-2. 장치 (Devices)

#### `plotters` — 사이트별 플로터 (1대씩)
| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| `plotter_id` | VARCHAR(36) | PK | `plotter-001` |
| `site_id` | VARCHAR(36) | FK → sites, NOT NULL | |
| `plotter_name` | VARCHAR(100) | | |
| `status` | VARCHAR(20) | DEFAULT `active` | `active` / `maintenance` |

#### `plotter_sections` — 플로터-섹션 N:M (ADR-015)
| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| `plotter_id` | VARCHAR(36) | FK → plotters, PK | |
| `section_id` | INT | FK → sections, PK | |
| `section_no` | VARCHAR(10) | | 플로터 내부 번호 |
| `priority` | INT | DEFAULT 0 | |

#### `camera_roi_mappings` — 카메라 ROI ↔ 플로터/섹션 (ADR-027/034)
| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| `site_id` | VARCHAR(36) | FK → sites | |
| `camera_id` | VARCHAR(50) | NOT NULL | `camera-001` |
| `plotter_id` | VARCHAR(36) | | |
| `zone_id` | VARCHAR(36) | | |
| `section_id` | INT | | |
| `description` | VARCHAR(255) | | pixel 좌표는 MongoDB calibrations |

### 3-3. 마스터 (Master Data)

#### `skus` — 약품 마스터
| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| `sku_id` | VARCHAR(36) | PK | `sku-001` 또는 `tmp-{barcode}` |
| `site_id` | VARCHAR(36) | FK → sites, NOT NULL | |
| `sku_code` | VARCHAR(100) | UNIQUE per site | |
| `sku_name` | VARCHAR(200) | NOT NULL | 한국어 이름 |
| `sku_name_en` | VARCHAR(200) | | 영어 (Accept-Language i18n) |
| `category` | VARCHAR(50) | | 처방약·OTC 등 |
| `unit` | VARCHAR(20) | | 정·캡슐·병 |
| `safety_stock` | INT | DEFAULT 0 | |
| `barcode` | VARCHAR(30) | UNIQUE | GS1-128 등 |
| `is_temp` | BOOLEAN | DEFAULT FALSE | SSS 자동 생성 임시 SKU 구분 |
| `is_active` | BOOLEAN | DEFAULT TRUE | |

#### `users` — 운영자·관리자 계정
| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| `user_id` | VARCHAR(36) | PK | `user-001` |
| `site_id` | VARCHAR(36) | FK → sites, NOT NULL | |
| `username` | VARCHAR(50) | UNIQUE | 로그인 ID |
| `display_name` | VARCHAR(100) | NOT NULL | `관리자` |
| `email` | VARCHAR(100) | UNIQUE | |
| `password_hash` | VARCHAR(255) | NOT NULL | bcrypt |
| `role` | VARCHAR(20) | NOT NULL | `super_admin` / `ops_manager` / `field_manager` / `staff` |
| `is_active` | BOOLEAN | DEFAULT TRUE | |
| `is_first_login` | BOOLEAN | DEFAULT TRUE | 비밀번호 변경 강제용 |

#### `zone_permissions` — field_manager용 zone 권한
| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| `user_id` | VARCHAR(36) | FK → users, PK | |
| `zone_id` | VARCHAR(36) | FK → zones, PK | |
| `granted_by` | VARCHAR(36) | | |
| `granted_at` | TIMESTAMP | DEFAULT NOW() | |

#### `capacity_settings` — (sku, section) 적정 재고
| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| `site_id` | VARCHAR(36) | FK → sites | |
| `sku_id` | VARCHAR(36) | FK → skus, PK | |
| `section_id` | INT | FK → sections, PK | |
| `standard_qty` | INT | NOT NULL | 적정 재고 |
| `updated_by` | VARCHAR(36) | | |
| `updated_at` | TIMESTAMP | ON UPDATE NOW() | |

### 3-4. 이력·분석 (History·Analytics)

#### `monthly_consumption` — 월별 SKU 소비량
| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| `site_id` | VARCHAR(36) | FK → sites | |
| `sku_id` | VARCHAR(36) | FK → skus | |
| `year` | INT | NOT NULL | |
| `month` | INT | NOT NULL | 1~12 |
| `total_qty` | INT | DEFAULT 0 | |
| `picking_count` | INT | DEFAULT 0 | |

PK: `(site_id, sku_id, year, month)`

#### `kpi_snapshots` — site별 일자 KPI
| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| `site_id` | VARCHAR(36) | FK → sites, PK | |
| `snapshot_date` | DATE | PK | |
| `inventory_accuracy` | DECIMAL(5,2) | | % |
| `fefo_compliance` | DECIMAL(5,2) | | % |
| `ocr_success_rate` | DECIMAL(5,2) | | % |
| `detection_accuracy` | DECIMAL(5,2) | | % |
| `false_positive_rate` | DECIMAL(5,2) | | % |
| `total_picking` | INT | DEFAULT 0 | |
| `total_replenishment` | INT | DEFAULT 0 | |
| `fefo_violation_count` | INT | DEFAULT 0 | |

#### `image_assets` — S3 이미지 메타
| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| `asset_id` | VARCHAR(36) | PK | |
| `site_id` | VARCHAR(36) | FK → sites | |
| `reference_id` | VARCHAR(100) | | scan_id (key 매칭) |
| `s3_key` | VARCHAR(500) | NOT NULL | `scan-images/{scan_id}/section{section_id}/...` |
| `image_type` | VARCHAR(50) | | `scan_overview` 등 |
| `file_size` | INT | | bytes |
| `captured_at` | TIMESTAMP | DEFAULT NOW() | |

#### `refill_requests` — 보충 요청 (field_manager)
| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| `request_id` | VARCHAR(36) | PK | |
| `site_id` | VARCHAR(36) | FK → sites | |
| `sku_id` | VARCHAR(36) | FK → skus | |
| `requested_qty` | INT | NOT NULL | |
| `reason` | VARCHAR(255) | | |
| `status` | VARCHAR(20) | DEFAULT `pending` | `pending` / `approved` / `rejected` / `completed` |
| `requested_by` | VARCHAR(36) | | user_id |
| `requested_at` | TIMESTAMP | DEFAULT NOW() | |
| `completed_at` | TIMESTAMP | NULL | |

## 4. 정합성 제약

### 4-1. FK 제약
- 모든 1:N·N:M 관계에 ON DELETE RESTRICT (계층 보존)
- `plotter_sections`는 N:M 분리 (ADR-015) — `sections.plotter_id` 직접 컬럼 제거됨

### 4-2. UNIQUE 제약
- `users.username`, `users.email`
- `skus.barcode` (NULL 허용)
- `(skus.site_id, skus.sku_code)` 복합

### 4-3. 코드 측 정합 (FK 외)
- `skus.barcode` 매칭으로 SSS·DCA가 sku_id 결정 (`internal_service._map_sku`)
- `sections.last_scanned_at IS NULL` → ADR-042 초기 스캔 분기
- `users.role` 4종 — 코드 enum 검증 (`super_admin` / `ops_manager` / `field_manager` / `staff`)

## 5. 인덱스 정책

### PK + FK 자동 인덱스
- 모든 PK에 클러스터드 인덱스
- 모든 FK 컬럼에 자동 인덱스 (조회 가속)

### 추가 인덱스 (자주 조회되는 컬럼)
```sql
CREATE INDEX idx_skus_site_barcode ON skus(site_id, barcode);
CREATE INDEX idx_users_site_role ON users(site_id, role);
CREATE INDEX idx_capacity_site_section ON capacity_settings(site_id, section_id);
CREATE INDEX idx_image_assets_reference ON image_assets(reference_id);
CREATE INDEX idx_kpi_site_date ON kpi_snapshots(site_id, snapshot_date DESC);
CREATE INDEX idx_monthly_site_sku_period ON monthly_consumption(site_id, sku_id, year DESC, month DESC);
```

## 6. 마이그레이션 이력

| 날짜 | 파일 | 내용 |
|---|---|---|
| 2026-05-19 | `infra/mysql/migrations/20260519_customer_region_backfill.sql` | customers/regions 시드 backfill (`INSERT IGNORE` 멱등) |
| 2026-05-19 | `infra/mysql/migrations/20260519_sections_normalize.sql` | `sections.plotter_id`·`section_no` → `plotter_sections`로 이전 (ADR-015 N:M 정규화) |
| 2026-05-20 | `infra/mysql/migrations/20260520_skus_drop_physical_dimensions.sql` | `skus.width_mm` / `depth_mm` / `height_mm` 3 컬럼 제거 (ADR-025 한 층 진열 정책 정합) |

모든 마이그레이션 **멱등** (INSERT IGNORE / IF NOT EXISTS / WHERE 조건 — 재실행 안전).

## 7. 정합 이슈 — 모두 해소 (2026-05-20)

| # | 이슈 | 해소 |
|---|---|---|
| F1 | ~~`skus` 물리치수 3컬럼~~ | 마이그레이션으로 제거 ✅ |
| F2 | ADR-044 vs init-indexes.js | 본문 보강으로 해소 (불일치 아님) ✅ |
| F3 | ~~`sections.plotter_id` 비정규화~~ | `plotter_sections` N:M으로 이전 ✅ |
| F4 | plotter_id 타입 혼재 | F3 정규화로 자동 해소 ✅ |
| F5 | `image_assets.reference_id` 단일 컬럼 | 의도된 상태 (S3 key에 임베드) 🟢 |
| F6 | `skus.is_temp` 문서 누락 | 문서 보강 ✅ |
| F7 | scan_id 타입 혼재 | int 통일 (ADR-028/030) ✅ |

## 8. 관련 ADR

- ADR-015 — plotter-section N:M 분리
- ADR-025 — 한 층 진열 정책 (depth 폐기)
- ADR-027/034 — 카메라 ROI 매핑
- ADR-028 — section_id INT 통일
- ADR-030 — section identifier 정합
- ADR-041 — 절대값 reconcile
- ADR-042 — 초기 스캔 분기

## 9. 변경 이력

| 날짜 | 변경 |
|---|---|
| 2026-05-19 | 초안 작성 — 16 테이블 |
| 2026-05-19 ~ 20 | 정합 이슈 F1~F7 해소 |
| 2026-05-21 | 산출물 제출용 분리 (mysql / mongodb) |
