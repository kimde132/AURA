-- ============================================================
-- 로컬 DB 재구조화 — zone-A 단순화, tmp- 제거, 재고 다양성
-- ============================================================
-- 변경 사항:
--   1. tmp-20763000001136 → 20763000001136 (타이레놀, 숫자만)
--   2. tmp-20753000091136 → 20753000091136 (판콜에이, 숫자만)
--   3. zone-A 의 section S-3 삭제 (s-1, s-2 만 남김 — v3 narrative 정합)
--   4. zone-A 의 sku-001/002/003 → zone-B 의 S-4/S-5/S-6 로 이동
--      (sku-003 가 S-3 에 있었으므로 자동 손실 방지 — 재배치 필수)
--   5. capacity_settings 깨끗하게 정리 — zone-A 는 demo SKU 2개만
--
-- 적용:
--   docker cp exec/demo/restructure-zone-a.sql aura-local-mysql:/tmp/restructure.sql
--   docker exec aura-local-mysql sh -c "mysql --default-character-set=utf8mb4 \
--     -uroot -plocal_dev_pw aura < /tmp/restructure.sql"
-- ============================================================

SET NAMES utf8mb4;
USE aura;

-- FK 체크 잠시 해제 (rename / 삭제 안전하게)
SET FOREIGN_KEY_CHECKS = 0;

-- ── 1. SKU ID rename (tmp- → numeric) ────────────────────────
-- 두 v3 demo SKU 만 (다른 tmp- SKU 는 local DB 에 없음)
UPDATE skus SET sku_id = '20763000001136' WHERE sku_id = 'tmp-20763000001136';
UPDATE skus SET sku_id = '20753000091136' WHERE sku_id = 'tmp-20753000091136';

-- capacity_settings 의 sku_id FK 도 동기화
UPDATE capacity_settings SET sku_id = '20763000001136' WHERE sku_id = 'tmp-20763000001136';
UPDATE capacity_settings SET sku_id = '20753000091136' WHERE sku_id = 'tmp-20753000091136';

-- refill_requests FK (있으면)
UPDATE refill_requests SET sku_id = '20763000001136' WHERE sku_id = 'tmp-20763000001136';
UPDATE refill_requests SET sku_id = '20753000091136' WHERE sku_id = 'tmp-20753000091136';

-- monthly_consumption FK (있으면)
UPDATE monthly_consumption SET sku_id = '20763000001136' WHERE sku_id = 'tmp-20763000001136';
UPDATE monthly_consumption SET sku_id = '20753000091136' WHERE sku_id = 'tmp-20753000091136';

-- ── 2. zone-A 의 기존 sku-001/002/003 → zone-B 로 재배치 ─────
-- 카테고리 mismatch 있지만 demo 정리 우선
-- (sku-001 항생제 → S-4 해열진통제, sku-002 당뇨약 → S-5 소염진통제, sku-003 혈압약 → S-6 위장·항히)
UPDATE capacity_settings
   SET section_id = (SELECT section_id FROM sections WHERE section_code = 'S-4'),
       updated_at = NOW()
 WHERE site_id = 'site-001' AND sku_id = 'sku-001';
UPDATE capacity_settings
   SET section_id = (SELECT section_id FROM sections WHERE section_code = 'S-5'),
       updated_at = NOW()
 WHERE site_id = 'site-001' AND sku_id = 'sku-002';
UPDATE capacity_settings
   SET section_id = (SELECT section_id FROM sections WHERE section_code = 'S-6'),
       updated_at = NOW()
 WHERE site_id = 'site-001' AND sku_id = 'sku-003';

-- ── 3. zone-A section S-3 삭제 ──────────────────────────────
-- 의존: plotter_sections, capacity_settings (이미 비어있어야 함), camera_roi_mappings
DELETE FROM plotter_sections WHERE section_id = (SELECT section_id FROM sections WHERE section_code = 'S-3');
DELETE FROM capacity_settings WHERE section_id = (SELECT section_id FROM sections WHERE section_code = 'S-3');
DELETE FROM camera_roi_mappings WHERE section_id = (SELECT section_id FROM sections WHERE section_code = 'S-3');
DELETE FROM sections WHERE section_code = 'S-3';

SET FOREIGN_KEY_CHECKS = 1;

-- ── 4. 검증 출력 ─────────────────────────────────────────────
SELECT '== skus (v3 demo only) ==' AS section;
SELECT sku_id, sku_name, barcode FROM skus WHERE sku_id IN ('20763000001136', '20753000091136');

SELECT '== sections (zone-A) ==' AS section;
SELECT s.section_id, s.section_code, s.section_name, s.zone_id
  FROM sections s WHERE s.zone_id = 'zone-A' ORDER BY s.section_id;

SELECT '== capacity_settings (zone-A only) ==' AS section;
SELECT c.site_id, c.sku_id, c.section_id, c.standard_qty
  FROM capacity_settings c
  JOIN sections s ON s.section_id = c.section_id
 WHERE s.zone_id = 'zone-A'
 ORDER BY c.section_id, c.sku_id;

SELECT '== capacity_settings (zone-B with moved SKUs) ==' AS section;
SELECT c.site_id, c.sku_id, c.section_id, c.standard_qty
  FROM capacity_settings c
  JOIN sections s ON s.section_id = c.section_id
 WHERE s.zone_id = 'zone-B'
 ORDER BY c.section_id, c.sku_id;
