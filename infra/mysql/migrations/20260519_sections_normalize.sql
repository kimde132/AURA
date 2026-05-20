-- ============================================================
-- ADR-015 정규화 마이그레이션 (2026-05-19)
-- sections.section_no / sections.plotter_id → plotter_sections로 이전
--
-- 적용 전 백업 권장:
--   docker exec mysql mysqldump -uroot -p${MYSQL_ROOT_PASSWORD} aura sections plotter_sections > backup_sections.sql
--
-- 운영 EC2 적용 순서:
--   1. 백업
--   2. dev EC2에서 리허설
--   3. 운영 EC2에서 적용 + 검증 쿼리 실행
--   4. 검증 통과 시 BE 재배포
-- ============================================================

USE aura;

-- 1. plotter_sections에 section_no 컬럼 추가 (기본값 0으로 임시 설정 후 UPDATE)
ALTER TABLE plotter_sections
ADD COLUMN section_no INT NOT NULL DEFAULT 0
COMMENT '임베디드 goto_sec.num 매핑용 (plotter 시점 식별자, ADR-015 정규화)';

-- 2. sections.section_no를 plotter_sections.section_no로 복사
UPDATE plotter_sections ps
JOIN sections s ON s.section_id = ps.section_id
SET ps.section_no = s.section_no
WHERE ps.section_no = 0;

-- 3. plotter_sections에 UNIQUE 키 추가 — (plotter_id, section_no) 유일성 보장
ALTER TABLE plotter_sections
ADD UNIQUE KEY uq_plotter_section_no (plotter_id, section_no);

-- 4. sections에서 UNIQUE 키 제거 (section_no, plotter_id 컬럼 제거 전제)
ALTER TABLE sections
DROP INDEX uq_section_no_plotter;

-- 5. sections에서 section_no, plotter_id 컬럼 제거
ALTER TABLE sections
DROP COLUMN section_no,
DROP COLUMN plotter_id;

-- ============================================================
-- 검증 쿼리 (적용 후 실행해 결과 확인)
-- ============================================================

-- V1. plotter_sections.section_no가 모두 채워졌는지 (0이 없어야 함)
-- SELECT COUNT(*) AS zero_section_no FROM plotter_sections WHERE section_no = 0;
-- 기대: 0

-- V2. sections의 section_id별로 plotter_sections에 매핑 행이 있는지 (NULL=초기 미매핑은 정상)
-- SELECT s.section_id, s.section_code, ps.plotter_id, ps.section_no
-- FROM sections s
-- LEFT JOIN plotter_sections ps ON ps.section_id = s.section_id
-- ORDER BY s.section_id;

-- V3. 마이그레이션 전후 section_no 일관성 — backup_sections.sql과 비교

-- V4. UNIQUE 키 제대로 추가됐는지
-- SHOW INDEX FROM plotter_sections WHERE Key_name = 'uq_plotter_section_no';
-- 기대: (plotter_id, section_no) 인덱스 표시
