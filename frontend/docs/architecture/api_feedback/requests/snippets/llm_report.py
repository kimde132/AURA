"""LLM 호출 — 07 Operational Stats 의 AI 원인분석 단락 생성.

provider 종속 코드를 본 모듈 안에 격리. 다른 provider 로 swap 시 본 파일만 수정.
현재 구현: OpenAI Python SDK (>=1.0) AsyncOpenAI · chat.completions.

backend_analytics_report_request.md §3.5 (프롬프트) · §4.7 (handler 의사코드) 정합.

────────────────────────────────────────────────────────────────
📂 paste 위치: backend/app/services/llm_report.py
   (백엔드 담당자: `cp` 후 그대로 사용. import 경로는 본 파일 그대로 유효 —
    `from app.models.analytics_report import ReportRequest` 가 분석 파일과 짝)
────────────────────────────────────────────────────────────────
"""
from __future__ import annotations

import os
from typing import Any

from openai import AsyncOpenAI

from app.models.analytics_report import ReportRequest


# ─── System prompts (lang 별, request 문서 §3.5 그대로) ─────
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
