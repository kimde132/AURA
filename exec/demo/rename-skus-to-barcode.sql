-- ============================================================
-- sku-NNN → barcode 형식 (13자리 숫자) rename
-- ============================================================
-- 사용자 요청: "sku-001 말고 20763000001136, 20753000091136 와 비슷한 sku 로"
-- 효과: 모든 SKU id 가 숫자만 — 운영 데이터 같은 자연스러운 형태.
--
-- 매핑: sku-NNN.barcode (이미 13자리 숫자) → sku_id 로 그대로 사용.
--   sku-001 → 8801234567001
--   sku-002 → 8801234567002
--   ... sku-018 → 8809876543018
--
-- 적용:
--   docker cp exec/demo/rename-skus-to-barcode.sql aura-local-mysql:/tmp/r.sql
--   docker exec aura-local-mysql sh -c "mysql --default-character-set=utf8mb4 \
--     -uroot -plocal_dev_pw aura < /tmp/r.sql"
-- ============================================================

SET NAMES utf8mb4;
USE aura;
SET FOREIGN_KEY_CHECKS = 0;

-- skus 본체 — barcode 가 sku_id 가 됨
UPDATE skus SET sku_id = '8801234567001' WHERE sku_id = 'sku-001';
UPDATE skus SET sku_id = '8801234567002' WHERE sku_id = 'sku-002';
UPDATE skus SET sku_id = '8801234567003' WHERE sku_id = 'sku-003';
UPDATE skus SET sku_id = '8801234567004' WHERE sku_id = 'sku-004';
UPDATE skus SET sku_id = '8801234567005' WHERE sku_id = 'sku-005';
UPDATE skus SET sku_id = '8801234567006' WHERE sku_id = 'sku-006';
UPDATE skus SET sku_id = '8801234567007' WHERE sku_id = 'sku-007';
UPDATE skus SET sku_id = '8801234567008' WHERE sku_id = 'sku-008';
UPDATE skus SET sku_id = '8809876543009' WHERE sku_id = 'sku-009';
UPDATE skus SET sku_id = '8809876543010' WHERE sku_id = 'sku-010';
UPDATE skus SET sku_id = '8809876543011' WHERE sku_id = 'sku-011';
UPDATE skus SET sku_id = '8809876543012' WHERE sku_id = 'sku-012';
UPDATE skus SET sku_id = '8809876543013' WHERE sku_id = 'sku-013';
UPDATE skus SET sku_id = '8809876543014' WHERE sku_id = 'sku-014';
UPDATE skus SET sku_id = '8809876543015' WHERE sku_id = 'sku-015';
UPDATE skus SET sku_id = '8809876543016' WHERE sku_id = 'sku-016';
UPDATE skus SET sku_id = '8809876543017' WHERE sku_id = 'sku-017';
UPDATE skus SET sku_id = '8809876543018' WHERE sku_id = 'sku-018';

-- FK 동기화 (capacity_settings, refill_requests, monthly_consumption)
-- sku_id 4..18 명시 매핑 — SUBSTRING 계산 버그 회피 (이전 시도에서 15자리 결과 발생)
UPDATE capacity_settings SET sku_id = '8801234567001' WHERE sku_id = 'sku-001';
UPDATE capacity_settings SET sku_id = '8801234567002' WHERE sku_id = 'sku-002';
UPDATE capacity_settings SET sku_id = '8801234567003' WHERE sku_id = 'sku-003';
UPDATE capacity_settings SET sku_id = '8801234567004' WHERE sku_id = 'sku-004';
UPDATE capacity_settings SET sku_id = '8801234567005' WHERE sku_id = 'sku-005';
UPDATE capacity_settings SET sku_id = '8801234567006' WHERE sku_id = 'sku-006';
UPDATE capacity_settings SET sku_id = '8801234567007' WHERE sku_id = 'sku-007';
UPDATE capacity_settings SET sku_id = '8801234567008' WHERE sku_id = 'sku-008';
UPDATE capacity_settings SET sku_id = '8809876543009' WHERE sku_id = 'sku-009';
UPDATE capacity_settings SET sku_id = '8809876543010' WHERE sku_id = 'sku-010';
UPDATE capacity_settings SET sku_id = '8809876543011' WHERE sku_id = 'sku-011';
UPDATE capacity_settings SET sku_id = '8809876543012' WHERE sku_id = 'sku-012';
UPDATE capacity_settings SET sku_id = '8809876543013' WHERE sku_id = 'sku-013';
UPDATE capacity_settings SET sku_id = '8809876543014' WHERE sku_id = 'sku-014';
UPDATE capacity_settings SET sku_id = '8809876543015' WHERE sku_id = 'sku-015';
UPDATE capacity_settings SET sku_id = '8809876543016' WHERE sku_id = 'sku-016';
UPDATE capacity_settings SET sku_id = '8809876543017' WHERE sku_id = 'sku-017';
UPDATE capacity_settings SET sku_id = '8809876543018' WHERE sku_id = 'sku-018';

UPDATE refill_requests SET sku_id = '8801234567001' WHERE sku_id = 'sku-001';
UPDATE refill_requests SET sku_id = '8801234567002' WHERE sku_id = 'sku-002';
UPDATE refill_requests SET sku_id = '8801234567003' WHERE sku_id = 'sku-003';
UPDATE refill_requests SET sku_id = '8801234567004' WHERE sku_id = 'sku-004';
UPDATE refill_requests SET sku_id = '8801234567005' WHERE sku_id = 'sku-005';
UPDATE refill_requests SET sku_id = '8801234567006' WHERE sku_id = 'sku-006';
UPDATE refill_requests SET sku_id = '8801234567007' WHERE sku_id = 'sku-007';
UPDATE refill_requests SET sku_id = '8801234567008' WHERE sku_id = 'sku-008';
UPDATE refill_requests SET sku_id = '8809876543009' WHERE sku_id = 'sku-009';
UPDATE refill_requests SET sku_id = '8809876543010' WHERE sku_id = 'sku-010';
UPDATE refill_requests SET sku_id = '8809876543011' WHERE sku_id = 'sku-011';
UPDATE refill_requests SET sku_id = '8809876543012' WHERE sku_id = 'sku-012';
UPDATE refill_requests SET sku_id = '8809876543013' WHERE sku_id = 'sku-013';
UPDATE refill_requests SET sku_id = '8809876543014' WHERE sku_id = 'sku-014';
UPDATE refill_requests SET sku_id = '8809876543015' WHERE sku_id = 'sku-015';
UPDATE refill_requests SET sku_id = '8809876543016' WHERE sku_id = 'sku-016';
UPDATE refill_requests SET sku_id = '8809876543017' WHERE sku_id = 'sku-017';
UPDATE refill_requests SET sku_id = '8809876543018' WHERE sku_id = 'sku-018';

UPDATE monthly_consumption SET sku_id = '8801234567001' WHERE sku_id = 'sku-001';
UPDATE monthly_consumption SET sku_id = '8801234567002' WHERE sku_id = 'sku-002';
UPDATE monthly_consumption SET sku_id = '8801234567003' WHERE sku_id = 'sku-003';
UPDATE monthly_consumption SET sku_id = '8801234567004' WHERE sku_id = 'sku-004';
UPDATE monthly_consumption SET sku_id = '8801234567005' WHERE sku_id = 'sku-005';
UPDATE monthly_consumption SET sku_id = '8801234567006' WHERE sku_id = 'sku-006';
UPDATE monthly_consumption SET sku_id = '8801234567007' WHERE sku_id = 'sku-007';
UPDATE monthly_consumption SET sku_id = '8801234567008' WHERE sku_id = 'sku-008';
UPDATE monthly_consumption SET sku_id = '8809876543009' WHERE sku_id = 'sku-009';
UPDATE monthly_consumption SET sku_id = '8809876543010' WHERE sku_id = 'sku-010';
UPDATE monthly_consumption SET sku_id = '8809876543011' WHERE sku_id = 'sku-011';
UPDATE monthly_consumption SET sku_id = '8809876543012' WHERE sku_id = 'sku-012';
UPDATE monthly_consumption SET sku_id = '8809876543013' WHERE sku_id = 'sku-013';
UPDATE monthly_consumption SET sku_id = '8809876543014' WHERE sku_id = 'sku-014';
UPDATE monthly_consumption SET sku_id = '8809876543015' WHERE sku_id = 'sku-015';
UPDATE monthly_consumption SET sku_id = '8809876543016' WHERE sku_id = 'sku-016';
UPDATE monthly_consumption SET sku_id = '8809876543017' WHERE sku_id = 'sku-017';
UPDATE monthly_consumption SET sku_id = '8809876543018' WHERE sku_id = 'sku-018';

SET FOREIGN_KEY_CHECKS = 1;

-- 검증
SELECT '== skus (전체 — 모두 숫자) ==' AS section;
SELECT sku_id, sku_name FROM skus WHERE sku_id NOT LIKE 'sku-%' ORDER BY sku_id;

SELECT '== capacity_settings 잔여 sku- 확인 (있으면 안 됨) ==' AS section;
SELECT COUNT(*) AS remaining FROM capacity_settings WHERE sku_id LIKE 'sku-%';
