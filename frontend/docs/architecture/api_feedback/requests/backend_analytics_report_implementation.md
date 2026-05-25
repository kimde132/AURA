# Backend 구현 paste-ready — 07 Operational Stats AI 원인분석 endpoint

> **부담 없는 요청 문서.** 본 문서 = [`backend_analytics_report_request.md`](backend_analytics_report_request.md) 의 **코드 paste 보조본**입니다.
> 백엔드 담당자가 **그대로 복사 → 4개 파일 paste/edit → env 추가 → curl 1회** 로 ship 가능하도록 정리.
> 작성: Frontend (BK 측) · 2026-05-25 · 본 문서는 frontend 측이 작성한 *제안 스니펫* 이며, backend 컨벤션·스타일에 맞게 자유롭게 조정해 주세요.

---

## 0. 결정 사항 (BK 측 확정)

| 항목 | 값 |
|---|---|
| Provider | **OpenAI** |
| Model | **`gpt-4o-mini`** (env `LLM_MODEL` 로 swap 자유) |
| SDK | `openai>=1.0` (Python, `AsyncOpenAI`) |
| API 키 | 별도 보안 채널로 전달 (본 문서·repo·이메일 ❌) |

---

## 1. `requirements.txt` 추가 (1줄)

```
# LLM (07 Operational Stats AI 원인분석)
openai>=1.0
```

(기존 `boto3>=1.35` 아래쯤에 추가 권장. 위치는 backend 컨벤션 자유.)

---

## 2. `app/models/analytics_report.py` 신규 — Pydantic 스키마

```python
"""07 Operational Stats — AI 원인분석 리포트 (LLM 호출 endpoint) 스키마.

backend_analytics_report_request.md §3 정합.
숫자·예측은 FE 가 결정형으로 산출해서 보냄. LLM 은 그 위에 *자연어 해설* 만 작성.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Period(BaseModel):
    """기간 (YYYY-MM-DD)."""

    from_: str = Field(alias="from")
    to: str

    model_config = ConfigDict(populate_by_name=True)


class KPI(BaseModel):
    inbound_total: int
    outbound_total: int
    shortage_count: int
    fefo_violations: int
    vs_prev_inbound_pct: float | None = None
    vs_prev_outbound_pct: float | None = None


class ShortageItem(BaseModel):
    sku_id: str
    display_name: str
    current_qty: int
    standard_qty: int
    shortage_qty: int
    status: str


class FefoViolation(BaseModel):
    sku_id: str
    display_name: str
    violation_type: str
    zone_id: str


class ZoneFlow(BaseModel):
    zone_id: str
    inbound: int
    outbound: int


class Summary(BaseModel):
    kpi: KPI
    shortage_top: list[ShortageItem] = Field(default_factory=list)
    fefo_violations: list[FefoViolation] = Field(default_factory=list)
    zone_flow: list[ZoneFlow] = Field(default_factory=list)


class ForecastItem(BaseModel):
    sku_id: str
    display_name: str
    current_qty: float
    daily_consumption: float
    days_to_stockout: float
    r_squared: float | None = None


class ReportRequest(BaseModel):
    lang: Literal["ko", "en"] = "ko"
    period: Period
    summary: Summary
    forecast: list[ForecastItem] = Field(default_factory=list)


class ReportResponse(BaseModel):
    narrative: str
    model: str
    generated_at: datetime
    input_tokens: int | None = None
    output_tokens: int | None = None
```

---

## 3. `app/services/llm_report.py` 신규 — OpenAI 호출 서비스

> provider 종속 코드를 본 모듈에만 격리. 다른 provider 로 swap 시 본 파일만 수정.

```python
"""LLM 호출 — 07 Operational Stats 의 AI 원인분석 단락 생성.

provider 종속 코드를 본 모듈 안에 격리. 다른 provider 로 swap 시 본 파일만 수정.
현재 구현: OpenAI Python SDK (>=1.0) AsyncOpenAI · chat.completions.

backend_analytics_report_request.md §3.5 (프롬프트) · §4.7 (handler 의사코드) 정합.
"""
from __future__ import annotations

import os
from typing import Any

from openai import AsyncOpenAI

from app.models.analytics_report import ReportRequest


# ─── System prompts (lang 별, 문서 §3.5 그대로) ─────────────
_SYSTEM_PROMPT_KO = """당신은 물류 창고 운영 데이터 분석가입니다. 운영 매니저가 5분 안에 읽고 의사결정에 활용할 수 있는, 3~6개 단락의 한국어 원인 분석 보고를 작성하세요.

[지켜야 할 규칙]
1. 입력 JSON 의 수치만 인용하세요. 새 숫자를 만들지 마세요.
2. 부족(shortage_top), FEFO 위반(fefo_violations), Zone 간 입출고 편차(zone_flow), 부족 예측(forecast) 결과의 원인을 추정 가능한 범위에서 서술하세요.
3. 단정 금지. 추측·해석에는 "가능성 있음", "추정", "보입니다" 같은 헷지를 명시하세요.
4. 형식: 일반 문단만. 불릿/표/마크다운 헤더 사용 금지.
5. SKU 식별은 display_name 으로 (sku_id 가 본문에 노출되지 않도록).
6. 사후 조치 제안을 1단락 포함하세요 (재고 보충·FEFO 점검·Zone 재배치 등).
7. 출력은 본문만 — "다음은 보고입니다" 같은 메타 문장 금지."""

_SYSTEM_PROMPT_EN = """You are a logistics warehouse operations data analyst. Write a 3-6 paragraph English cause analysis report that an operations manager can read in 5 minutes and use for decisions.

[Rules]
1. Cite only the numbers in the input JSON. Do not invent new numbers.
2. Discuss the likely causes of shortages (shortage_top), FEFO violations (fefo_violations), Zone inbound/outbound imbalances (zone_flow), and stockout forecasts (forecast).
3. Use hedging language ("likely", "possibly", "appears to") for any inference. No definitive claims.
4. Format: plain paragraphs only. No bullets, tables, or markdown headers.
5. Refer to SKUs by display_name (never expose sku_id in the body).
6. Include one paragraph of follow-up recommendations (replenishment, FEFO check, zone rebalancing, etc.).
7. Output the report body only — no meta sentences like "Here is the report"."""


# ─── Lazy singleton client ───────────────────────────────────
_client: AsyncOpenAI | None = None


def _get_client() -> AsyncOpenAI:
    """프로세스 단일 AsyncOpenAI 인스턴스. 첫 호출 시 env 로드.
    `LLM_API_KEY` 미설정 시 RuntimeError (handler 에서 500 매핑).
    """
    global _client
    if _client is None:
        api_key = os.getenv("LLM_API_KEY")
        if not api_key:
            raise RuntimeError("LLM_API_KEY env not set")
        _client = AsyncOpenAI(api_key=api_key)
    return _client


async def generate_narrative(
    payload: ReportRequest,
) -> tuple[str, str, dict[str, Any]]:
    """LLM 호출 → (narrative, model_id, usage) 반환.

    - narrative: 본문 3~6 단락 자연어.
    - model_id: provider 가 실제 처리한 모델 식별자 (예: 'gpt-4o-mini-2024-07-18').
    - usage: {'input_tokens': int, 'output_tokens': int} (provider 미응답 시 빈 dict).

    예외:
        - openai.APITimeoutError → handler 가 504 로 매핑
        - 그 외 openai.* → handler 가 502 로 매핑
        - RuntimeError (env 미설정) → handler 가 500 으로 매핑
    """
    model = os.getenv("LLM_MODEL", "gpt-4o-mini")
    max_tokens = int(os.getenv("LLM_MAX_OUTPUT_TOKENS", "1200"))
    timeout = float(os.getenv("LLM_TIMEOUT_SECONDS", "25"))

    system_prompt = _SYSTEM_PROMPT_KO if payload.lang == "ko" else _SYSTEM_PROMPT_EN
    user_message = payload.model_dump_json(by_alias=True)

    client = _get_client()
    response = await client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        max_tokens=max_tokens,
        temperature=0.3,
        timeout=timeout,
    )

    narrative = (response.choices[0].message.content or "").strip()
    model_id = response.model

    usage: dict[str, Any] = {}
    if response.usage:
        usage["input_tokens"] = response.usage.prompt_tokens
        usage["output_tokens"] = response.usage.completion_tokens

    return narrative, model_id, usage
```

---

## 4. `app/api/v1/analytics.py` 수정 — handler 추가

### 4.1 imports 보강 (파일 상단)

기존:
```python
from datetime import date, datetime
from typing import Literal

from fastapi import APIRouter, Depends, Query
...
from app.services.analytics_service import AnalyticsService
```

수정 후:
```python
from datetime import date, datetime, timezone               # ← timezone 추가
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query   # ← HTTPException 추가
...
from app.models.analytics_report import ReportRequest, ReportResponse   # ← 신규 import
from app.models.common import SuccessResponse
...
from app.services.analytics_service import AnalyticsService
from app.services.llm_report import generate_narrative      # ← 신규 import
```

### 4.2 handler 추가 (파일 맨 아래에 append)

```python
# ─── AI 원인분석 (LLM) ─────────────────────────────────────────────────────
# backend_analytics_report_request.md §4.7 정합. 입력은 FE 가 가공해 보냄
# (신규 DB·쿼리 0). LLM 은 자연어 단락만 생성 — 숫자는 손대지 않음.
@router.post("/report", response_model=SuccessResponse[ReportResponse])
async def generate_report(
    payload: ReportRequest,
    user: dict = Depends(get_current_user),
):
    """AI 원인분석 단락 생성 — LLM 호출.

    입력: FE 가 가공한 KPI / 부족 / FEFO / Zone / 예측 요약 (ReportRequest).
    출력: 3~6 단락 자연어 + 모델 ID + token 사용량 (ReportResponse).

    에러 매핑 (request 문서 §3 Error 표):
        - 504: LLM 타임아웃
        - 502: LLM 업스트림 오류
        - 500: env 미설정 등 내부 오류
    """
    try:
        narrative, model_id, usage = await generate_narrative(payload)
    except TimeoutError:
        raise HTTPException(status_code=504, detail="llm timeout")
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:  # noqa: BLE001 — provider-agnostic upstream catch
        raise HTTPException(status_code=502, detail=f"llm upstream: {e}")

    return SuccessResponse(
        data=ReportResponse(
            narrative=narrative,
            model=model_id,
            generated_at=datetime.now(timezone.utc),
            input_tokens=usage.get("input_tokens"),
            output_tokens=usage.get("output_tokens"),
        )
    )
```

### 4.3 라우터 mount — 확인만 (수정 없음)

기존 [`app/api/v1/router.py`](../../../../backend/app/api/v1/router.py) 에 이미 `analytics.router` 가 `/analytics` 프리픽스로 mount 돼 있어 **추가 작업 없이** `POST /api/v1/analytics/report` 즉시 라우팅됩니다. 확인만 부탁드립니다.

---

## 5. `.env` 추가 (`/home/ubuntu/app/.env` 또는 동등 위치)

```
LLM_PROVIDER=openai
LLM_MODEL=gpt-4o-mini
LLM_API_KEY=...                          # 별도 보안 채널로 전달
LLM_TIMEOUT_SECONDS=25
LLM_MAX_OUTPUT_TOKENS=1200
```

(선택 추가)
```
LLM_REPORT_RATE_LIMIT_PER_HOUR=30        # rate limit 적용 시
```

---

## 6. curl 검증 (1회)

```bash
TOKEN=<ops_manager JWT>
curl -X POST https://<host>/api/v1/analytics/report \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "lang": "ko",
    "period": { "from": "2026-05-01", "to": "2026-05-20" },
    "summary": {
      "kpi": { "inbound_total": 1240, "outbound_total": 980, "shortage_count": 7, "fefo_violations": 2 },
      "shortage_top": [{ "sku_id":"sku-001","display_name":"Amoxicillin 250mg","current_qty":12,"standard_qty":40,"shortage_qty":28,"status":"critical" }],
      "fefo_violations": [],
      "zone_flow": [{ "zone_id":"zone-A","inbound":420,"outbound":380 }]
    },
    "forecast": [{ "sku_id":"sku-001","display_name":"Amoxicillin 250mg","current_qty":12,"daily_consumption":1.4,"days_to_stockout":8.5,"r_squared":0.82 }]
  }'
```

**기대**: `200` + `data.narrative` 에 3~6단락 한국어 (부족·FEFO·Zone·예측 원인 추정 + 후속 조치 1단락).

---

## 7. 체크리스트 (한눈 진행 순서)

- [ ] `requirements.txt` 에 `openai>=1.0` 추가 → `pip install -r requirements.txt`
- [ ] `app/models/analytics_report.py` 신규 (§2)
- [ ] `app/services/llm_report.py` 신규 (§3)
- [ ] `app/api/v1/analytics.py` imports 보강 + handler append (§4)
- [ ] `.env` 5개 키 추가 (§5) — `LLM_API_KEY` 는 별도 채널 전달분
- [ ] curl 1회 검증 (§6) — 200 + 한국어 narrative
- [ ] (권장) Redis 캐시·rate limit 적용 — request 문서 [§4.4·§4.5](backend_analytics_report_request.md#L242) 참고
- [ ] (권장) 호출당 1줄 로그 — request 문서 [§4.6](backend_analytics_report_request.md#L253) 참고

**총 추정 작업량**: **반나절~하루** (cache/rate limit 미적용 시 더 짧음). 신규 DB·쿼리·모델 0.

---

## 8. 본 스니펫의 한계 / 자유 조정 권장 지점

본 코드는 frontend 측에서 제안한 출발안입니다. backend 컨벤션에 맞춰 자유 조정해 주세요:

| 항목 | 자유 조정 OK |
|---|---|
| 파일 위치·이름 | backend 컨벤션 우선 |
| Pydantic 스타일 (`ConfigDict` vs `class Config`) | backend 사용 중인 버전 정합 |
| 에러 매핑 (`502` vs `503`) | backend 일관성 우선 |
| Singleton client 패턴 | backend DI 컨벤션 있으면 그쪽 |
| Logging / 관측 코드 | backend 표준 logger 사용 |
| `require_role("ops_manager")` 가드 | request 문서 §4.7 권장 — 본 스니펫은 기존 `get_current_user` 만 사용 (필요 시 추가) |

---

## 9. 출처

- 원본 요청 문서: [`backend_analytics_report_request.md`](backend_analytics_report_request.md) (BK 2026-05-20)
- 본 paste-ready 스니펫: 2026-05-25 frontend 측 작성 — backend 부담 최소화 목적
- OpenAI Python SDK: <https://github.com/openai/openai-python>
- OpenAI 모델 목록 (Deprecated 제외): <https://developers.openai.com/api/docs/models/all>
