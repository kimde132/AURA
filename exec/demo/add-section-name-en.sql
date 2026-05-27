-- 납품용 i18n — sections 테이블에 section_name_en 컬럼 추가 + 영문명 시드
--
-- 적용 대상: 운영 EC2 의 aura DB (또는 로컬 dev).
-- 멱등: ADD COLUMN IF NOT EXISTS / UPDATE 만 사용. 여러 번 실행해도 안전.
--
-- 사용 (EC2):
--   MYSQL_PASS=$(sudo grep '^MYSQL_ROOT_PASSWORD=' /home/ubuntu/app/.env | cut -d= -f2)
--   sudo docker exec -i mysql mysql -uroot -p"$MYSQL_PASS" aura < add-section-name-en.sql

USE aura;

-- 1. 컬럼 추가 (없으면 추가)
SET @col_exists := (
  SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
  WHERE TABLE_SCHEMA = DATABASE()
    AND TABLE_NAME = 'sections'
    AND COLUMN_NAME = 'section_name_en'
);
SET @ddl := IF(@col_exists = 0,
  'ALTER TABLE sections ADD COLUMN section_name_en VARCHAR(100) NULL COMMENT ''영문 표시용'' AFTER section_name',
  'SELECT 1');
PREPARE stmt FROM @ddl;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- 2. 영문명 seed (section_code 매칭). 정합 안 되는 운영 DB 라면 행 단위로 NULL 유지 → backend fallback.
UPDATE sections SET section_name_en = 'Pain Reliever Corner'        WHERE section_code = 'S-1';
UPDATE sections SET section_name_en = 'Cold Medicine Corner'        WHERE section_code = 'S-2';
UPDATE sections SET section_name_en = 'Pain Relievers'              WHERE section_code = 'S-4';
UPDATE sections SET section_name_en = 'NSAIDs'                      WHERE section_code = 'S-5';
UPDATE sections SET section_name_en = 'GI & Antihistamines'         WHERE section_code = 'S-6';
UPDATE sections SET section_name_en = 'Cold Medicines'              WHERE section_code = 'S-7';
UPDATE sections SET section_name_en = 'Digestives'                  WHERE section_code = 'S-8';
UPDATE sections SET section_name_en = 'Topical & Antiseptics'       WHERE section_code = 'S-9';
UPDATE sections SET section_name_en = 'Vitamins'                    WHERE section_code = 'S-10';
UPDATE sections SET section_name_en = 'Eye & Oral Care'             WHERE section_code = 'S-11';
UPDATE sections SET section_name_en = 'Reserve'                     WHERE section_code = 'S-12';
UPDATE sections SET section_name_en = 'Vitamin Corner'              WHERE section_code = 'S-13';
UPDATE sections SET section_name_en = 'Nutritional Supplements'     WHERE section_code = 'S-14';

-- 3. 시연 SKU 매핑 정합용 — 운영 DB 의 S-1/S-2 section_name 이 "항생제 코너" 등 다른 값일 수도 있어
-- 한국어 원본도 함께 정합 (선택). 주석 처리 — 한국어는 그대로 두고 EN 만 보강하려면 위만 실행.
-- UPDATE sections SET section_name = '해열진통제 코너' WHERE section_code = 'S-1';
-- UPDATE sections SET section_name = '감기약 코너'     WHERE section_code = 'S-2';

-- 4. 검증
SELECT section_id, section_code, section_name, section_name_en FROM sections ORDER BY section_id;