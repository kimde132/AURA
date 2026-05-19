# ADR-025: 선반 진열 정책 및 재고 계산 방식 (MVP 기준 확정, depth 영구 폐기)

## 날짜
2026-05-12 (최초) · 2026-05-19 (영구 폐기 갱신)

## 상태
MVP 확정 / Post-MVP depth 기반 수량 계산 영구 폐기 (2026-05-19)

## 2026-05-19 갱신 — depth 기반 수량 계산 영구 폐기

본 ADR의 "Post-MVP 조건부 검토" 항목 중 **depth 기반 수량 계산**은 다음 근거로 **영구 폐기**로 결정한다.

### 폐기 근거
1. **운영 현실성 부재**: 플로터 카메라가 미등록 SKU를 발견하는 케이스는 일상적이며, 이 경우 `skus.depth_mm`이 없어 depth 기반 수량 계산이 원천적으로 불가능. 미등록 SKU는 `motion_service._handle_section_finish`에서 `unknown_items`로 분류되어 별도 처리되므로, depth 계산이 적용되는 SKU와 안 되는 SKU가 공존하는 비대칭이 발생 → 운영 일관성 훼손.
2. **FE 사용처 0건**: SKU 물리 치수(`width_mm`/`depth_mm`/`height_mm`)는 frontend 어디서도 사용·표기되지 않는다 (`grep` 검증 — 2026-05-19).
3. **DB 사전 확장의 의미 상실**: `sections.shelf_depth_mm`은 이미 폐기됨 (`docs/project/03_db_schema.md` Deprecated 명시). 계산식 `section_total_quantity = 전면 감지 수 × (shelf_depth_mm ÷ sku.depth_mm)`이 성립하지 않는 상태로 `skus.depth_mm`만 단독 유지할 이유 없음.

### 후속 작업
- **DDL/Seed/BE 코드에서 `skus.width_mm` / `skus.depth_mm` / `skus.height_mm` 컬럼 제거** — 본 ADR 갱신과 함께 진행 (BE 영역, 작성자 단독 처리).
- 영향 위치(2026-05-19 시점):
  - `infra/mysql/init/01_ddl.sql:144-146` (skus 컬럼 3개)
  - `infra/mysql/init/02_data.sql:71-78` (seed 컬럼·값)
  - `backend/app/models/admin.py:77-79, 96-98` (SkuItem, CreateSkuRequest 필드)
  - `backend/app/repositories/admin_repo.py:179, 206-209` (SELECT/INSERT 컬럼)
  - `backend/app/repositories/inventory_repo.py:292, 305, 315, 327` (SELECT 컬럼)
  - `backend/app/services/admin_service.py:128` (매핑)
- 문서:
  - `docs/project/03_db_schema.md` skus 스키마에서 3개 컬럼 표시 제거 (본 갱신과 함께)
  - `docs/api/legacy/enterprise_integration_spec.md`는 외부 참조용 legacy이므로 갱신 안 함

### 이하 본문은 2026-05-12 시점의 결정 이력으로 보존

## 배경
depth 기반 재고 계산 방식(depth_mm → after_qty 환산)을 검토하던 중
아래 기술적 한계가 확인됨:
- OAK-D Pro 스테레오 depth: 최소 거리 80cm 필요 → 선반 근접 촬영 불가 → 기각
- Depth Anything V2 (relative): 상대값만 반환 → mm 환산 불가
- Depth Anything V2 Metric Indoor: 카메라 → 박스 거리 20~30cm 초근거리에서
  정확도 미검증, NYUv2 학습 데이터 분포 밖 가능성 있음
- 무게 센서: 비용 문제로 기각
- 카메라 2개(측면/위): HW 장착 복잡도 및 비용 문제

이에 따라 MVP 방향을 재정의하고,
Depth Anything V2 Metric Indoor 실측 가능성은 Post-MVP 조건부 검토로 유지함.

## 결정

### MVP 확정 사항
- 선반 진열은 한 층 깊이(1 depth)로 운영
- SKU별 묶음 진열 (같은 SKU끼리 같은 열에 진열) — 배치 정책과 동일
- 전면 감지 수 = 실제 재고량 (1 depth 정책으로 등가)
- 입고 시 수량은 담당자가 직접 입력 (sorter 미도입)
- 플로터 스캔으로 전면 바코드/OCR 인식 → SKU 식별 + FEFO 관리

### 바코드/OCR 인식의 역할
- 입고 완전 자동화: 불가능 (sorter 없이 뒷줄 바코드 인식 불가)
- 전면 SKU 식별 및 검증: 가능
- 진열 정책 위반 감지 (다른 SKU 혼입): 가능
- 유통기한 OCR → FEFO 관리: 가능
→ 바코드/OCR 인식은 입고 자동화보다 재고 현황 검증 + FEFO 관리에 핵심 가치

### 기업 측 분석 서버 역할
- 약품 특화 고정밀 바코드/OCR 인식
- 유통기한 OCR 판독
- retry 우선순위 산정 및 column_status/save_status 판단
- next_action 기반 플로터 최적 촬영 경로 제어
→ SSAFY 직접 구현 대비 인식 정확도 및 촬영 제어 알고리즘에서 차별화

### Post-MVP 조건부 검토 사항
- Depth Anything V2 Metric Indoor 모델의 20~30cm 근거리 실측 테스트
- 성공 시: depth 기반 수량 계산 도입
  section_total_quantity = 전면 감지 수 × (shelf_depth_mm ÷ sku.depth_mm)
- 실패 시: 한 층 진열 정책 영구 확정
- depth 도입 시에도 바코드/OCR 인식은 유지
  (SKU 식별 + 진열 위반 감지 + FEFO 관리 역할 유지)
- depth 도입 시 기업 측 분석 서버 역할 분리 더욱 명확해짐:
  기업 서버: SKU 식별 + 촬영 제어
  SSAFY:    depth 기반 수량 계산 + DB 반영

### DB 사전 확장 (전환 비용 최소화)
- skus.depth_mm FLOAT NULL 컬럼 추가 (SKU 깊이, mm 단위)
- sections.shelf_depth_mm FLOAT NULL 컬럼 추가 (선반 깊이, mm 단위)
- Post-MVP 전환 시 변경 범위: 컬럼 2개 추가(완료) + InternalService 계산식 1곳 수정

## 이유
- 한 층 진열 정책으로 depth 파악 문제 자체를 제거
- MVP 완성 우선, 기술적 깊이는 Post-MVP 시계열 물류 예측 서버로 확장
- 궁극적으로 소형 물류 자동화 에이전트 시스템으로 발전하는 방향이
  depth 방식보다 확장성이 높다고 판단

- sorter 방식 미도입 이유:
  병원/약국 창고 규모에서 sorter는 비용/복잡도 대비 효과 없음
  입고 수량 수동 입력으로 충분히 대체 가능

- depth 완전 폐기하지 않은 이유:
  Depth Anything V2 Metric Indoor 실측 미완료 상태에서 폐기 결정은 시기상조
  DB/로직 변경 비용이 극히 작아 Post-MVP 전환 부담 없음

- 기업 측 요구사항과의 정합성:
  기업 측 분석 서버는 전면 감지 + next_action 제어 담당
  depth 방향 재고 파악은 명시적으로 SSAFY 측 몫으로 분리
  실측 성공 시에도 기업 측 요구사항과 충돌 없음

## Post-MVP 확장 방향
- Depth Anything V2 Metric Indoor 실측 성공 시 depth 기반 수량 계산 도입
- 재고 변화 패턴 기반 시계열 물류 예측 서버
- 소형 물류 자동화 에이전트 시스템

## 폐기 처리

폐기 확정:
- OAK-D Pro 스테레오 depth (최소 거리 80cm, 선반 근접 불가)
- Depth Anything V2 relative 방식 (상대값만, mm 환산 불가)
- ToF 센서 / 레이저 거리 센서 / 구조광 방식 (하드웨어 추가, 프로젝트 범위 초과)
- sorter 방식 입고 자동화 (병원/약국 창고 규모에 부적합)
- **Depth Anything V2 Metric Indoor 실측 테스트** (2026-05-19 영구 폐기 갱신 — 운영 현실성·FE 미사용 근거)
- **depth_mm → 수량 환산 로직** (2026-05-19 영구 폐기)
- **skus.width_mm / skus.depth_mm / skus.height_mm / sections.shelf_depth_mm 컬럼** (2026-05-19 영구 제거 결정 — 후속 작업 명세는 §"2026-05-19 갱신" 참조)

## 영향 범위 (2026-05-12 시점)
- 00_feature_spec.md (최신화 필요 — 별도 작업)
- infra/mysql/init/01_ddl.sql
  skus 테이블에 depth_mm FLOAT NULL 컬럼 추가
  sections 테이블에 shelf_depth_mm FLOAT NULL 컬럼 추가

> 2026-05-19 영구 폐기 갱신으로 위 사전 확장 컬럼은 모두 제거 대상. 현재 시점의 후속 작업 명세는 본 문서 §"2026-05-19 갱신" 참조.
