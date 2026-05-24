# AI Documentation Archive

이 폴더는 최신 AI 인수인계 문서로 대체되었거나, 현재 코드 기준과 일부 차이가 있는 과거 문서를 보관하는 공간입니다.

archive 문서는 바로 삭제하지 않고 히스토리 참고용으로 유지합니다. 운영 실행, 신규 개발자 온보딩, 평가/실험 기준은 상위 `docs/00_AI_README.md` 및 `docs/01_*` ~ `docs/09_*` 문서를 우선 기준으로 봅니다.

## Archived Documents

### 단일 문서

| 문서 | archive 사유 | 최신 대체 문서 |
| --- | --- | --- |
| `AI_EXECUTION_GUIDE.md` | 실행/설치/평가/트러블슈팅 내용이 최신 문서들에 분산 흡수됨 | `../01_quick_start.md`, `../03_command_guide.md`, `../05_troubleshooting.md`, `../06_calibration_guide.md`, `../07_evaluation_guide.md` |
| `section_candidate_score_guide_ver1(2026.04.29).md` | candidate section 점수 계산 설명이 최신 pipeline 문서에 흡수됨. 일부 threshold/후보 개수 설명은 현재 코드와 다를 수 있음 | `../02_ai_pipeline.md` |
| `VLM을 사용한 후보섹션 추출.md` | VLM 후보 생성/merge 설계가 최신 pipeline/evaluation/logging 문서에 흡수됨. 일부 runtime 경로와 frame sampling 설명은 현재 코드와 다를 수 있음 | `../02_ai_pipeline.md`, `../04_logging_and_outputs.md`, `../07_evaluation_guide.md` |
| `AI 코드 구조 설명서_ver3(2026.05.01).md` | 전체 구조 설명은 최신 README/pipeline 문서에 흡수됨. legacy/미사용 모듈 판단은 참고 가치가 있으나 일부 내용은 현재 코드와 다를 수 있음 | `../00_AI_README.md`, `../02_ai_pipeline.md` |

### 폴더 (2026-05-22 통폐합)

| 폴더 | 원래 위치 | 내용 | 최신 대체 문서 |
| --- | --- | --- | --- |
| `code_legacy/` | `vision/docs/(구)코드 설명/` | AI 코드 구조 설명서 v1·v2 (04.23, 04.28) | `../00_AI_README.md`, `../02_ai_pipeline.md` |
| `devlog/` | `vision/docs/일기/` | 개발 일지 7편 (05.01 ~ 05.11) | (최신 상태는 코드·README 우선) |
| `initial_planning/` | `vision/docs/초기 기획 및 기초 문서/` | 초기 기획 자료 (시스템 개요, 이벤트 판정, 데이터 구조, 캘리브레이션 설계 등) v1 (04.21~04.22) | `../00_AI_README.md`, `../02_ai_pipeline.md`, `../06_calibration_guide.md` |

## 주의

- archive 문서를 최신 운영 기준으로 사용하지 않습니다.
- archive 문서에 있는 경로, threshold, metric 이름, 결과물 저장 위치는 현재 코드와 다를 수 있습니다.
- 최신 기준은 실제 코드와 `docs/00_AI_README.md` 및 `docs/01_*` ~ `docs/09_*` 문서를 우선 확인합니다.
