# AURA Frontend — Version History

이 문서는 AURA frontend의 주요 버전 milestone을 1 페이지로 요약합니다. 각 버전의 전체 산출물은 **git history**에 영원히 보존되어 있으니 필요 시 `git show <commit>:frontend/docs/V*/...` 또는 `git log -- frontend/docs/V*` 로 복원 가능합니다.

자세한 페이지 카탈로그·API 명세는 항상 **현재 버전**의 docs(`page_layout_outline.md`, `metric_definitions.md`, `architecture/*`)를 단일 진실 소스로 사용합니다.

---

## V2 (2026-05~, **현재 활성**)

**핵심 결정**:
- **4-role IA** — `field_manager` / `ops_manager` / `super_admin` / `ai_monitor` (`role_based_ia.md`)
- **22 페이지 카탈로그** (00 Auth – 11 Company Management). 현장/운영/시스템 화면 모두 포함
- **B2B 계정 구조** — 공개 회원가입 없음. Super Admin 또는 Ops Manager가 계정 발급
- **6단계 stockStatus** + **4단계 validityStatus** enum 정착 (`metric_definitions.md`)
- **Section 단위** (slot/shelf 폐기) — 화면 최소 단위
- **4-layer 아키텍처** — `mocks/` → `api/` → `store/` → `components/` (Vanilla JS + ESM + Vite + Bootstrap)
- **3개 도메인 backend 회신 정착** (2026-05-11) — Account / Alerts / Inventory (ADR-018·019)

**활성 docs**: `page_layout_outline.md`, `page_feature_outline.md`, `page_data_requirements.md`, `metric_definitions.md`, `role_based_ia.md`, `pending_design_decisions.md`, `architecture/`, `wireframes/`.

---

## V1 (2026-04, 보존만)

**범위**:
- **11장 와이어프레임** 기준 화면 명세 (Dashboard / SKU List·Detail / Zone Overview·Detail / Section Detail / Validity Tracking / Alert List·Settings / Operational Stats / AI Console)
- **단일 role / 단일 warehouse** 가정. B2B 계정 / 권한 분기 X
- 운영 결정값(임계값, 상태 enum 등) 미정착 — 외부 용어 비교 단계

**v2로 전환된 이유**:
- B2B 도입에 따른 4-role IA 필요
- 인증·권한·계정 관리(09 Account / 10 User Mgmt / 11 Company Mgmt) 신설
- 운영 결정값 단일 진실 소스 정착 (`metric_definitions.md`)
- 와이어프레임 화면 11장 → 카탈로그 22 페이지로 확장

**보존본 복원**:
```bash
git log -- frontend/docs/V1/                  # 마지막 commit hash 찾기
git show <hash>:frontend/docs/V1/page_feature_outline_v1.md
```

---

## V0 (2026-03, 보존만)

**범위**:
- 초기 요구사항 + 시스템 명세 (data_specification / technical_specification / implementation_snapshot)
- 화면 단위 명세 전 단계 — 시스템 아키텍처 / DB schema / 도메인 흐름 중심

**v1로 전환된 이유**:
- 화면 단위 명세 필요 (사용자 흐름 정의)
- 11장 와이어프레임 정착으로 페이지 단위 분리

**보존본 복원**: 위 V1과 동일 패턴 (`git show <hash>:frontend/docs/V0/data_specification.md` 등).

---

## 변경 이력

| 일자 | 내용 |
|---|---|
| 2026-05-12 | V0/V1 폴더 및 옛 wireframe 자산(`screens_wireframe/`, `AURA_wireframe_flow.pdf`, `aura_wireframe_overview_updated.docx`) git rm. 본 문서로 요약 대체 |
| 2026-05-22 | `progress/implementation_status.md` 폐기. Phase 1 placeholder ("미확인" 표) 가 stale 상태였고, 구현 상태는 `page_data_requirements_checklist.md` 가 F-ID 단위로 더 정확히 추적 중. git history 에 영구 보존 (`git show <hash>:frontend/docs/progress/implementation_status.md`) |
