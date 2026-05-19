-- ============================================================
-- AURA MySQL 초기 데이터
-- 개발/테스트 환경용 가상 데이터
-- ============================================================

USE aura;

-- ============================================================
-- 0. customers / regions — 계층 최상위
-- ============================================================
INSERT INTO customers (customer_id, customer_name, is_active)
VALUES ('C-1', 'AURA Hospital Group', TRUE);

INSERT INTO regions (region_id, customer_id, region_name, is_active)
VALUES ('R-1', 'C-1', 'Korea', TRUE);

-- ============================================================
-- 1. sites — 현장 1개 (병원 창고)
-- ============================================================
INSERT INTO sites (site_id, region_id, site_name, address, timezone, is_active)
VALUES (
  'site-001',
  'R-1',
  'AURA 병원 창고',
  '서울특별시 강남구 테헤란로 123',
  'Asia/Seoul',
  TRUE
);

-- ============================================================
-- 2. zones — Zone 2개
-- ============================================================
INSERT INTO zones (zone_id, site_id, zone_name, description, is_active)
VALUES
  ('zone-A', 'site-001', 'Zone A', '의약품 보관 구역 A', TRUE),
  ('zone-B', 'site-001', 'Zone B', '의약품 보관 구역 B', TRUE);

-- ============================================================
-- 3. sections — 각 Zone당 2개 (section_id: INT AUTO_INCREMENT, plotter 무관 마스터)
-- section_code: AI 서버 영상 임베딩용 짧은 코드 (ADR-030)
-- section_no/plotter_id는 plotter_sections에서 관리 (정규화)
-- ============================================================
INSERT INTO sections (section_name, section_code, zone_id)
VALUES
  ('SEC-A1', 'S-1', 'zone-A'),
  ('SEC-A2', 'S-2', 'zone-A'),
  ('SEC-B1', 'S-3', 'zone-B'),
  ('SEC-B2', 'S-4', 'zone-B');

-- ============================================================
-- 4. plotters — 플로터 1대 (개발/테스트용)
-- ============================================================
INSERT INTO plotters (plotter_id, site_id, plotter_name, status)
VALUES
  ('plotter-001', 'site-001', 'AURA 플로터 1호', 'offline');

-- ============================================================
-- 5. plotter_sections — plotter-001이 전체 Section 담당
-- section_no: 임베디드 goto_sec.num (section_code 'S-N'의 N과 일치)
-- priority:   낮을수록 우선순위 높음
-- ============================================================
INSERT INTO plotter_sections (plotter_id, section_id, section_no, priority)
SELECT 'plotter-001',
       section_id,
       CAST(SUBSTRING(section_code, 3) AS UNSIGNED) AS section_no,
       CAST(SUBSTRING(section_code, 3) AS UNSIGNED) AS priority
FROM sections
WHERE plotter_id = 'plotter-001'
ORDER BY section_no;

-- (slots 시드 제거됨 — section_id 가 재고 관리 최소 단위)

-- ============================================================
-- 6. skus — 가상 약품 마스터 6종
-- ============================================================
INSERT INTO skus (sku_id, site_id, sku_code, sku_name, sku_name_en, category, unit, width_mm, depth_mm, height_mm, safety_stock, barcode, is_active)
VALUES
  ('sku-001', 'site-001', 'SKU-001', '아스피린 500mg',   'Aspirin 500mg',      '해열진통제', '정',  60.0, 40.0, 20.0, 5, '8801234567001', TRUE),
  ('sku-002', 'site-001', 'SKU-002', '타이레놀 500mg',   'Tylenol 500mg',      '해열진통제', '정',  55.0, 38.0, 18.0, 5, '8801234567002', TRUE),
  ('sku-003', 'site-001', 'SKU-003', '이부프로펜 200mg', 'Ibuprofen 200mg',    '소염진통제', '정',  58.0, 42.0, 22.0, 5, '8801234567003', TRUE),
  ('sku-004', 'site-001', 'SKU-004', '아목시실린 250mg', 'Amoxicillin 250mg',  '항생제',     '캡슐', 50.0, 35.0, 25.0, 3, '8801234567004', TRUE),
  ('sku-005', 'site-001', 'SKU-005', '오메프라졸 20mg',  'Omeprazole 20mg',    '위장약',     '캡슐', 52.0, 36.0, 24.0, 3, '8801234567005', TRUE),
  ('sku-006', 'site-001', 'SKU-006', '세티리진 10mg',    'Cetirizine 10mg',    '항히스타민', '정',  48.0, 32.0, 16.0, 5, '8801234567006', TRUE);

-- ============================================================
-- 7. users — 슈퍼어드민 계정
-- password: Admin1234! (bcrypt hash)
-- ============================================================
INSERT INTO users (user_id, site_id, username, display_name, email, password_hash, role, is_active, is_first_login)
VALUES (
  'user-001',
  'site-001',
  'admin',
  '관리자',
  'admin@aura.com',
  '$2b$12$8Y6FlmX7x0ViMnlY.FnHJ..LgVEOTP3lX5D4uZVgvlQGcRly5zQGq',
  'super_admin',
  TRUE,
  TRUE
);

-- ============================================================
-- 8. alert_settings — 기본 알림 임계값
-- ============================================================
-- 유통기한 알림: 날짜 기반, 라벨로 표시 (expiry_warning → "유통기한 주의")
-- 재고 알림: capacityRate 기반 6단계
--   capacityRate = currentQty / capacity
--   out_of_stock: qty = 0
--   stock_critical: capacityRate < 0.20 (20% 미만)
--   stock_warning: 0.20 <= capacityRate < 0.70
--   stock_watch: 0.70 <= capacityRate < 0.95
--   stock_normal: 0.95 <= capacityRate <= 1.05 (알림 없음)
--   stock_overstock: capacityRate > 1.05
INSERT INTO alert_settings (site_id, alert_type, threshold_value, threshold_unit, is_active, updated_by)
VALUES
  -- 유통기한
  ('site-001', 'expiry_warning',   30, 'days',    TRUE, 'user-001'),
  ('site-001', 'expiry_critical',   7, 'days',    TRUE, 'user-001'),
  -- 재고 상태 6단계 (capacityRate percent 기준)
  ('site-001', 'stock_overstock',  105, 'percent', TRUE, 'user-001'),
  ('site-001', 'stock_watch',       95, 'percent', TRUE, 'user-001'),
  ('site-001', 'stock_warning',     70, 'percent', TRUE, 'user-001'),
  ('site-001', 'stock_critical',    20, 'percent', TRUE, 'user-001'),
  ('site-001', 'out_of_stock',       0, 'qty',     TRUE, 'user-001'),
  -- AI 모니터링
  ('site-001', 'fps_low',          25, 'fps',     TRUE, 'user-001'),
  ('site-001', 'ocr_accuracy_low', 80, 'percent', TRUE, 'user-001');

-- ============================================================
-- 9. capacity_settings — 기본 Capacity 설정
-- section_id NULL 이면 SKU 전체 기준
-- ============================================================
INSERT INTO capacity_settings (site_id, sku_id, section_id, standard_qty, updated_by)
VALUES
  ('site-001', 'sku-001', NULL, 20, 'user-001'),
  ('site-001', 'sku-002', NULL, 20, 'user-001'),
  ('site-001', 'sku-003', NULL, 20, 'user-001'),
  ('site-001', 'sku-004', NULL, 15, 'user-001'),
  ('site-001', 'sku-005', NULL, 15, 'user-001'),
  ('site-001', 'sku-006', NULL, 20, 'user-001');

-- ============================================================
-- 10. camera_roi_mappings — 고정 카메라-플로터 정형 매핑 (ADR-027/034)
-- pixel 좌표는 MongoDB calibrations 컬렉션 관리 (ADR-034 B안)
-- ============================================================
INSERT INTO camera_roi_mappings (site_id, camera_id, plotter_id, zone_id, section_id, description)
VALUES
  ('site-001', 'camera-001', 'plotter-001', 'zone-A', NULL, 'plotter-001 감시 카메라 (개발용)');