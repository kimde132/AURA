# ERD 검증 후속 정합 작업 — F1 / F7

> 작성일: 2026-05-19
> 상태: 후속 작업 대기 (작성자 단독 영역)
> 관련: ERD 검증 §4 발견 — F1, F7
> 영역: BE / DDL / seed 코드 변경. 협의 항목 없음 (정책은 이미 확정).

## 1. 배경

ERD 검증 단계에서 7건의 정합 이슈가 발견되었고, 다음과 같이 처리되었다:

| 이슈 | 처리 |
|---|---|
| F2, F4, F6 | 즉시 해소 (문서 보강 / 자동 해소 / 한 줄 추가) |
| F3 | sections 정규화 작업으로 해소 |
| F5 | 의도된 상태, 그대로 유지 |
| **F1, F7** | **본 plan 대상 — 작성자 단독 BE/DDL 변경** |

본 plan은 작성자 단독 영역이므로 협의 항목 없이 실행 시점만 결정하면 된다.

## 2. F1 — skus 물리치수 컬럼 제거

### 결정 (이미 확정)
ADR-025 갱신(2026-05-19)으로 depth 기반 수량 계산 영구 폐기 + `skus.width_mm/depth_mm/height_mm` 컬럼 제거 결정.

### 변경 위치
ADR-025 §"2026-05-19 갱신 — depth 기반 수량 계산 영구 폐기" 후속 작업에 이미 명시:

- `infra/mysql/init/01_ddl.sql:144-147` — `skus.width_mm / depth_mm / height_mm` 컬럼 3개 제거
- `infra/mysql/init/02_data.sql:71-78` — seed INSERT에서 컬럼·값 제거
- `backend/app/models/admin.py:77-79, 96-98` — `SkuItem`, `CreateSkuRequest`에서 필드 3개 제거
- `backend/app/repositories/admin_repo.py:179, 206-209` — SELECT/INSERT 컬럼 제거
- `backend/app/repositories/inventory_repo.py:292, 305, 315, 327` — SELECT 컬럼 제거 (4곳)
- `backend/app/services/admin_service.py:128` — 매핑 제거

### 추가 작업
- 운영 데이터 마이그레이션: `ALTER TABLE skus DROP COLUMN width_mm, DROP COLUMN depth_mm, DROP COLUMN height_mm;`
- 가능하면 `infra/mysql/migrations/` 디렉토리에 마이그레이션 SQL 추가
- 03_db_schema.md / ERD §1 sections·skus 본문은 이미 갱신됨 (`width_mm/depth_mm/height_mm` 제거 명시)

### 변경 분량
- DDL/seed: ~10 LOC
- BE 코드: ~15 LOC (필드 3개 × 5~6 위치)

### 검증
- 운영 데이터 없는 dev EC2에서 마이그레이션 리허설
- admin SKU 등록/조회 응답이 width/depth/height 빠진 상태로 정상 동작
- 인벤토리 응답 회귀 없음

---

## 3. F7 — scan_sessions.scan_id 타입 정합

### 발견
- ADR-028 / ADR-030 / result.md C1: scan_id는 **전 레이어 int 통일**
- BE 코드 `motion_service.execute_analyze_overview`에서 `scan_id_str = str(scan_id)` 후 `scan_repo.create_scan_session(scan_id_str, ...)`로 string 전달
- MongoDB `scan_sessions.scan_id`가 string으로 저장될 가능성

### 결정
int 통일이 정본. BE 코드에서 MongoDB로 저장 시에도 int로 전달.

### 변경 위치 (예상)
- `backend/app/repositories/scan_repo.py` — `create_scan_session(scan_id: int, ...)` 시그니처 변경
- `backend/app/services/internal_service.py` — scan_id 처리 시 int 유지
- `onpremise/embedded/device_control_api/app/services/motion_service.py` 등에서 `scan_id_str = str(scan_id)` 변환 제거
- MongoDB 기존 데이터 마이그레이션 필요 (string → int)
  ```javascript
  db.scan_sessions.find({scan_id: {$type: "string"}}).forEach(doc => {
      db.scan_sessions.updateOne({_id: doc._id}, {$set: {scan_id: parseInt(doc.scan_id)}});
  });
  // scan_items도 동일하게
  ```

### 변경 분량
- BE 코드: ~10~20 LOC
- DCA `motion_service.py`: ~5 LOC
- MongoDB 마이그레이션 스크립트: 짧음

### 검증
- mock 시나리오 1·2·3 정상 동작
- scan_sessions / scan_items 컬렉션 새 doc이 int로 저장되는지 확인
- 운영 데이터 마이그레이션 후 인덱스 정합 (UNIQUE `scan_id` 인덱스)

### 위험
- 운영 데이터 마이그레이션 시 동시에 신규 스캔이 일어나면 충돌 가능 — 점검 시점에 스캔 트리거 일시 중지 권장

---

## 4. 실행 순서 권장

1. **F1 먼저** — ADR-025 본문에 위치가 명시되어 있어 작업 부담 최소. BE 코드 변경 5~6곳 동시 일괄.
2. **F7 다음** — MongoDB 마이그레이션 동반이라 운영 시점 조정 필요. F1 완료 후 안정화된 베이스에서 진행.

## 5. 실행 시점 트리거

- **즉시 진행**: ERD 검증 마무리 정합성 가치
- **다음 PR 묶음**: 다른 BE/DDL 작업과 함께
- **보류**: 운영 사고나 명시적 트리거 발생 시

추천: 작성자 일정에 맞춰 **다음 BE/DDL 작업 묶음**에 포함. 본 plan은 변경 위치가 완전히 명시되어 있어 실행만 하면 된다.

## 6. 비고

- 본 plan은 협의 항목 없음 — 정책은 이미 ADR-025/030/result.md C1에서 확정.
- F1은 ADR-025 §"2026-05-19 갱신"과 정합 — plan 본문은 그 ADR로 cross-link.
- F7은 별도 ADR로 승격할 만큼 큰 결정 아니라 plan으로만 추적.
- 본 plan 완료 시 ERD §4 정합 이슈 표가 전부 해소됨 (F1/F7 ✅ 표시).
