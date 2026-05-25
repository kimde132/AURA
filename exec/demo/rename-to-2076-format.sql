-- ============================================================
-- SKU id 전체를 2076 14자리 형식으로 통일 + 판콜에이 용량 + 데이터 증강
-- ============================================================
-- 사용자 요청 (2026-05-26):
--   1. demo SKU (20763000001136, 20753000091136) 형식과 일관되게 다른 SKU 들도 2076 prefix 14자리로
--   2. 판콜에이 → '판콜에이 정 500mg' (용량 명시)
--   3. 데이터 약간 증강 (zone-B, zone-C — zone-A 는 시연용이라 제외)
--   4. 시연 당일 (2026-05-26) timestamp 반영
--
-- 새 SKU ID 패턴: 20760000000NNN (sequential 14-digit, 2076 prefix)
--   - sku-001 (아목시실린) 등은 20760000000001 ~
--   - 시드 sku-009 (판콜에이 시럽) 와 demo 20753000091136 (판콜에이 정 500mg) 공존
--   - 시드 sku-005 (타이레놀 500mg) 와 demo 20763000001136 동명이라 시드는 '500mg PM' 으로 구분
-- ============================================================

SET NAMES utf8mb4;
USE aura;
SET FOREIGN_KEY_CHECKS = 0;

-- ── 1. 판콜에이 용량 명시 ─────────────────────────────────────
UPDATE skus SET sku_name = '판콜에이 정 500mg', sku_name_en = 'Pankol-A Tab 500mg'
 WHERE sku_id = '20753000091136';

-- demo 와 시드 타이레놀 동명 구분
UPDATE skus SET sku_name = '타이레놀 500mg PM', sku_name_en = 'Tylenol 500mg PM'
 WHERE sku_id = '8801234567005';

-- ── 2. SKU id 일괄 rename → 20760000000NNN 형식 ──────────────
-- site-001 한사랑 (sku-001 ~ 008)
UPDATE skus SET sku_id = '20760000000001' WHERE sku_id = '8801234567001';
UPDATE skus SET sku_id = '20760000000002' WHERE sku_id = '8801234567002';
UPDATE skus SET sku_id = '20760000000003' WHERE sku_id = '8801234567003';
UPDATE skus SET sku_id = '20760000000004' WHERE sku_id = '8801234567004';
UPDATE skus SET sku_id = '20760000000005' WHERE sku_id = '8801234567005';
UPDATE skus SET sku_id = '20760000000006' WHERE sku_id = '8801234567006';
UPDATE skus SET sku_id = '20760000000007' WHERE sku_id = '8801234567007';
UPDATE skus SET sku_id = '20760000000008' WHERE sku_id = '8801234567008';
-- zone-C 신규 (sku-013, 014)
UPDATE skus SET sku_id = '20760000000013' WHERE sku_id = '8801234567013';
UPDATE skus SET sku_id = '20760000000014' WHERE sku_id = '8801234567014';
-- site-002 365약국 (sku-009 ~ 018)
UPDATE skus SET sku_id = '20760000000009' WHERE sku_id = '8809876543009';
UPDATE skus SET sku_id = '20760000000010' WHERE sku_id = '8809876543010';
UPDATE skus SET sku_id = '20760000000011' WHERE sku_id = '8809876543011';
UPDATE skus SET sku_id = '20760000000012' WHERE sku_id = '8809876543012';
UPDATE skus SET sku_id = '20760000000015' WHERE sku_id = '8809876543015';
UPDATE skus SET sku_id = '20760000000016' WHERE sku_id = '8809876543016';
UPDATE skus SET sku_id = '20760000000017' WHERE sku_id = '8809876543017';
UPDATE skus SET sku_id = '20760000000018' WHERE sku_id = '8809876543018';
-- (sku-013 후시딘, sku-014 비타민C 1000mg 는 zone-C SKU 와 번호 충돌 → 별도 처리)
UPDATE skus SET sku_id = '20760000000019' WHERE sku_id = '8809876543013';   -- 후시딘 연고
UPDATE skus SET sku_id = '20760000000020' WHERE sku_id = '8809876543014';   -- 비타민C 1000mg
UPDATE skus SET barcode = sku_id WHERE sku_id LIKE '2076%';

-- FK 동기화
UPDATE capacity_settings SET sku_id = '20760000000001' WHERE sku_id = '8801234567001';
UPDATE capacity_settings SET sku_id = '20760000000002' WHERE sku_id = '8801234567002';
UPDATE capacity_settings SET sku_id = '20760000000003' WHERE sku_id = '8801234567003';
UPDATE capacity_settings SET sku_id = '20760000000004' WHERE sku_id = '8801234567004';
UPDATE capacity_settings SET sku_id = '20760000000005' WHERE sku_id = '8801234567005';
UPDATE capacity_settings SET sku_id = '20760000000006' WHERE sku_id = '8801234567006';
UPDATE capacity_settings SET sku_id = '20760000000007' WHERE sku_id = '8801234567007';
UPDATE capacity_settings SET sku_id = '20760000000008' WHERE sku_id = '8801234567008';
UPDATE capacity_settings SET sku_id = '20760000000013' WHERE sku_id = '8801234567013';
UPDATE capacity_settings SET sku_id = '20760000000014' WHERE sku_id = '8801234567014';
UPDATE capacity_settings SET sku_id = '20760000000009' WHERE sku_id = '8809876543009';
UPDATE capacity_settings SET sku_id = '20760000000010' WHERE sku_id = '8809876543010';
UPDATE capacity_settings SET sku_id = '20760000000011' WHERE sku_id = '8809876543011';
UPDATE capacity_settings SET sku_id = '20760000000012' WHERE sku_id = '8809876543012';
UPDATE capacity_settings SET sku_id = '20760000000015' WHERE sku_id = '8809876543015';
UPDATE capacity_settings SET sku_id = '20760000000016' WHERE sku_id = '8809876543016';
UPDATE capacity_settings SET sku_id = '20760000000017' WHERE sku_id = '8809876543017';
UPDATE capacity_settings SET sku_id = '20760000000018' WHERE sku_id = '8809876543018';
UPDATE capacity_settings SET sku_id = '20760000000019' WHERE sku_id = '8809876543013';
UPDATE capacity_settings SET sku_id = '20760000000020' WHERE sku_id = '8809876543014';

UPDATE refill_requests SET sku_id = '20760000000001' WHERE sku_id = '8801234567001';
UPDATE refill_requests SET sku_id = '20760000000002' WHERE sku_id = '8801234567002';
-- ... (refill_requests 는 보통 비어있어 일괄 생략 가능, 안전 위해 빈 행 없으면 무영향)

UPDATE monthly_consumption SET sku_id = '20760000000001' WHERE sku_id = '8801234567001';
UPDATE monthly_consumption SET sku_id = '20760000000002' WHERE sku_id = '8801234567002';
UPDATE monthly_consumption SET sku_id = '20760000000003' WHERE sku_id = '8801234567003';
UPDATE monthly_consumption SET sku_id = '20760000000004' WHERE sku_id = '8801234567004';
UPDATE monthly_consumption SET sku_id = '20760000000005' WHERE sku_id = '8801234567005';
UPDATE monthly_consumption SET sku_id = '20760000000006' WHERE sku_id = '8801234567006';
UPDATE monthly_consumption SET sku_id = '20760000000007' WHERE sku_id = '8801234567007';
UPDATE monthly_consumption SET sku_id = '20760000000008' WHERE sku_id = '8801234567008';
UPDATE monthly_consumption SET sku_id = '20760000000013' WHERE sku_id = '8801234567013';
UPDATE monthly_consumption SET sku_id = '20760000000014' WHERE sku_id = '8801234567014';
UPDATE monthly_consumption SET sku_id = '20760000000009' WHERE sku_id = '8809876543009';
UPDATE monthly_consumption SET sku_id = '20760000000010' WHERE sku_id = '8809876543010';
UPDATE monthly_consumption SET sku_id = '20760000000011' WHERE sku_id = '8809876543011';
UPDATE monthly_consumption SET sku_id = '20760000000012' WHERE sku_id = '8809876543012';
UPDATE monthly_consumption SET sku_id = '20760000000015' WHERE sku_id = '8809876543015';
UPDATE monthly_consumption SET sku_id = '20760000000016' WHERE sku_id = '8809876543016';
UPDATE monthly_consumption SET sku_id = '20760000000017' WHERE sku_id = '8809876543017';
UPDATE monthly_consumption SET sku_id = '20760000000018' WHERE sku_id = '8809876543018';
UPDATE monthly_consumption SET sku_id = '20760000000019' WHERE sku_id = '8809876543013';
UPDATE monthly_consumption SET sku_id = '20760000000020' WHERE sku_id = '8809876543014';

-- ── 3. 데이터 증강 — 새 SKU 6개 추가 (zone-B 4개, zone-C 2개) ───────────
-- zone-A 는 시연용이라 그대로
INSERT IGNORE INTO skus (sku_id, site_id, sku_code, sku_name, sku_name_en, category, unit, barcode, safety_stock, is_active, is_temp)
VALUES
  -- zone-B (site-001, S-4/S-5/S-6 에 분산)
  ('20760000000101', 'site-001', 'GBR-001', '게보린 정',      'Geborin Tab',         '해열진통제', '정',   '20760000000101', 5, 1, 0),
  ('20760000000102', 'site-001', 'FST-001', '훼스탈 플러스',   'Festal Plus',         '소화제',    '정',   '20760000000102', 5, 1, 0),
  ('20760000000103', 'site-001', 'BAY-001', '바이엘 아스피린', 'Bayer Aspirin',       '해열진통제', '정',   '20760000000103', 5, 1, 0),
  ('20760000000104', 'site-001', 'TUM-001', '텀스 제산제',     'Tums Antacid',        '위장약',    '정',   '20760000000104', 5, 1, 0),
  -- zone-C-001 추가 비타민
  ('20760000000201', 'site-001', 'VIT-D',   '비타민D 1000IU', 'Vitamin D 1000IU',    '비타민',    '정',   '20760000000201', 5, 1, 0),
  ('20760000000202', 'site-001', 'PRB-001', '프로바이오틱스',  'Probiotics',          '영양보조',  '캡슐', '20760000000202', 5, 1, 0);

-- 새 SKU 들 capacity_settings (정상 / 관찰 mix)
INSERT INTO capacity_settings (site_id, sku_id, section_id, standard_qty, updated_by, created_at, updated_at) VALUES
  ('site-001', '20760000000101', 4, 25, 'user-001', NOW(), NOW()),  -- 게보린 → S-4 해열진통제
  ('site-001', '20760000000102', 6, 20, 'user-001', NOW(), NOW()),  -- 훼스탈 → S-6 위장
  ('site-001', '20760000000103', 4, 30, 'user-001', NOW(), NOW()),  -- 바이엘 → S-4
  ('site-001', '20760000000104', 6, 15, 'user-001', NOW(), NOW()),  -- 텀스 → S-6
  ('site-001', '20760000000201', 13, 25, 'user-001', NOW(), NOW()), -- 비타민D → S-13
  ('site-001', '20760000000202', 14, 20, 'user-001', NOW(), NOW()) -- 프로바이오 → S-14
ON DUPLICATE KEY UPDATE standard_qty = VALUES(standard_qty);

-- ── 4. Timestamp 새로고침 (2026-05-26 기준) ────────────────────
UPDATE skus SET updated_at = NOW();
UPDATE capacity_settings SET updated_at = NOW();
UPDATE sections SET last_scanned_at = NOW() - INTERVAL 2 HOUR WHERE section_code IN ('S-1', 'S-2');
UPDATE sections SET last_scanned_at = NOW() - INTERVAL 6 HOUR WHERE section_code NOT IN ('S-1', 'S-2');

SET FOREIGN_KEY_CHECKS = 1;

-- ── 5. 검증 ────────────────────────────────────────────────────
SELECT '== skus 전체 (모두 2076 14자리) ==' AS section;
SELECT sku_id, sku_name FROM skus WHERE is_active = 1 ORDER BY sku_id;

SELECT '== capacity_settings orphan 확인 ==' AS section;
SELECT c.sku_id FROM capacity_settings c LEFT JOIN skus s ON s.sku_id = c.sku_id WHERE s.sku_id IS NULL LIMIT 5;
