# ADR-007: 공통 코드 테이블 미사용

- **상태**: 확정
- **날짜**: 2026-05-06

## 배경

role, alert_type, asset_type 등 코드값을 별도 code_master 테이블로 관리하는 방식을 검토했다.

## 결정

**VARCHAR 직접 저장 방식 유지**

```
이유
  → 코드값 변경 빈도 낮음 (개발자가 코드로 관리)
  → 관리자 UI에서 코드값 추가 기능 없음
  → 다국어는 프론트엔드 i18n.js로 처리
  → JOIN 없이 쿼리 단순화
  → 기업 인계 코드 가독성 우선
```

## 결과

```sql
role VARCHAR(50)        -- 'super_admin' | 'ops_manager' ...
alert_type VARCHAR(50)  -- 'expiry_warning' | 'stock_low' ...
```

- 코드 읽기 쉽고 JOIN 없어 쿼리 단순
- 다국어 처리는 프론트 i18n.js에서 담당