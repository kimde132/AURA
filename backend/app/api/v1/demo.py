"""POST /api/v1/demo/* — sim 페이지 baseline reset.

기존 exec/demo/v3-setup-local.ps1 (외부 스크립트) 를 단일 HTTP 호출로 대체.
sim 의 "초기 상태" 버튼이 본 endpoint 를 호출 → 사용자가 ps1 수동 실행 안 해도 됨.

동작:
  1. MySQL skus + capacity_settings UPSERT (s-1 타이레놀, s-2 판콜에이) + sections 좌표
  2. Mongo batches UPSERT (s-1 total_qty=6, s-2 total_qty=5)
  3. Mongo alerts pending → completed (해당 SKU 만)
  4. Redis stock_status / expiry_status 키 삭제 (해당 SKU 만)
  5. DCA /debug/sss-mock/reset 호출

전제: 로컬 dev 환경 (mongo + mysql + redis + DCA up). EC2 운영에선 사용 X.
"""
from __future__ import annotations

import logging
from datetime import date, timedelta

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.deps import get_mongo_db, get_mysql_session, get_redis

log = logging.getLogger(__name__)
router = APIRouter(prefix="/demo", tags=["demo"])

# v3 narrative 고정값 — exec/demo/v3-setup-local.ps1 과 정합.
_SITE_ID = "site-001"
_ADMIN_USER = "user-001"

_SKU_1 = "20763000001136"   # 타이레놀 (barcode = sku_id, 운영 데이터 형식 정합)
_BARCODE_1 = "20763000001136"
_SECTION_1 = 1
_TOTAL_1 = 6

_SKU_2 = "20753000091136"   # 판콜에이
_BARCODE_2 = "20753000091136"
_SECTION_2 = 2
_TOTAL_2 = 5

_STANDARD_QTY = 6


@router.post("/v3-baseline", status_code=status.HTTP_200_OK)
async def v3_baseline_reset(
    request: Request,
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    redis: Redis = Depends(get_redis),
    session: AsyncSession = Depends(get_mysql_session),
) -> dict:
    """v3 narrative baseline reset — 한 클릭으로 sim 시연 준비 상태."""
    result: dict[str, object] = {}

    # ── 1. MySQL: skus + capacity_settings + sections 좌표 ──────────────
    await session.execute(
        text("""
            INSERT IGNORE INTO skus
              (sku_id, site_id, sku_code, sku_name, sku_name_en, category, unit,
               barcode, safety_stock, is_active, is_temp)
            VALUES
              (:sku1, :site, 'TYL-500', '타이레놀 500mg', 'Tylenol 500mg', NULL, NULL,
               :bc1, 0, 1, 0),
              (:sku2, :site, 'PAN-A',   '판콜에이',       'Pankol-A',      NULL, NULL,
               :bc2, 0, 1, 0)
        """),
        {"sku1": _SKU_1, "sku2": _SKU_2, "site": _SITE_ID,
         "bc1": _BARCODE_1, "bc2": _BARCODE_2},
    )
    await session.execute(
        text("""
            INSERT INTO capacity_settings
              (site_id, sku_id, section_id, standard_qty, updated_by, created_at, updated_at)
            VALUES
              (:site, :sku1, :sec1, :std, :u, NOW(), NOW()),
              (:site, :sku2, :sec2, :std, :u, NOW(), NOW())
            ON DUPLICATE KEY UPDATE
              standard_qty = VALUES(standard_qty),
              updated_at   = NOW()
        """),
        {"site": _SITE_ID, "sku1": _SKU_1, "sku2": _SKU_2,
         "sec1": _SECTION_1, "sec2": _SECTION_2, "std": _STANDARD_QTY, "u": _ADMIN_USER},
    )
    await session.execute(
        text("""
            UPDATE sections SET x_mm = 100.0, y_mm = 200.0
             WHERE section_id = :sid AND (x_mm IS NULL OR y_mm IS NULL)
        """),
        {"sid": _SECTION_1},
    )
    await session.execute(
        text("""
            UPDATE sections SET x_mm = 300.0, y_mm = 200.0
             WHERE section_id = :sid AND (x_mm IS NULL OR y_mm IS NULL)
        """),
        {"sid": _SECTION_2},
    )
    await session.commit()
    result["mysql"] = "ok"

    # ── 2. Mongo batches UPSERT (s-1 6/6, s-2 5/6) ──────────────────────
    today = date.today().isoformat()
    expiry = (date.today() + timedelta(days=180)).isoformat()
    for sku, sec, qty in [(_SKU_1, _SECTION_1, _TOTAL_1), (_SKU_2, _SECTION_2, _TOTAL_2)]:
        await db.batches.update_one(
            {"site_id": _SITE_ID, "sku_id": sku},
            {"$set": {
                "site_id":         _SITE_ID,
                "zone_id":         "zone-A",
                "section_id":      sec,
                "sku_id":          sku,
                "total_qty":       qty,
                "fefo_status":     "compliant",
                "last_updated_at": today,
                "batches": [{
                    "batch_id":      f"batch-v3-{sku}",
                    "expiry_date":   expiry,
                    "qty":           qty,
                    "registered_at": today,
                    "source":        f"demo-v3-{sec}-baseline",
                }],
            }},
            upsert=True,
        )
    result["mongo_batches"] = "ok"

    # ── 3. Mongo alerts pending → completed (전체 sweep) ────────────────
    # ps1 과 동일하게 전체 pending alerts close — sim 시연 시작 시 dashboard 가 클린.
    # 좁게 (v3 SKU 만) 하면 다른 SKU 의 pending 이 batch update 시 inventory_update socket
    # → frontend refetch 트리거로 갑자기 노출됨 (이전엔 페이지 로드 시 fetch 안 돼서 숨어있었음).
    # sim 은 dev-only 컨텍스트라 운영 알림 손실 우려 없음.
    closed = await db.alerts.update_many(
        {"status": "pending"},
        {"$set": {"status": "completed", "completed_at": today}},
    )
    result["alerts_closed"] = closed.modified_count

    # ── 4. Redis dedup 키 삭제 (전체 sweep) ──────────────────────────────
    # 같은 이유로 broad sweep — stock_status / expiry_status 전체.
    deleted = 0
    for pattern in ("stock_status:*", "expiry_status:*"):
        async for key in redis.scan_iter(match=pattern):
            await redis.delete(key)
            deleted += 1
    result["redis_keys_deleted"] = deleted

    # ── 5. DCA mock cycle reset (best effort — DCA down 시 무시) ────────
    try:
        async with httpx.AsyncClient(timeout=settings.DCA_TIMEOUT) as client:
            r = await client.post(f"{settings.DCA_URL}/debug/sss-mock/reset")
            r.raise_for_status()
            result["dca_mock_reset"] = "ok"
    except Exception as e:
        log.warning("DCA mock reset 실패 (best effort): %s", e)
        result["dca_mock_reset"] = f"skipped ({type(e).__name__})"

    log.info("[demo/v3-baseline] reset done: %s", result)
    return result
