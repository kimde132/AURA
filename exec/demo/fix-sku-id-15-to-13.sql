-- ============================================================
-- capacity_settings / refill_requests / monthly_consumption 의 잘못된
-- 15자리 sku_id 를 13자리로 보정 (rename-skus-to-barcode.sql 의 SUBSTRING 버그 fix)
-- ============================================================
-- 문제: CONCAT('880123456700', SUBSTRING(sku_id, 5)) 로 했을 때
--   'sku-001' → SUBSTRING(5) = '001' (3자) → 결과 '880123456700001' (15자)
-- 기대: '8801234567001' (13자)
--
-- 수정: 잘못된 15자리들을 정확한 13자리로 일괄 UPDATE.
-- ============================================================

SET NAMES utf8mb4;
USE aura;
SET FOREIGN_KEY_CHECKS = 0;

-- site-001 한사랑종합병원 8 SKUs
UPDATE capacity_settings SET sku_id = '8801234567001' WHERE sku_id = '880123456700001';
UPDATE capacity_settings SET sku_id = '8801234567002' WHERE sku_id = '880123456700002';
UPDATE capacity_settings SET sku_id = '8801234567003' WHERE sku_id = '880123456700003';
UPDATE capacity_settings SET sku_id = '8801234567004' WHERE sku_id = '880123456700004';
UPDATE capacity_settings SET sku_id = '8801234567005' WHERE sku_id = '880123456700005';
UPDATE capacity_settings SET sku_id = '8801234567006' WHERE sku_id = '880123456700006';
UPDATE capacity_settings SET sku_id = '8801234567007' WHERE sku_id = '880123456700007';
UPDATE capacity_settings SET sku_id = '8801234567008' WHERE sku_id = '880123456700008';

UPDATE refill_requests SET sku_id = '8801234567001' WHERE sku_id = '880123456700001';
UPDATE refill_requests SET sku_id = '8801234567002' WHERE sku_id = '880123456700002';
UPDATE refill_requests SET sku_id = '8801234567003' WHERE sku_id = '880123456700003';
UPDATE refill_requests SET sku_id = '8801234567004' WHERE sku_id = '880123456700004';
UPDATE refill_requests SET sku_id = '8801234567005' WHERE sku_id = '880123456700005';
UPDATE refill_requests SET sku_id = '8801234567006' WHERE sku_id = '880123456700006';
UPDATE refill_requests SET sku_id = '8801234567007' WHERE sku_id = '880123456700007';
UPDATE refill_requests SET sku_id = '8801234567008' WHERE sku_id = '880123456700008';

UPDATE monthly_consumption SET sku_id = '8801234567001' WHERE sku_id = '880123456700001';
UPDATE monthly_consumption SET sku_id = '8801234567002' WHERE sku_id = '880123456700002';
UPDATE monthly_consumption SET sku_id = '8801234567003' WHERE sku_id = '880123456700003';
UPDATE monthly_consumption SET sku_id = '8801234567004' WHERE sku_id = '880123456700004';
UPDATE monthly_consumption SET sku_id = '8801234567005' WHERE sku_id = '880123456700005';
UPDATE monthly_consumption SET sku_id = '8801234567006' WHERE sku_id = '880123456700006';
UPDATE monthly_consumption SET sku_id = '8801234567007' WHERE sku_id = '880123456700007';
UPDATE monthly_consumption SET sku_id = '8801234567008' WHERE sku_id = '880123456700008';

SET FOREIGN_KEY_CHECKS = 1;

-- ── 검증 ─────────────────────────────────────────────────────
SELECT '== capacity_settings (정합 확인) ==' AS section;
SELECT site_id, sku_id, section_id, standard_qty
  FROM capacity_settings ORDER BY section_id, sku_id;

SELECT '== capacity_settings 잔여 15자리 (있으면 안 됨) ==' AS section;
SELECT COUNT(*) AS remaining_15 FROM capacity_settings WHERE LENGTH(sku_id) > 14;

SELECT '== skus FK orphan 확인 (capacity_settings.sku_id 가 skus 에 없으면 출력) ==' AS section;
SELECT c.sku_id FROM capacity_settings c LEFT JOIN skus s ON s.sku_id = c.sku_id WHERE s.sku_id IS NULL;
