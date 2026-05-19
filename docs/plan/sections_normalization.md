# sections 정규화 — section_no/plotter_id를 plotter_sections로 이전

> 작성일: 2026-05-19
> 상태: 협의 중 (영향 범위·위험 평가 단계)
> 관련: ERD §4 F3 발견, ADR-015 (플로터-Section N:M)
> 트리거: ERD 검증 단계에서 `sections.plotter_id`가 비정규화로 운영되고 있음을 확인. 진짜 N:M 운영 시 한계 명확해져 미리 정규화하는 방향 검토.

## 1. 배경

### 현재 모델 (비정규화)
```sql
sections (
  section_id INT PK AI,
  section_no INT NOT NULL,            -- ← plotter 시점 식별자가 sections에 위치
  plotter_id VARCHAR(50) NULL,         -- ← FK 제약 없음
  zone_id, x_mm, y_mm, z_mm, ...
  UNIQUE KEY (section_no, plotter_id)  -- ← section_no는 plotter 스코프
)

plotter_sections (
  plotter_id, section_id, priority,
  PRIMARY KEY (plotter_id, section_id)
)
```

문제: `section_no`(임베디드 `goto_sec.num` 매핑값)는 *plotter 시점*의 식별자인데 sections에 위치. ADR-015의 진짜 N:M 운영 시 "한 section이 plotter-1의 section_no=5와 plotter-2의 section_no=3"으로 동시 가리키는 게 불가능.

### 의도된 정규화 형태
```sql
sections (
  section_id INT PK AI,
  section_name, section_code UK,
  zone_id FK, x_mm, y_mm, z_mm, camera_id, last_scanned_at, is_active
  -- section_no, plotter_id 제거 (plotter 시점 정보 아님)
)

plotter_sections (
  plotter_id VARCHAR(36) FK,
  section_id INT FK,
  section_no INT NOT NULL,             -- ← 이전
  priority INT,
  PRIMARY KEY (plotter_id, section_id),
  UNIQUE KEY uq_plotter_section_no (plotter_id, section_no)
)
```

즉:
- `sections` = plotter 무관 *zone 단위 마스터*
- `plotter_sections` = plotter별 `section_no` + priority (N:M 완전 표현)

## 2. 결정 사항

본 plan으로 다음을 진행:

### 2-1. DDL 변경
- `sections`에서 `section_no`, `plotter_id` 컬럼 제거
- `sections`의 `UNIQUE KEY uq_section_no_plotter` 제거
- `plotter_sections`에 `section_no INT NOT NULL` 컬럼 추가
- `plotter_sections`에 `UNIQUE KEY uq_plotter_section_no (plotter_id, section_no)` 추가
- (선택) `plotter_sections.plotter_id`에 이미 있는 FK 제약은 그대로

### 2-2. 데이터 마이그레이션
- 운영 데이터는 현재 단일 plotter(plotter-001)뿐이므로 단순:
  ```sql
  UPDATE plotter_sections ps
  JOIN sections s ON s.section_id = ps.section_id
  SET ps.section_no = s.section_no;
  ALTER TABLE sections DROP COLUMN section_no, DROP COLUMN plotter_id;
  ```
- seed(`02_data.sql`)도 같이 갱신

### 2-3. ADR
- ADR-015 본문에 "section_no는 plotter_sections로 이전" 갱신 단락 추가
- 신규 ADR(차기 번호)로 본 정규화 결정 정본화 가능 (선택)

## 3. 영향 범위

### 3-1. BE 코드

| 파일 | 영향 |
|---|---|
| `backend/app/api/v1/internal.py:135-167` | `GET /internal/sections/by-no?section_no=N&plotter_id=P` — SELECT를 `plotter_sections JOIN sections` 형태로 변경. **응답 시그니처는 그대로 유지** (응답에 section_no/plotter_id 포함). DCA 호출자 무영향 |
| `backend/app/api/v1/internal.py:228-235` | sections CRUD — `INSERT INTO sections` 시 section_no/plotter_id 제거, plotter_sections에 별도 INSERT |
| `backend/app/api/v1/internal.py:398-416` | settings-sync `section_mappings` 응답 — `JOIN plotter_sections`로 section_no 가져오기 |
| `backend/app/api/v1/admin*.py` 또는 sections CRUD | section CRUD 로직 일부 변경 |
| 그 외 inventory_service / scan_repo | section_no 거의 안 씀 — 영향 없음 |

### 3-2. DCA 코드

| 파일 | 영향 |
|---|---|
| `app/repositories/section_repo_http.py` | API 호출 시그니처 그대로 (`find_section_by_no(section_no, plotter_id)`) — 무영향 |
| `app/services/section_service.py` | 생성·조회 로직 — BE API 시그니처 유지 시 무영향 |
| `app/services/plotter_service.py` | `jetson.set_position(str(section_no))` — section_no를 어디서 가져오는지 변경 가능 (현재는 `/set-position` payload로 받음) |
| `app/api/v1/plotter.py:41,76` | `SetPositionRequest.section_no` — 그대로 |
| `app/models/section.py` | SectionResponse — section_no/plotter_id 그대로 응답 (BE 응답 변환만) |

### 3-3. 문서

| 파일 | 영향 |
|---|---|
| `docs/diagrams/erd.md` | sections·plotter_sections 정의 갱신, F3 해소 표시 |
| `docs/project/03_db_schema.md` | sections·plotter_sections 본문 갱신 |
| `docs/api/dca/http_api.md` §5 | sections CRUD 응답 시그니처 (section_no 포함 위치 변경 명시) |
| `docs/adr/adr_015_plotter_section_mapping.md` | 정규화 갱신 단락 추가 |
| `docs/api/system_conventions.md` | section_no 정의 갱신 (sections → plotter_sections) |

### 3-4. seed·테스트

| 영역 | 영향 |
|---|---|
| `infra/mysql/init/02_data.sql` | sections INSERT에서 section_no/plotter_id 제거, plotter_sections INSERT에 section_no 추가 |
| 단위 테스트 | sections.section_no 직접 가정하는 테스트 (있다면) 갱신 |

### 3-5. 운영 데이터 마이그레이션

운영 EC2 MySQL에 데이터가 있다면 마이그레이션 SQL 실행 필요. 단일 plotter 환경이라 단순. 다음 순서:
1. `UPDATE plotter_sections SET section_no = (sections JOIN)` — section_no 복사
2. `ALTER TABLE sections DROP COLUMN section_no`
3. `ALTER TABLE sections DROP COLUMN plotter_id`
4. 검증 쿼리로 plotter_sections 정합 확인

### 변경량 추정
- DDL/seed: ~30 LOC
- BE 코드: ~30 LOC
- DCA 코드: ~10 LOC (대부분 시그니처 유지로 무영향)
- 문서: ~3개 파일 갱신 + ADR-015 보강
- 마이그레이션 SQL: ~10 LOC + 검증

**전체 ~80~100 LOC + 마이그레이션 1회 실행**.

## 4. 위험 평가

| # | 위험 | 가능성 | 영향 | 완화 |
|---|---|---|---|---|
| R1 | 운영 데이터 손실 | 낮음 | 큼 | 마이그레이션 전 백업 SQL DUMP. 단일 plotter 환경이라 사실상 1:1 복사 |
| R2 | BE/DCA API 시그니처 깨짐 | 낮음 | 중간 | `/internal/sections/by-no` 응답 형태 그대로 유지 → 클라이언트 무영향. 단위 테스트로 검증 |
| R3 | `settings-sync section_mappings` 응답 누락 | 낮음 | 중간 | JOIN 쿼리 검증, 응답 필드 일치 확인 |
| R4 | 진짜 N:M 운영이 *영영 발생 안 함* → 작업 비용 헛수고 | 중간 | 작음 | 운영 안 해도 ERD·모델 정합성 ↑로 인계·온보딩 가치는 있음 |
| R5 | 단위 테스트가 sections.section_no를 직접 가정 | 중간 | 작음 | grep으로 빠르게 점검·갱신 |
| R6 | `plotter_sections.plotter_id VARCHAR(36)` vs DCA가 `find_section_by_no(plotter_id: str)` 전달하는 값과 타입 정합 | 낮음 | 작음 | F4와 함께 해결 (sections.plotter_id가 사라지므로 자동 해소) |

**전체 위험도: 🟡 중간**. 가장 큰 위험은 R1(운영 데이터)이고 백업·단일 plotter 환경이라 실질 위험은 낮음.

## 5. 작업 항목

### 5-1. DDL/seed
1. `infra/mysql/init/01_ddl.sql` — sections·plotter_sections 변경
2. `infra/mysql/init/02_data.sql` — seed 갱신 (sections INSERT에서 section_no 제거, plotter_sections INSERT에 section_no 추가)

### 5-2. BE 코드
1. `internal.py` `_SEC_COLS` 정의 변경 + JOIN 쿼리 작성
2. `GET /internal/sections/by-no` 쿼리 `plotter_sections JOIN sections`
3. `POST /sections` (또는 admin sections CRUD) — section_no를 plotter_sections에 별도 저장
4. settings-sync `section_mappings` 응답 JOIN
5. 테스트 갱신

### 5-3. DCA 코드
1. `section_repo_http`, `section_service` — API 시그니처 유지 시 변경 없음
2. `plotter_service` — section_no 출처 변경 (현재는 `/set-position` payload로 받으니 무영향)

### 5-4. 문서
1. ERD §1 갱신 + F3 해소 표시
2. 03_db_schema.md 갱신
3. ADR-015 본문에 정규화 갱신 단락 추가 (선택: 신규 ADR-048 별도 작성)
4. dca/http_api.md sections CRUD 응답 시그니처 점검

### 5-5. 마이그레이션
1. 백업 SQL DUMP
2. 마이그레이션 SQL 작성 (`infra/mysql/migrations/YYYYMMDD_sections_normalize.sql`)
3. 운영 EC2에 적용 후 검증 쿼리

## 6. 검증 시나리오

- **V1**: 마이그레이션 후 모든 section_id에 대해 plotter_sections에 section_no 있는지 확인
- **V2**: `GET /internal/sections/by-no?section_no=1&plotter_id=plotter-001` 응답이 마이그레이션 전과 동일한지 확인
- **V3**: settings-sync 응답 `section_mappings`가 마이그레이션 전과 동일한지 확인 (DCA 캐시 정합)
- **V4**: DCA `find_section_by_no` 호출 흐름 정상 동작 (스캔 트리거 시 plotter 이동)
- **V5**: 새 section CRUD — section_no가 plotter_sections에 저장되는지 확인
- **V6 (회귀)**: 자동 스캔 흐름, 수동 스캔 트리거 정상 동작 확인

## 7. 결정 요청 (plan 진행 여부)

본 plan을 정식 작업으로 진행할지 결정 후보:

- **(가) 즉시 진행** — 변경량 ~100 LOC, 단일 plotter 환경에서 위험 작음. ERD F3 해소 + ADR-015 정합화
- **(나) 추후로 보류** — 단일 plotter 운영 중에는 비정규화 비용 없음. 진짜 N:M 운영 임박 시 진행
- **(다) Plan만 보존, 트리거 대기** — 본 plan을 보존해두고 다음 중 하나 발생 시 진행:
  - 두 번째 plotter 도입 결정
  - sections CRUD 운영 빈도 ↑로 비정규화 비용 체감
  - 데이터 무결성 사고 발생

**추천: (다)**. 현재 운영 트리거가 약하고 위험도 작지만 비용 대비 즉시 이득도 작음. plan을 잘 정리해 두면 트리거 발생 시 즉시 실행 가능.

## 8. 비고

- 본 plan의 변경은 *BE/DCA가 작성자 단독으로 처리 가능한 영역*이라 협의 부담은 낮음.
- 마이그레이션 SQL은 운영 EC2 적용 전 dev EC2에서 1회 리허설 권장.
- ADR-015는 *N:M 매핑 결정*을 명시하나 *section_no 위치*를 명시하지 않았음. 본 plan은 ADR-015의 N:M 의도를 *완성*하는 작업으로 해석 가능.
