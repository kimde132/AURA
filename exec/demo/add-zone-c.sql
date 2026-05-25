-- ============================================================
-- site-001 에 zone-C 추가 + 정상 status SKU 채움
-- ============================================================
-- 사용자 요청: "zoneC 도 하나 더 만들고 관찰아닌것도 하나 만들자"
-- → dashboard zone summary 에 정상 (녹색) status zone 노출.
--
-- 설계:
--   zone_id  = 'zone-C-001' (site-002 의 zone-C 와 충돌 방지)
--   display  = 'Zone C'
--   sections = S-13, S-14 (zone-C 소속)
--   SKUs     = 새 두 가지 의약품, qty = standard_qty (100% 정상)
--
-- 적용:
--   docker cp exec/demo/add-zone-c.sql aura-local-mysql:/tmp/a.sql
--   docker exec aura-local-mysql sh -c "mysql --default-character-set=utf8mb4 \
--     -uroot -plocal_dev_pw aura < /tmp/a.sql"
-- ============================================================

SET NAMES utf8mb4;
USE aura;

-- ── 1. zone-C (site-001) ────────────────────────────────────
INSERT INTO zones (zone_id, site_id, zone_name, description, is_active)
VALUES ('zone-C-001', 'site-001', 'Zone C', '비타민·영양 구역', TRUE)
ON DUPLICATE KEY UPDATE zone_name = VALUES(zone_name);

-- ── 2. sections (S-13, S-14) ───────────────────────────────
-- S-12 가 site-002 에 있으므로 S-13, S-14 신규 코드
INSERT INTO sections (section_name, section_code, zone_id, x_mm, y_mm, z_mm, is_active)
VALUES
  ('비타민 코너', 'S-13', 'zone-C-001', 100.0, 400.0, 0.0, TRUE),
  ('영양보조',   'S-14', 'zone-C-001', 300.0, 400.0, 0.0, TRUE)
ON DUPLICATE KEY UPDATE section_name = VALUES(section_name);

-- ── 3. plotter_sections (plotter-001 담당) ──────────────────
INSERT INTO plotter_sections (plotter_id, section_id, section_no, priority)
SELECT 'plotter-001', section_id,
       CAST(SUBSTRING(section_code, 3) AS UNSIGNED),
       CAST(SUBSTRING(section_code, 3) AS UNSIGNED)
  FROM sections WHERE section_code IN ('S-13', 'S-14')
ON DUPLICATE KEY UPDATE priority = VALUES(priority);

-- ── 4. SKUs — 새 의약품 두 개 (비타민, 영양보조) ────────────
INSERT IGNORE INTO skus
  (sku_id, site_id, sku_code, sku_name, sku_name_en, category, unit, barcode, safety_stock, is_active, is_temp)
VALUES
  ('8801234567013', 'site-001', 'VTC-001', '비타민C 정', 'Vitamin C Tab', '비타민', '정', '8801234567013', 5, 1, 0),
  ('8801234567014', 'site-001', '오메가3',  '오메가3 캡슐', 'Omega-3 Cap',   '영양보조', '캡슐', '8801234567014', 5, 1, 0);

-- ── 5. capacity_settings (standard = 20 둘 다) ─────────────
INSERT INTO capacity_settings (site_id, sku_id, section_id, standard_qty, updated_by, created_at, updated_at)
SELECT 'site-001', '8801234567013', s.section_id, 20, 'user-001', NOW(), NOW()
  FROM sections s WHERE s.section_code = 'S-13'
ON DUPLICATE KEY UPDATE standard_qty = VALUES(standard_qty);

INSERT INTO capacity_settings (site_id, sku_id, section_id, standard_qty, updated_by, created_at, updated_at)
SELECT 'site-001', '8801234567014', s.section_id, 20, 'user-001', NOW(), NOW()
  FROM sections s WHERE s.section_code = 'S-14'
ON DUPLICATE KEY UPDATE standard_qty = VALUES(standard_qty);

-- ── 6. 검증 ────────────────────────────────────────────────
SELECT '== zone-C-001 sections ==' AS section;
SELECT section_id, section_code, section_name FROM sections WHERE zone_id = 'zone-C-001';

SELECT '== zone-C-001 capacity ==' AS section;
SELECT c.site_id, c.sku_id, c.section_id, c.standard_qty, s.sku_name
  FROM capacity_settings c
  JOIN sections sec ON sec.section_id = c.section_id
  JOIN skus s ON s.sku_id = c.sku_id
 WHERE sec.zone_id = 'zone-C-001';
