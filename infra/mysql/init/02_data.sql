-- ============================================================
-- AURA MySQL 초기 데이터
-- 개발/테스트 환경용 가상 데이터
-- ============================================================

USE aura;

-- ============================================================
-- 1. sites — 현장 1개 (병원 창고)
-- ============================================================
INSERT INTO sites (site_id, site_name, address, timezone, is_active)
VALUES (
  'site-001',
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
-- 3. sections — 각 Zone당 2개
-- ============================================================
INSERT INTO sections (section_id, zone_id, site_id, section_name, description, is_active)
VALUES
  ('sec-A1', 'zone-A', 'site-001', 'SEC-A1', 'Zone A 1번 섹션', TRUE),
  ('sec-A2', 'zone-A', 'site-001', 'SEC-A2', 'Zone A 2번 섹션', TRUE),
  ('sec-B1', 'zone-B', 'site-001', 'SEC-B1', 'Zone B 1번 섹션', TRUE),
  ('sec-B2', 'zone-B', 'site-001', 'SEC-B2', 'Zone B 2번 섹션', TRUE);

-- ============================================================
-- 4. plotters — 플로터 1대 (개발/테스트용)
-- ============================================================
INSERT INTO plotters (plotter_id, site_id, plotter_name, status)
VALUES
  ('plotter-001', 'site-001', 'AURA 플로터 1호', 'offline');

-- ============================================================
-- 5. plotter_sections — plotter-001이 전체 Section 담당
-- priority 순서대로 (낮을수록 우선순위 높음)
-- ============================================================
INSERT INTO plotter_sections (plotter_id, section_id, priority)
VALUES
  ('plotter-001', 'sec-A1', 1),
  ('plotter-001', 'sec-A2', 2),
  ('plotter-001', 'sec-B1', 3),
  ('plotter-001', 'sec-B2', 4);

-- ============================================================
-- 6. slots — 각 Section당 3개 (섹션당 최대 3 SKU 규칙 기준)
-- ============================================================
INSERT INTO slots (slot_id, section_id, zone_id, site_id, slot_name, position_x, position_y, is_active)
VALUES
  -- sec-A1
  ('slot-A1-1', 'sec-A1', 'zone-A', 'site-001', 'A1-1', 1, 1, TRUE),
  ('slot-A1-2', 'sec-A1', 'zone-A', 'site-001', 'A1-2', 2, 1, TRUE),
  ('slot-A1-3', 'sec-A1', 'zone-A', 'site-001', 'A1-3', 3, 1, TRUE),
  -- sec-A2
  ('slot-A2-1', 'sec-A2', 'zone-A', 'site-001', 'A2-1', 1, 1, TRUE),
  ('slot-A2-2', 'sec-A2', 'zone-A', 'site-001', 'A2-2', 2, 1, TRUE),
  ('slot-A2-3', 'sec-A2', 'zone-A', 'site-001', 'A2-3', 3, 1, TRUE),
  -- sec-B1
  ('slot-B1-1', 'sec-B1', 'zone-B', 'site-001', 'B1-1', 1, 1, TRUE),
  ('slot-B1-2', 'sec-B1', 'zone-B', 'site-001', 'B1-2', 2, 1, TRUE),
  ('slot-B1-3', 'sec-B1', 'zone-B', 'site-001', 'B1-3', 3, 1, TRUE),
  -- sec-B2
  ('slot-B2-1', 'sec-B2', 'zone-B', 'site-001', 'B2-1', 1, 1, TRUE),
  ('slot-B2-2', 'sec-B2', 'zone-B', 'site-001', 'B2-2', 2, 1, TRUE),
  ('slot-B2-3', 'sec-B2', 'zone-B', 'site-001', 'B2-3', 3, 1, TRUE);

-- ============================================================
-- 7. skus — 가상 약품 마스터 6종
-- ============================================================
INSERT INTO skus (sku_id, site_id, sku_code, sku_name, sku_name_en, category, unit, width_mm, depth_mm, height_mm, safety_stock, is_active)
VALUES
  ('sku-001', 'site-001', '8801234567001', '아스피린 500mg',   'Aspirin 500mg',      '해열진통제', '정',  60.0, 40.0, 20.0, 5, TRUE),
  ('sku-002', 'site-001', '8801234567002', '타이레놀 500mg',   'Tylenol 500mg',      '해열진통제', '정',  55.0, 38.0, 18.0, 5, TRUE),
  ('sku-003', 'site-001', '8801234567003', '이부프로펜 200mg', 'Ibuprofen 200mg',    '소염진통제', '정',  58.0, 42.0, 22.0, 5, TRUE),
  ('sku-004', 'site-001', '8801234567004', '아목시실린 250mg', 'Amoxicillin 250mg',  '항생제',     '캡슐', 50.0, 35.0, 25.0, 3, TRUE),
  ('sku-005', 'site-001', '8801234567005', '오메프라졸 20mg',  'Omeprazole 20mg',    '위장약',     '캡슐', 52.0, 36.0, 24.0, 3, TRUE),
  ('sku-006', 'site-001', '8801234567006', '세티리진 10mg',    'Cetirizine 10mg',    '항히스타민', '정',  48.0, 32.0, 16.0, 5, TRUE);

-- ============================================================
-- 8. users — 슈퍼어드민 계정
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
-- 9. alert_settings — 기본 알림 임계값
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
-- 10. capacity_settings — 기본 Capacity 설정
-- ============================================================
INSERT INTO capacity_settings (site_id, sku_id, slot_id, standard_qty, updated_by)
VALUES
  ('site-001', 'sku-001', NULL, 20, 'user-001'),
  ('site-001', 'sku-002', NULL, 20, 'user-001'),
  ('site-001', 'sku-003', NULL, 20, 'user-001'),
  ('site-001', 'sku-004', NULL, 15, 'user-001'),
  ('site-001', 'sku-005', NULL, 15, 'user-001'),
  ('site-001', 'sku-006', NULL, 20, 'user-001');