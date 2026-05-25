"""스케줄러 알림 잡.

유통기한·재고 상태를 감지하여 alerts 컬렉션에 insert.
Socket.io emit은 changestream.watch_alerts가 처리하므로 본 모듈은 insert만 수행한다.

Redis로 이전 상태를 저장하여 상태 변화 시에만 알림을 발송한다.
"""
from __future__ import annotations

import logging
import uuid
from datetime import date, datetime, timezone
from typing import Any

import pytz
from fastapi import FastAPI

from app.core.config import settings
from app.repositories.inventory_repo import InventoryRepository

logger = logging.getLogger(__name__)


# ===== Redis 상태 헬퍼 =====

async def get_prev_status(redis: Any, key: str) -> str | None:
    val = await redis.get(key)
    if val is None:
        return None
    return val.decode() if isinstance(val, (bytes, bytearray)) else val


async def set_status(redis: Any, key: str, value: str) -> None:
    await redis.set(key, value)


# ===== 알림 라벨/심각도 매핑 (S14P31S302-496) =====
#
# alert insert 시 severity / title 을 함께 저장하여 응답 조회 시 denormalize 비용 제거.
# title 은 한국어 라벨. 다국어 필요 시 프론트에서 alert_type 키로 i18n 분기.

_ALERT_SEVERITY: dict[str, str] = {
    "expiry_warning":  "warning",
    "expiry_critical": "critical",
    "expired":         "critical",
    "stock_warning":   "warning",
    "stock_critical":  "critical",
    "out_of_stock":    "critical",
    "stock_overstock": "info",
    "fefo_violation":  "warning",
}

_ALERT_TITLE: dict[str, str] = {
    "expiry_warning":  "유통기한 주의",
    "expiry_critical": "유통기한 위험",
    "expired":         "유통기한 만료",
    "stock_warning":   "재고 주의",
    "stock_critical":  "재고 위험",
    "out_of_stock":    "재고 소진",
    "stock_overstock": "재고 초과",
    "fefo_violation":  "FEFO 위반",
}


def severity_for(alert_type: str) -> str:
    return _ALERT_SEVERITY.get(alert_type, "info")


def title_for(alert_type: str) -> str:
    return _ALERT_TITLE.get(alert_type, alert_type)


# ===== 분류 / 발송 조건 =====

def _classify_stock(qty: int, standard_qty: int | None) -> str:
    """capacity_rate 기반 6단계 분류.

    standard_qty가 0/None인 경우 절대 수량으로만 판단한다.

    2026-05-26 threshold 완화 (사용자 피드백 — 빡빡함):
      이전: critical<20% / warning<70% / watch<95% / normal<=105% / overstock>105%
      현재: critical<20% / warning<50% / watch<70% / normal<=130% / overstock>130%
      → 정상 범위 70~130% (이전 95~105% 좁았음). dashboard 관심 리스트 노이즈 감소.
      alert_settings 테이블 값은 참조용 (실제 분류는 본 함수의 하드코딩 — backend 재기동 시 반영).
    """
    if not standard_qty or standard_qty == 0:
        return "out_of_stock" if qty == 0 else "normal"
    if qty == 0:
        return "out_of_stock"
    rate = qty / standard_qty
    if rate < 0.20:
        return "critical"
    if rate < 0.50:
        return "warning"
    if rate < 0.70:
        return "watch"
    if rate <= 1.30:
        return "normal"
    return "overstock"


def _should_alert_expiry(prev: str | None, new: str) -> bool:
    """ADR-012 발송 조건.

      normal → expiry_warning  : Y
      normal → expiry_critical : Y
      expiry_warning → expiry_critical : Y
      any → expired            : Y
      회복                     : N
    """
    if prev == new:
        return False
    if new == "normal":
        return False
    if new == "expired":
        return True
    if new == "expiry_critical":
        return prev in (None, "normal", "expiry_warning")
    if new == "expiry_warning":
        return prev in (None, "normal")
    return False


def _should_alert_stock(prev: str | None, new: str) -> bool:
    """ADR-012 발송 조건 (2026-05-20 시연 정합 갱신).

      normal → watch           : Y  (시연: capacity=4 qty=3 알림 발생)
      watch → warning          : Y
      warning → critical       : Y
      critical → out_of_stock  : Y
      any → overstock          : Y
      회복                     : N (자동 close는 _should_close_alert 별도 처리)
    """
    if prev == new:
        return False
    if new == "normal":
        return False
    if new == "overstock":
        return True
    rank = {"normal": 0, "watch": 1, "warning": 2, "critical": 3, "out_of_stock": 4}
    return rank.get(new, 0) > rank.get(prev or "normal", 0)


def _should_close_alert(prev: str | None, new: str) -> bool:
    """회복 감지: 악화 상태(watch/warning/critical/out_of_stock/overstock)에서
    normal로 돌아오면 기존 pending alert를 자동 close.

    시연 흐름: qty=3 알림 → 보충 → qty=4 → 알림 사라짐.
    """
    if prev is None or prev == "normal":
        return False
    return new == "normal"


# ===== 유통기한 알림 =====

def _expiry_local_date(expiry_value: Any, tz: Any) -> date | None:
    """batch.expiry_date의 다양한 타입을 site timezone 기준 date로 정규화."""
    if expiry_value is None:
        return None
    if isinstance(expiry_value, datetime):
        if expiry_value.tzinfo is None:
            expiry_value = expiry_value.replace(tzinfo=timezone.utc)
        return expiry_value.astimezone(tz).date()
    if isinstance(expiry_value, date):
        return expiry_value
    if isinstance(expiry_value, str):
        try:
            dt = datetime.fromisoformat(expiry_value.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(tz).date()
        except ValueError:
            return None
    return None


async def check_expiry_alerts(app: FastAPI) -> None:
    """유통기한 임박/만료 감지.

    site별 timezone 기준 오늘을 기준으로 days_remaining 계산.
    SKU별 warning_days/critical_days가 NULL이면 alert_settings 기본값 사용.
    """
    mongo_client = getattr(app.state, "mongo_client", None)
    redis = getattr(app.state, "redis", None)
    session_factory = getattr(app.state, "mysql_session_factory", None)
    if mongo_client is None or redis is None or session_factory is None:
        logger.warning("check_expiry_alerts: 인프라 미연결 — 스킵")
        return

    db = mongo_client[settings.MONGODB_DATABASE]

    async with session_factory() as session:
        repo = InventoryRepository(db, session)
        sites = await repo.find_all_sites()

        for site in sites:
            site_id = site["site_id"]
            try:
                tz = pytz.timezone(site.get("timezone") or "UTC")
            except pytz.UnknownTimeZoneError:
                tz = pytz.UTC
            today_local = datetime.now(tz).date()

            settings_rows = await repo.find_alert_settings(site_id)
            threshold_map = {r["alert_type"]: r["threshold_value"] for r in settings_rows}
            default_warning = threshold_map.get("expiry_warning", 30)
            default_critical = threshold_map.get("expiry_critical", 7)

            batch_docs = await repo.find_all_batch_documents(site_id)
            sku_ids = list({d["sku_id"] for d in batch_docs if d.get("sku_id")})
            skus = await repo.find_skus_with_expiry_settings(site_id, sku_ids)
            sku_map = {s["sku_id"]: s for s in skus}
            # denormalize 용 — 알림 target 에 zone_name/section_name 포함시키기 위함
            sections = await repo.find_sections(site_id)
            section_map = {s["section_id"]: s for s in sections}

            for doc in batch_docs:
                sku_id = doc.get("sku_id")
                section_id = doc.get("section_id")
                zone_id = doc.get("zone_id")
                if not sku_id:
                    continue
                sku = sku_map.get(sku_id, {})
                warning_days = sku.get("warning_days") or default_warning
                critical_days = sku.get("critical_days") or default_critical

                for batch in doc.get("batches", []) or []:
                    batch_id = batch.get("batch_id")
                    expiry_local = _expiry_local_date(batch.get("expiry_date"), tz)
                    if not batch_id or expiry_local is None:
                        continue

                    days_remaining = (expiry_local - today_local).days

                    if days_remaining <= 0:
                        new_status = "expired"
                    elif days_remaining <= critical_days:
                        new_status = "expiry_critical"
                    elif days_remaining <= warning_days:
                        new_status = "expiry_warning"
                    else:
                        new_status = "normal"

                    redis_key = f"expiry_status:{site_id}:{sku_id}:{batch_id}"
                    prev = await get_prev_status(redis, redis_key)

                    if _should_alert_expiry(prev, new_status):
                        message = (
                            "유통기한 만료"
                            if new_status == "expired"
                            else f"유통기한 {days_remaining}일 남음"
                        )
                        sec_info = section_map.get(section_id, {}) or {}
                        alert_doc = {
                            "alert_id": f"alert_{uuid.uuid4().hex[:12]}",
                            "site_id": site_id,
                            "alert_type": new_status,
                            "severity": severity_for(new_status),
                            "title": title_for(new_status),
                            "status": "pending",
                            "target": {
                                "sku_id": sku_id,
                                "display_name": sku.get("sku_name"),
                                "section_id": section_id,
                                "section_name": sec_info.get("section_name"),
                                "zone_id": zone_id,
                                "zone_name": sec_info.get("zone_name"),
                                "batch_id": batch_id,
                                "expiry_date": expiry_local.isoformat(),
                                "days_remaining": days_remaining,
                            },
                            "message": message,
                            "created_at": datetime.now(timezone.utc),
                        }
                        await db.alerts.insert_one(alert_doc)

                    await set_status(redis, redis_key, new_status)


# ===== 재고 알림 =====

async def check_stock_alerts(app: FastAPI) -> None:
    """재고 부족·소진·과다 감지.

    각 batches 도큐먼트의 total_qty와 capacity_settings.standard_qty를 비교하여
    capacity_rate 6단계로 분류.
    """
    mongo_client = getattr(app.state, "mongo_client", None)
    redis = getattr(app.state, "redis", None)
    session_factory = getattr(app.state, "mysql_session_factory", None)
    if mongo_client is None or redis is None or session_factory is None:
        logger.warning("check_stock_alerts: 인프라 미연결 — 스킵")
        return

    db = mongo_client[settings.MONGODB_DATABASE]

    alert_type_map = {
        "watch": "stock_warning",        # 2026-05-20 시연 정합: watch도 알림 발생
        "warning": "stock_warning",
        "critical": "stock_critical",
        "out_of_stock": "out_of_stock",
        "overstock": "stock_overstock",
    }

    async with session_factory() as session:
        repo = InventoryRepository(db, session)
        sites = await repo.find_all_sites()

        for site in sites:
            site_id = site["site_id"]

            cap_rows = await repo.find_capacity_settings(site_id)
            cap_map = {(r["sku_id"], r.get("section_id")): r["standard_qty"] for r in cap_rows}

            batch_docs = await repo.find_all_batch_documents(site_id)
            sku_ids = list({d["sku_id"] for d in batch_docs if d.get("sku_id")})
            skus = await repo.find_skus_by_ids(sku_ids)
            sku_map = {s["sku_id"]: s for s in skus}
            sections = await repo.find_sections(site_id)
            section_map = {s["section_id"]: s for s in sections}

            for doc in batch_docs:
                sku_id = doc.get("sku_id")
                section_id = doc.get("section_id")
                zone_id = doc.get("zone_id")
                if not sku_id or not section_id:
                    continue
                qty = int(doc.get("total_qty", 0) or 0)
                standard_qty = cap_map.get((sku_id, section_id)) or cap_map.get((sku_id, None))

                new_status = _classify_stock(qty, standard_qty)

                redis_key = f"stock_status:{site_id}:{sku_id}:{section_id}"
                prev = await get_prev_status(redis, redis_key)

                # 회복 시 기존 pending alert 자동 close (시연: 보충 후 알림 사라짐)
                if _should_close_alert(prev, new_status):
                    closed_at = datetime.now(timezone.utc)
                    closed_result = await db.alerts.update_many(
                        {
                            "site_id": site_id,
                            "target.sku_id": sku_id,
                            "target.section_id": section_id,
                            "alert_type": {"$in": list(set(alert_type_map.values()))},
                            "status": "pending",
                        },
                        {"$set": {"status": "completed", "completed_at": closed_at}},
                    )
                    if closed_result.modified_count:
                        logger.info(
                            "stock alert auto-close site=%s sku=%s section=%s prev=%s new=%s count=%d",
                            site_id, sku_id, section_id, prev, new_status,
                            closed_result.modified_count,
                        )

                if _should_alert_stock(prev, new_status):
                    capacity_rate = (qty / standard_qty) if standard_qty else 0.0
                    if new_status == "out_of_stock":
                        message = "재고 소진"
                    elif new_status == "overstock":
                        message = f"재고 과다 (현재 {qty}/{standard_qty})"
                    else:
                        message = f"재고 부족 (현재 {qty}/{standard_qty})"
                    alert_type = alert_type_map[new_status]
                    sku = sku_map.get(sku_id, {})
                    sec_info = section_map.get(section_id, {}) or {}
                    alert_doc = {
                        "alert_id": f"alert_{uuid.uuid4().hex[:12]}",
                        "site_id": site_id,
                        "alert_type": alert_type,
                        "severity": severity_for(alert_type),
                        "title": title_for(alert_type),
                        "status": "pending",
                        "target": {
                            "sku_id": sku_id,
                            "display_name": sku.get("sku_name"),
                            "section_id": section_id,
                            "section_name": sec_info.get("section_name"),
                            "zone_id": zone_id,
                            "zone_name": sec_info.get("zone_name"),
                            "current_qty": qty,
                            "standard_qty": standard_qty,
                            "capacity_rate": round(capacity_rate, 4),
                        },
                        "message": message,
                        "created_at": datetime.now(timezone.utc),
                    }
                    await db.alerts.insert_one(alert_doc)

                await set_status(redis, redis_key, new_status)
