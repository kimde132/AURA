# ADR-015: 플로터-Section N:M 매핑 구조

- **상태**: 확정 (2026-05-19 정규화 완성)
- **날짜**: 2026-05-08 (최초) · 2026-05-19 (section_no 위치 정규화)

## 2026-05-19 갱신 — section_no 정규화

본 ADR 초기 결정 후 `sections` 테이블에 `section_no`/`plotter_id` 컬럼이 함께 존재하던 비정규화 상태가 발견됨. 이는 단일 plotter 운영 가정 하의 비정규화로 *진짜 N:M 운영 시 한계*가 명확함 (한 section을 plotter-1의 section_no=5와 plotter-2의 section_no=3으로 동시 가리킬 수 없음).

정규화로 다음 이전:
- `sections.section_no` → `plotter_sections.section_no`
- `sections.plotter_id` → 제거 (plotter_sections.plotter_id로 단일화)
- 새 unique 키: `plotter_sections.uq_plotter_section_no (plotter_id, section_no)`

이로써 한 section이 plotter별로 *각자 다른 section_no*로 표현 가능. ADR-015의 N:M 의도가 완성됨.

영향 범위·작업 항목은 [`docs/plan/sections_normalization.md`](../plan/sections_normalization.md). 마이그레이션 SQL: `infra/mysql/migrations/20260519_sections_normalize.sql`. BE 응답 시그니처(`SectionResponse`)는 그대로 유지되어 DCA 호출은 영향 없음.

## 배경

플로터(이동형 OAK-D Pro 카메라)와 Section의 매핑을 어떻게 모델링할지 결정 필요.

```
운영 시나리오
  → 플로터 1대가 Section 여러 개를 담당할 수 있음 (소형 현장)
  → Section 1개를 플로터 여러 대가 나눠서 담당할 수 있음 (대형/긴 선반)
  → 1:1 고정 매핑은 현장 확장성 제약

확장 요구
  → 현장별로 플로터 대수와 Section 분할이 다름
  → 코드 변경 없이 데이터만으로 확장 가능해야 함
```

---

## 결정 1. plotters 테이블 — 플로터 마스터

### 결정

**plotters 테이블 신규 도입**

```sql
CREATE TABLE plotters (
  plotter_id   VARCHAR(36)  PRIMARY KEY,
  site_id      VARCHAR(36)  NOT NULL,
  plotter_name VARCHAR(100) NOT NULL,
  status       VARCHAR(20)  NOT NULL DEFAULT 'idle',
                            -- idle | scanning | error | offline
  created_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
                            ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (site_id) REFERENCES sites(site_id)
);
```

### 이유

```
플로터를 1급 엔티티로 관리
  → 상태/이름/소속 site 등 메타정보 보관
  → 모니터링/장애 대응 시 식별자 필요
```

---

## 결정 2. plotter_sections 테이블 — N:M 매핑

### 결정

**plotter_sections 매핑 테이블로 N:M 관계 표현**

```sql
-- 2026-05-19 정규화 후 최종 형태
CREATE TABLE plotter_sections (
  plotter_id  VARCHAR(36) NOT NULL,
  section_id  INT         NOT NULL,
  section_no  INT         NOT NULL,            -- goto_sec.num (plotter 시점 식별자, 2026-05-19 추가)
  priority    INT         NOT NULL DEFAULT 1,  -- 동일 Section 다수 플로터 담당 시 우선순위
  created_at  DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,

  PRIMARY KEY (plotter_id, section_id),
  UNIQUE KEY uq_plotter_section_no (plotter_id, section_no),
  FOREIGN KEY (plotter_id) REFERENCES plotters(plotter_id),
  FOREIGN KEY (section_id) REFERENCES sections(section_id)
);
```

### 이유

```
N:M 표현
  → 플로터 1대 ↔ Section 여러 개
  → Section 1개 ↔ 플로터 여러 대

priority 컬럼
  → 동일 Section을 여러 플로터가 담당할 때 어느 쪽이 먼저 시도할지 결정
  → 장애 시 fallback 순서로도 활용 가능

확장성
  → 현장 확장 시 plotter_sections 행 추가만으로 매핑 변경
  → 코드/스키마 변경 불필요
```

---

## 결정 3. Camera-ROI 매핑 — section_id 단위

### 결정

**Camera-ROI 매핑은 section_id까지 세분화 (`(camera_id + roi_coords) → section_id`)**

```
이전: (camera_id + roi_coords) → zone_id  (feature-spec §3 초기안)
변경: (camera_id + roi_coords) → section_id

이유
  → ADR-014 의 트리거 단위가 Section
  → ROI 진입 감지도 Section 단위로 일치시켜야 일관됨
```

---

## 결정 4. 권한 단위 — Zone 유지

### 결정

**권한 단위는 zone 유지 (rack/section 단위 권한 도입 안 함)**

```
zone_permissions 테이블 유지
  → user_id ↔ zone_id 관계
  → section/rack 단위 권한 신설 안 함
```

### 이유

```
운영 단순성
  → 권한을 세분화할수록 관리 비용 증가
  → 현 단계에서 zone 단위로 충분

확장 시점 분리
  → 권한 세분화 요구가 명확해진 시점에 별도 ADR로 결정
```

---

## 결정 5. API 응답 노출 정책

### 결정

**plotter / section은 내부 개념, 화면 최소 단위는 section 유지**

```
API 응답
  → plotter_id 노출 안 함 (내부 운영 정보)
  → section_id / section_name 은 응답 포함 (화면 최소 단위)
  → slot_id 는 응답 제외 (07_decisions.md `slot vs section` 정책)
```

### 이유

```
사용자 관점 단순화
  → 사용자는 "어느 선반 구획"만 알면 됨
  → 어느 플로터가 담당하는지는 운영팀 콘솔에서만 노출

ADR-011 / 07_decisions.md 정책 일관
  → 화면 최소 공간 단위 = section
```

---

## 거부된 방향

```
Rack 레이어 도입
  → plotters + plotter_sections 매핑으로 동일 효과 달성 가능
  → 별도 물리 계층 추가는 불필요한 복잡도

Zone 단위 권한 세분화 (section/rack 단위)
  → 권한 관리 비용만 증가, 현 단계 가치 낮음

플로터 1:1 고정 매핑
  → 현장 확장성 제약
  → 소형/대형 현장 모두 커버 불가
```

---

## 의존 사항

| 항목 | 내용 | 담당 |
|---|---|---|
| ADR-014 트리거 단위 | Section 단위 결정 | 본 ADR과 정합 유지 |
| DB 마이그레이션 | plotters, plotter_sections 테이블 추가 | BE/Infra |
| 시드 데이터 | 현장 매핑 초기값 입력 | 운영 |
