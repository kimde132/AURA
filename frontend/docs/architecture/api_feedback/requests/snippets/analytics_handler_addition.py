"""07 Operational Stats — AI 원인분석 handler 추가분.

────────────────────────────────────────────────────────────────
📂 paste 위치: backend/app/api/v1/analytics.py 에 **추가**
   (전체 파일 교체 ❌. 기존 파일의 (1) imports 보강 + (2) 파일 맨 아래 handler append)
────────────────────────────────────────────────────────────────

본 파일은 *실제 import 해서 동작시키는 모듈이 아닙니다.* 백엔드 담당자가 보고
기존 analytics.py 에 어떻게 두 곳을 손대야 할지 안내하는 *snippet 모음* 입니다.
"""

# ════════════════════════════════════════════════════════════════
# STEP 1 — 기존 imports 보강
#
# analytics.py 상단의 기존 import 들을 아래 표시된 ←← 라인으로 교체/추가.
# ════════════════════════════════════════════════════════════════

# 기존:
#     from datetime import date, datetime
#     from fastapi import APIRouter, Depends, Query
#     ...
#     from app.models.common import SuccessResponse
#     ...
#     from app.services.analytics_service import AnalyticsService
#
# 수정 후:
from datetime import date, datetime, timezone           # ←← timezone 추가
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query   # ←← HTTPException 추가
from motor.motor_asyncio import AsyncIOMotorDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, get_mongo_db, get_mysql_session
from app.models.analytics import (                       # (기존 그대로)
    AnalyticsEventsResponse,
    ConsumptionResponse,
    KpiResponse,
    OutboundFrequencyResponse,
    StatsResponse,
    ZoneAccessResponse,
)
from app.models.analytics_report import ReportRequest, ReportResponse   # ←← 신규
from app.models.common import SuccessResponse
from app.repositories.analytics_repo import AnalyticsRepository
from app.repositories.inventory_repo import InventoryRepository
from app.repositories.monitoring_repo import MonitoringRepository
from app.services.analytics_service import AnalyticsService
from app.services.llm_report import generate_narrative   # ←← 신규


# ════════════════════════════════════════════════════════════════
# STEP 2 — 파일 맨 아래에 다음 handler 를 append
#
# 기존 라우터(@router.get("/kpi", ...)) 아래에 그대로 붙이면 됨.
# 라우터 mount 는 app/api/v1/router.py 가 이미 /analytics prefix 로 잡고 있어
# 추가 작업 없이 POST /api/v1/analytics/report 로 라우팅됨.
# ════════════════════════════════════════════════════════════════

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
