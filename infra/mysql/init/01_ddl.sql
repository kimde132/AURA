-- ============================================================
-- AURA MySQL DDL
-- DB: History Store (마스터 데이터, 집계·이력, 정형 데이터)
-- 실행 순서: 외래키 의존성 순서대로 작성
-- ============================================================

CREATE DATABASE IF NOT EXISTS aura CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE aura;

-- ============================================================
-- 0. customers — 고객사(최상위 계층)
-- ============================================================
CREATE TABLE IF NOT EXISTS customers (
  customer_id   VARCHAR(36)  PRIMARY KEY,
  customer_name VARCHAR(100) NOT NULL,
  is_active     BOOLEAN      NOT NULL DEFAULT TRUE,
  created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- ============================================================
-- 0.5. regions — 지역 (customer 하위)
-- ============================================================
CREATE TABLE IF NOT EXISTS regions (
  region_id     VARCHAR(36)  PRIMARY KEY,
  customer_id   VARCHAR(36)  NOT NULL,
  region_name   VARCHAR(100) NOT NULL,
  is_active     BOOLEAN      NOT NULL DEFAULT TRUE,
  created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

-- ============================================================
-- 1. sites — 현장(창고/warehouse) 정보
-- ============================================================
CREATE TABLE IF NOT EXISTS sites (
  site_id     VARCHAR(36)  PRIMARY KEY,
  region_id   VARCHAR(36)  NULL COMMENT '소속 지역 (customers→regions→sites 계층)',
  site_name   VARCHAR(100) NOT NULL,
  address     VARCHAR(255),
  timezone    VARCHAR(50)  NOT NULL DEFAULT 'Asia/Seoul',
  is_active   BOOLEAN      NOT NULL DEFAULT TRUE,
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (region_id) REFERENCES regions(region_id)
);

-- ============================================================
-- 2. zones — Zone 정보
-- ============================================================
CREATE TABLE IF NOT EXISTS zones (
  zone_id      VARCHAR(36)  PRIMARY KEY,
  site_id      VARCHAR(36)  NOT NULL,
  zone_name    VARCHAR(100) NOT NULL,
  description  VARCHAR(255),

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

-- ============================================================
-- 3. sections — Section 정보 (S14P31S302-558)
-- section_id: INT AUTO_INCREMENT (표시용 section_name, 임베디드용 section_no 분리)
-- 의존 테이블을 먼저 DROP 해야 sections 재정의 가능
-- ============================================================
DROP TABLE IF EXISTS camera_roi_mappings;
DROP TABLE IF EXISTS capacity_settings;
DROP TABLE IF EXISTS plotter_sections;
DROP TABLE IF EXISTS sections;

-- sections: plotter 무관 zone 단위 마스터 (정규화 — section_no/plotter_id는 plotter_sections로 이전)
CREATE TABLE sections (
  section_id      INT          NOT NULL AUTO_INCREMENT,
  section_name    VARCHAR(100) NOT NULL COMMENT '표시용 이름 (자유롭게 설정)',
  section_name_en VARCHAR(100) NULL     COMMENT '영문 표시용 (Accept-Language=en 분기), NULL 이면 section_name fallback',
  section_code    VARCHAR(20)  NOT NULL COMMENT 'AI 서버 영상 임베딩용 짧은 코드 (ADR-030)',
  zone_id      VARCHAR(36)  NOT NULL,
  x_mm         DECIMAL(7,1) NULL COMMENT '장비 X 좌표(mm, 소수점 1자리)',
  y_mm         DECIMAL(7,1) NULL COMMENT '장비 Y 좌표(mm, 소수점 1자리)',
  z_mm         DECIMAL(7,1) NULL COMMENT '장비 Z 좌표(mm, 소수점 1자리)',
  camera_id       VARCHAR(50)  NULL,
  last_scanned_at DATETIME     NULL COMMENT 'NULL = 한 번도 스캔되지 않은 섹션 (초기 스캔 판단 기준)',
  is_active    BOOLEAN      NOT NULL DEFAULT TRUE,
  created_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at   DATETIME     NULL ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (section_id),
  UNIQUE KEY uq_section_code (section_code),
  FOREIGN KEY (zone_id) REFERENCES zones(zone_id)
);

-- ============================================================
-- 4. plotters — 플로터(이동형 OAK-D Pro 카메라) 마스터
-- ============================================================
CREATE TABLE IF NOT EXISTS plotters (
  plotter_id   VARCHAR(36)  PRIMARY KEY,
  site_id      VARCHAR(36)  NOT NULL,
  plotter_name VARCHAR(100) NOT NULL,
  status       ENUM('idle', 'scanning', 'error', 'offline')
                            NOT NULL DEFAULT 'offline',
  created_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

  FOREIGN KEY (site_id) REFERENCES sites(site_id)
);

-- ============================================================
-- 5. plotter_sections — 플로터-Section N:M 매핑 (ADR-015 정규화)
-- section_no: 임베디드 goto_sec.num 매핑값. plotter 시점 식별자라 본 테이블에 위치.
-- priority:   낮을수록 우선순위 높음 (동일 section을 여러 plotter가 담당 시).
-- ============================================================
CREATE TABLE IF NOT EXISTS plotter_sections (
  plotter_id VARCHAR(36) NOT NULL,
  section_id INT         NOT NULL,
  section_no INT         NOT NULL COMMENT '임베디드 goto_sec.num 매핑용 (plotter 시점 식별자)',
  priority   INT         NOT NULL DEFAULT 1,
  created_at DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,

  PRIMARY KEY (plotter_id, section_id),
  UNIQUE KEY uq_plotter_section_no (plotter_id, section_no),
  FOREIGN KEY (plotter_id) REFERENCES plotters(plotter_id),
  FOREIGN KEY (section_id) REFERENCES sections(section_id)
);

-- ============================================================
-- 6. skus — SKU 마스터
-- (slots 테이블 제거됨 — section_id가 재고 관리 최소 단위)
-- ============================================================
CREATE TABLE IF NOT EXISTS skus (
  sku_id       VARCHAR(36)   PRIMARY KEY,
  site_id      VARCHAR(36)   NOT NULL,
  sku_code     VARCHAR(100)  NOT NULL,
  sku_name     VARCHAR(200)  NOT NULL,
  sku_name_en  VARCHAR(200)  NULL,              -- 다국어 영문명 (Accept-Language: en)
  category     VARCHAR(100),
  unit         VARCHAR(50),

  -- ADR-025(2026-05-19) depth 기반 수량 계산 영구 폐기 → 물리치수 컬럼 제거 (erd_followup F1)
  --   width_mm / depth_mm / height_mm 컬럼 삭제됨

  barcode       VARCHAR(100)  NULL,                 -- 바코드 (분석 서버 → SKU 매핑용)
  is_temp       BOOLEAN       NOT NULL DEFAULT FALSE, -- 미등록 바코드 자동 생성 임시 SKU
  safety_stock  INT           NOT NULL DEFAULT 0,
  warning_days  INT           NULL DEFAULT NULL,    -- NULL이면 alert_settings 기본값 사용
  critical_days INT           NULL DEFAULT NULL,    -- NULL이면 alert_settings 기본값 사용
  is_active    BOOLEAN        NOT NULL DEFAULT TRUE,
  created_at   DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at   DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

  UNIQUE KEY uq_site_sku_code (site_id, sku_code),
  FOREIGN KEY (site_id) REFERENCES sites(site_id)
);

-- ============================================================
-- 7. users — 사용자 계정
-- ============================================================
CREATE TABLE IF NOT EXISTS users (
  user_id        VARCHAR(36)  PRIMARY KEY,
  site_id        VARCHAR(36)  NOT NULL,
  username       VARCHAR(100) NOT NULL UNIQUE,
  display_name   VARCHAR(100) NULL,
  email          VARCHAR(200) NOT NULL UNIQUE,
  password_hash  VARCHAR(255) NOT NULL,
  role           VARCHAR(50)  NOT NULL,
  is_active      BOOLEAN      NOT NULL DEFAULT TRUE,
  is_first_login BOOLEAN      NOT NULL DEFAULT TRUE,
  last_login_at  DATETIME,
  created_by     VARCHAR(36),
  created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

  FOREIGN KEY (site_id) REFERENCES sites(site_id)
);

-- ============================================================
-- 8. zone_permissions — 사용자별 Zone 권한
-- ============================================================
CREATE TABLE IF NOT EXISTS zone_permissions (
  id         BIGINT      AUTO_INCREMENT PRIMARY KEY,
  user_id    VARCHAR(36) NOT NULL,
  zone_id    VARCHAR(36) NOT NULL,
  granted_by VARCHAR(36) NOT NULL,
  granted_at DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,

  UNIQUE KEY uq_user_zone (user_id, zone_id),
  FOREIGN KEY (user_id) REFERENCES users(user_id),
  FOREIGN KEY (zone_id) REFERENCES zones(zone_id)
);

-- ============================================================
-- 9. capacity_settings — SKU별 기준 수량 설정
-- section_id NULL 이면 SKU 전체 기준
-- ============================================================
CREATE TABLE IF NOT EXISTS capacity_settings (
  id           BIGINT      AUTO_INCREMENT PRIMARY KEY,
  site_id      VARCHAR(36) NOT NULL,
  sku_id       VARCHAR(36) NOT NULL,
  section_id   INT,                              -- NULL 이면 SKU 전체 기준
  standard_qty INT         NOT NULL,
  updated_by   VARCHAR(36) NOT NULL,
  updated_at   DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  created_at   DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,

  UNIQUE KEY uq_site_sku_section (site_id, sku_id, section_id),
  FOREIGN KEY (site_id)    REFERENCES sites(site_id),
  FOREIGN KEY (sku_id)     REFERENCES skus(sku_id),
  FOREIGN KEY (section_id) REFERENCES sections(section_id)
);

-- ============================================================
-- 10. alert_settings — 알림 임계값 설정
-- ============================================================
CREATE TABLE IF NOT EXISTS alert_settings (
  id              BIGINT      AUTO_INCREMENT PRIMARY KEY,
  site_id         VARCHAR(36) NOT NULL,
  alert_type      VARCHAR(50) NOT NULL,
  threshold_value INT         NOT NULL,
  threshold_unit  VARCHAR(20) NOT NULL,
  is_active       BOOLEAN     NOT NULL DEFAULT TRUE,
  updated_by      VARCHAR(36) NOT NULL,
  updated_at      DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  created_at      DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,

  UNIQUE KEY uq_site_alert_type (site_id, alert_type),
  FOREIGN KEY (site_id) REFERENCES sites(site_id)
);

-- ============================================================
-- 11. monthly_consumption — SKU별 월간 소모량 집계
-- ============================================================
CREATE TABLE IF NOT EXISTS monthly_consumption (
  id            BIGINT      AUTO_INCREMENT PRIMARY KEY,
  site_id       VARCHAR(36) NOT NULL,
  sku_id        VARCHAR(36) NOT NULL,
  year          SMALLINT    NOT NULL,
  month         TINYINT     NOT NULL,
  total_qty     INT         NOT NULL DEFAULT 0,
  picking_count INT         NOT NULL DEFAULT 0,
  updated_at    DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

  UNIQUE KEY uq_site_sku_ym (site_id, sku_id, year, month),
  FOREIGN KEY (site_id) REFERENCES sites(site_id),
  FOREIGN KEY (sku_id)  REFERENCES skus(sku_id)
);

-- ============================================================
-- 12. kpi_snapshots — KPI 수치 이력
-- ============================================================
CREATE TABLE IF NOT EXISTS kpi_snapshots (
  id                   BIGINT      AUTO_INCREMENT PRIMARY KEY,
  site_id              VARCHAR(36) NOT NULL,
  snapshot_date        DATE        NOT NULL,
  inventory_accuracy   DECIMAL(5,2),
  fefo_compliance      DECIMAL(5,2),
  ocr_success_rate     DECIMAL(5,2),
  detection_accuracy   DECIMAL(5,2),
  false_positive_rate  DECIMAL(5,2),
  total_picking        INT,
  total_replenishment  INT,
  fefo_violation_count INT,
  created_at           DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,

  UNIQUE KEY uq_site_date (site_id, snapshot_date),
  FOREIGN KEY (site_id) REFERENCES sites(site_id)
);

-- ============================================================
-- 13. image_assets — S3 이미지 URL 관리
-- ============================================================
CREATE TABLE IF NOT EXISTS image_assets (
  id           BIGINT       AUTO_INCREMENT PRIMARY KEY,
  site_id      VARCHAR(36)  NOT NULL,
  asset_type   VARCHAR(50)  NOT NULL,
  reference_id VARCHAR(100) NOT NULL,
  s3_url       VARCHAR(500) NOT NULL,
  file_size_kb INT,
  created_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,

  INDEX idx_reference (asset_type, reference_id),
  FOREIGN KEY (site_id) REFERENCES sites(site_id)
);

-- ============================================================
-- 14. purchase_orders — 발주 문서 (Post-MVP)
-- ============================================================
CREATE TABLE IF NOT EXISTS purchase_orders (
  order_id      VARCHAR(36) PRIMARY KEY,
  site_id       VARCHAR(36) NOT NULL,
  status        VARCHAR(20) NOT NULL DEFAULT 'pending',
  total_items   INT         NOT NULL DEFAULT 0,
  note          TEXT,
  created_by    VARCHAR(36) NOT NULL,
  reviewed_by   VARCHAR(36),
  reviewed_at   DATETIME,
  reject_reason TEXT,
  created_at    DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

  FOREIGN KEY (site_id) REFERENCES sites(site_id)
);

-- ============================================================
-- 15. purchase_order_items — 발주 항목 (Post-MVP)
-- ============================================================
CREATE TABLE IF NOT EXISTS purchase_order_items (
  id                 BIGINT      AUTO_INCREMENT PRIMARY KEY,
  order_id           VARCHAR(36) NOT NULL,
  sku_id             VARCHAR(36) NOT NULL,
  recommended_qty    INT         NOT NULL,
  approved_qty       INT,
  estimated_stockout DATE,
  created_at         DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,

  FOREIGN KEY (order_id) REFERENCES purchase_orders(order_id),
  FOREIGN KEY (sku_id)   REFERENCES skus(sku_id)
);

-- ============================================================
-- 16. refill_requests — 보충 요청
-- status: pending | in_review | approved | rejected
-- ============================================================
CREATE TABLE IF NOT EXISTS refill_requests (
  request_id    VARCHAR(36)   NOT NULL PRIMARY KEY,
  site_id       VARCHAR(36)   NOT NULL,
  sku_id        VARCHAR(36)   NOT NULL,
  requested_qty INT           NOT NULL,
  reason        TEXT          NULL,
  status        VARCHAR(20)   NOT NULL DEFAULT 'pending',
  requested_by  VARCHAR(36)   NOT NULL,
  handled_by    VARCHAR(36)   NULL,
  requested_at  DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  handled_at    DATETIME      NULL,

  FOREIGN KEY (site_id)      REFERENCES sites(site_id),
  FOREIGN KEY (sku_id)       REFERENCES skus(sku_id),
  FOREIGN KEY (requested_by) REFERENCES users(user_id),
  FOREIGN KEY (handled_by)   REFERENCES users(user_id)
);

-- ============================================================
-- 17. camera_roi_mappings — 고정 카메라-플로터 정형 매핑 (ADR-027/034)
-- pixel 좌표는 MongoDB calibrations 컬렉션에서 관리 (ADR-034 B안)
-- ============================================================
CREATE TABLE IF NOT EXISTS camera_roi_mappings (
  id          BIGINT       NOT NULL AUTO_INCREMENT PRIMARY KEY,
  site_id     VARCHAR(36)  NOT NULL,
  camera_id   VARCHAR(50)  NOT NULL COMMENT '고정 카메라 식별자',
  plotter_id  VARCHAR(36)  NOT NULL COMMENT '해당 카메라가 감시하는 플로터',
  zone_id     VARCHAR(36)  NULL,
  section_id  INT          NULL COMMENT '매핑된 Section (선택)',
  description VARCHAR(200) NULL,
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
                           ON UPDATE CURRENT_TIMESTAMP,

  UNIQUE KEY uq_camera_plotter (camera_id, plotter_id),
  FOREIGN KEY (site_id)    REFERENCES sites(site_id),
  FOREIGN KEY (plotter_id) REFERENCES plotters(plotter_id),
  FOREIGN KEY (zone_id)    REFERENCES zones(zone_id),
  FOREIGN KEY (section_id) REFERENCES sections(section_id)
);

-- ============================================================
-- 18. password_reset_requests — 비밀번호 리셋 요청
-- status: pending | completed
-- ============================================================
CREATE TABLE IF NOT EXISTS password_reset_requests (
  request_id        VARCHAR(36)  NOT NULL PRIMARY KEY,
  user_id           VARCHAR(36)  NULL,
  username_or_email VARCHAR(255) NOT NULL,
  status            VARCHAR(20)  NOT NULL DEFAULT 'pending',
  requested_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  completed_at      DATETIME     NULL,
  completed_by      VARCHAR(36)  NULL,

  FOREIGN KEY (user_id)      REFERENCES users(user_id),
  FOREIGN KEY (completed_by) REFERENCES users(user_id)
);

-- ============================================================
-- 애플리케이션 유저 생성 (컨테이너 최초 초기화 시 1회 실행)
-- ============================================================
CREATE USER IF NOT EXISTS 'aura'@'%' IDENTIFIED BY 'aura_pass';
GRANT ALL PRIVILEGES ON aura.* TO 'aura'@'%';
FLUSH PRIVILEGES;