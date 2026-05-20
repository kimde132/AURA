-- erd_followup F1: skus 물리치수 컬럼 제거 (ADR-025 2026-05-19 갱신 결정)
--
-- depth 기반 수량 계산 영구 폐기 → width_mm/depth_mm/height_mm 컬럼 불필요.
-- 신규 init은 01_ddl.sql에서 컬럼 자체 미정의. 본 마이그레이션은 기존 운영 DB용.
--
-- 멱등 (이미 제거된 경우 ALTER TABLE이 에러를 던지지만 운영 1회 실행 가정).
-- 안전을 위해 information_schema 확인 후 조건부 DROP하는 procedure 활용.

DELIMITER //

CREATE PROCEDURE _drop_skus_physical_dimensions()
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = DATABASE() AND table_name = 'skus' AND column_name = 'width_mm'
    ) THEN
        ALTER TABLE skus DROP COLUMN width_mm;
    END IF;

    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = DATABASE() AND table_name = 'skus' AND column_name = 'depth_mm'
    ) THEN
        ALTER TABLE skus DROP COLUMN depth_mm;
    END IF;

    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = DATABASE() AND table_name = 'skus' AND column_name = 'height_mm'
    ) THEN
        ALTER TABLE skus DROP COLUMN height_mm;
    END IF;
END//

DELIMITER ;

CALL _drop_skus_physical_dimensions();
DROP PROCEDURE _drop_skus_physical_dimensions;

-- 검증
SELECT column_name
  FROM information_schema.columns
 WHERE table_schema = DATABASE() AND table_name = 'skus'
   AND column_name IN ('width_mm', 'depth_mm', 'height_mm');
-- 결과 0 row 면 정상 제거 완료.
