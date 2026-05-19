-- ============================================================
-- customer/region seed backfill (FE Q-1)
-- 2026-05-19
--
-- 실 배포 EC2 MySQL에 customers/regions 데이터가 누락되어
-- /auth/me 응답에서 customer_ids/region_ids = null로 반환되는 문제 해소.
-- 결과: TopBar breadcrumb 4단계 (`고객사 > 지역 > 창고 > zone`) 복원.
--
-- 멱등 안전 — INSERT IGNORE + UPDATE WHERE. 재실행해도 무해.
--
-- 적용 순서:
--   1. dev EC2 리허설
--   2. 운영 EC2 적용
--   3. 로그인 후 GET /auth/me 응답에 customer_ids/region_ids 포함 확인
-- ============================================================

USE aura;

-- 1. customers — 최상위 계층 (없으면 신규)
INSERT IGNORE INTO customers (customer_id, customer_name, is_active)
VALUES ('C-1', 'AURA Hospital Group', TRUE);

-- 2. regions — customer 하위 (없으면 신규)
INSERT IGNORE INTO regions (region_id, customer_id, region_name, is_active)
VALUES ('R-1', 'C-1', 'Korea', TRUE);

-- 3. sites.region_id 연결 (미연결 행만 갱신, 멱등)
UPDATE sites
SET region_id = 'R-1'
WHERE region_id IS NULL;

-- ============================================================
-- 검증 쿼리 (적용 후 실행해 결과 확인)
-- ============================================================

-- V1. 세 테이블 모두 행 존재 확인
-- SELECT COUNT(*) AS customers FROM customers WHERE customer_id = 'C-1';
-- SELECT COUNT(*) AS regions   FROM regions   WHERE region_id   = 'R-1';
-- SELECT COUNT(*) AS sites_linked FROM sites WHERE region_id IS NOT NULL;
-- 기대: 모두 >= 1

-- V2. 4단계 JOIN 검증 (auth_repo.get_user_by_id 패턴)
-- SELECT u.user_id, c.customer_name, r.region_name, s.site_name
-- FROM users u
-- LEFT JOIN sites s     ON s.site_id     = u.site_id
-- LEFT JOIN regions r   ON r.region_id   = s.region_id
-- LEFT JOIN customers c ON c.customer_id = r.customer_id
-- WHERE u.username = 'admin';
-- 기대: 4단계 모두 NOT NULL

-- V3. /auth/me 응답 — 로그인 후 customer_ids, region_ids 비-null
