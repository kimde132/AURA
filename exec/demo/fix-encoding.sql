-- ============================================================
-- 로컬 MySQL 이중 인코딩 수복 SQL
-- ============================================================
-- 원인: 컨테이너 초기 import 시 client charset mismatch 로 UTF-8 → cp1252 →
-- UTF-8 재인코딩 발생. 한글이 "ê´€ë¦¬ìž" 같은 mojibake 로 저장됨.
--
-- 수정: 원본 02_data.sql 의 한글 값으로 UPDATE. 본 파일은 명시적 UTF-8 +
-- SET NAMES utf8mb4 로 정확히 저장.
--
-- 사용:
--   docker cp exec/demo/fix-encoding.sql aura-local-mysql:/tmp/fix.sql
--   docker exec aura-local-mysql sh -c "mysql -uroot -plocal_dev_pw aura < /tmp/fix.sql"
-- ============================================================

SET NAMES utf8mb4;
USE aura;

-- ── sites ────────────────────────────────────────────────────
UPDATE sites SET site_name='한사랑종합병원', address='경기도 성남시 분당구 야탑로 100' WHERE site_id='site-001';
UPDATE sites SET site_name='365약국 정자점',  address='경기도 성남시 분당구 정자일로 25' WHERE site_id='site-002';

-- ── zones ────────────────────────────────────────────────────
UPDATE zones SET description='처방약 구역'     WHERE zone_id='zone-A';
UPDATE zones SET description='OTC 구역'        WHERE zone_id='zone-B';
UPDATE zones SET description='종합약 구역'     WHERE zone_id='zone-C';
UPDATE zones SET description='비타민·기타 구역' WHERE zone_id='zone-D';

-- ── sections ─────────────────────────────────────────────────
UPDATE sections SET section_name='항생제 코너'     WHERE section_code='S-1';
UPDATE sections SET section_name='당뇨약 코너'     WHERE section_code='S-2';
UPDATE sections SET section_name='혈압약 코너'     WHERE section_code='S-3';
UPDATE sections SET section_name='해열진통제'      WHERE section_code='S-4';
UPDATE sections SET section_name='소염진통제'      WHERE section_code='S-5';
UPDATE sections SET section_name='위장·항히스타민' WHERE section_code='S-6';
UPDATE sections SET section_name='감기약'         WHERE section_code='S-7';
UPDATE sections SET section_name='소화제'         WHERE section_code='S-8';
UPDATE sections SET section_name='외용·소독'      WHERE section_code='S-9';
UPDATE sections SET section_name='비타민'         WHERE section_code='S-10';
UPDATE sections SET section_name='안구·구강'      WHERE section_code='S-11';
UPDATE sections SET section_name='예비'           WHERE section_code='S-12';

-- ── plotters ────────────────────────────────────────────────
UPDATE plotters SET plotter_name='한사랑 플로터 1호'  WHERE plotter_id='plotter-001';
UPDATE plotters SET plotter_name='365약국 플로터 1호' WHERE plotter_id='plotter-002';

-- ── skus (site-001 한사랑종합병원, 8종) ────────────────────
UPDATE skus SET sku_name='아목시실린 250mg', category='항생제',     unit='캡슐' WHERE sku_id='sku-001';
UPDATE skus SET sku_name='메트포르민 500mg', category='당뇨약',     unit='정'   WHERE sku_id='sku-002';
UPDATE skus SET sku_name='리시노프릴 10mg',  category='혈압약',     unit='정'   WHERE sku_id='sku-003';
UPDATE skus SET sku_name='아스피린 500mg',   category='해열진통제', unit='정'   WHERE sku_id='sku-004';
UPDATE skus SET sku_name='타이레놀 500mg',   category='해열진통제', unit='정'   WHERE sku_id='sku-005';
UPDATE skus SET sku_name='이부프로펜 200mg', category='소염진통제', unit='정'   WHERE sku_id='sku-006';
UPDATE skus SET sku_name='오메프라졸 20mg',  category='위장약',     unit='캡슐' WHERE sku_id='sku-007';
UPDATE skus SET sku_name='세티리진 10mg',    category='항히스타민', unit='정'   WHERE sku_id='sku-008';

-- ── skus (site-002 365약국 정자점, 10종) ────────────────────
UPDATE skus SET sku_name='판콜에이 시럽',    category='감기약',    unit='병'   WHERE sku_id='sku-009';
UPDATE skus SET sku_name='콜대원 코감기',    category='감기약',    unit='정'   WHERE sku_id='sku-010';
UPDATE skus SET sku_name='베아제 정',        category='소화제',    unit='정'   WHERE sku_id='sku-011';
UPDATE skus SET sku_name='베타딘 소독액',    category='외용·소독', unit='병'   WHERE sku_id='sku-012';
UPDATE skus SET sku_name='후시딘 연고',      category='외용·항생', unit='튜브' WHERE sku_id='sku-013';
UPDATE skus SET sku_name='비타민C 1000mg',  category='비타민',    unit='정'   WHERE sku_id='sku-014';
UPDATE skus SET sku_name='종합비타민',       category='비타민',    unit='정'   WHERE sku_id='sku-015';
UPDATE skus SET sku_name='마그네슘 250mg',  category='비타민',    unit='정'   WHERE sku_id='sku-016';
UPDATE skus SET sku_name='루핀 인공눈물',    category='안과',     unit='병'   WHERE sku_id='sku-017';
UPDATE skus SET sku_name='가그린 액',        category='구강',     unit='병'   WHERE sku_id='sku-018';

-- ── skus (tmp- 시연 SKU — 누락 시 INSERT) ───────────────────
UPDATE skus SET sku_name='판콜에이' WHERE sku_id='tmp-20753000091136';

-- ── users ───────────────────────────────────────────────────
UPDATE users SET display_name='관리자'         WHERE user_id='user-001';
UPDATE users SET display_name='한사랑 운영자'  WHERE user_id='user-002';
UPDATE users SET display_name='365약국 현장'   WHERE user_id='user-003';
UPDATE users SET display_name='AI 모니터'      WHERE user_id='user-004';

-- ── 검증 ─────────────────────────────────────────────────────
SELECT '== sites ==' AS section;
SELECT site_id, site_name FROM sites;
SELECT '== users ==' AS section;
SELECT user_id, display_name FROM users;
SELECT '== sku sample ==' AS section;
SELECT sku_id, sku_name FROM skus WHERE sku_id IN ('sku-001','sku-005','tmp-20753000091136');
