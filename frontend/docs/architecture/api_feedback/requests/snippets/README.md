# Paste-ready 스크립트 모음 — 07 Operational Stats AI 원인분석 endpoint

> 본 폴더는 [`backend_analytics_report_implementation.md`](../backend_analytics_report_implementation.md) 의
> **그대로 `cp` 가능한 standalone 스크립트** 들입니다.
> Frontend 측이 backend 담당자 부담 최소화를 위해 작성. backend 컨벤션에 맞춰 자유 조정 가능.

## 파일 목록

| 파일 | 백엔드 대응 위치 | 동작 |
|---|---|---|
| [`analytics_report.py`](analytics_report.py) | `backend/app/models/analytics_report.py` | **신규** — `cp` 그대로 |
| [`llm_report.py`](llm_report.py) | `backend/app/services/llm_report.py` | **신규** — `cp` 그대로 |
| [`analytics_handler_addition.py`](analytics_handler_addition.py) | `backend/app/api/v1/analytics.py` | **기존 파일 패치** — 파일 상단 imports 보강 + 파일 맨 아래 handler append (본 스니펫 안에 STEP 1·2 로 안내됨) |

## 백엔드 담당자 진행 순서 (한눈)

1. `requirements.txt` 에 `openai>=1.0` 추가 → `pip install -r requirements.txt`
2. `cp` 두 신규 파일:
   ```bash
   cp snippets/analytics_report.py  backend/app/models/analytics_report.py
   cp snippets/llm_report.py        backend/app/services/llm_report.py
   ```
3. `analytics_handler_addition.py` 열어 **STEP 1** (imports 보강) + **STEP 2** (handler append) 를 기존 `backend/app/api/v1/analytics.py` 에 머지
4. `.env` 추가:
   ```
   LLM_PROVIDER=openai
   LLM_MODEL=gpt-4o-mini
   LLM_API_KEY=...                  # 별도 보안 채널로 전달분
   LLM_TIMEOUT_SECONDS=25
   LLM_MAX_OUTPUT_TOKENS=1200
   ```
5. curl 검증 1회 — [implementation 문서 §6](../backend_analytics_report_implementation.md) 참고

총 작업 시간 **반나절 이내**, 신규 DB·쿼리·모델 **0**.

## 자유 조정 가능

본 스크립트는 frontend 측 출발안이라, backend 컨벤션·스타일에 맞춰 자유롭게 수정해 주세요:

- 파일 위치·이름
- Pydantic `ConfigDict` vs `class Config`
- 에러 매핑 status code (502 vs 503 등)
- Singleton client → DI container 패턴으로 전환
- Logging 방식
- `require_role("ops_manager")` 가드 추가 (현 스니펫은 `get_current_user` 만 사용)

## 출처

- 요청 문서: [`../backend_analytics_report_request.md`](../backend_analytics_report_request.md)
- 구현 가이드: [`../backend_analytics_report_implementation.md`](../backend_analytics_report_implementation.md)
- 작성: 2026-05-25 (frontend 측 BK 협조)
