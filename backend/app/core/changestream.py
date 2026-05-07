"""MongoDB Change Stream 구독 → Socket.io emit.

구독 컬렉션:
  - inventory_events (insert) → "inventory_update" 이벤트
  - batches (insert/update/replace) → "inventory_update" 이벤트
  - alerts (insert) → "alert" 이벤트

sio는 순환 참조 방지를 위해 함수 인자로 전달받는다.
"""
import asyncio
import logging
from datetime import datetime
from typing import Any

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

logger = logging.getLogger(__name__)


def _serialize(doc: dict) -> dict:
    """ObjectId, datetime 등 JSON 직렬화 불가 타입을 변환."""
    result = {}
    for k, v in doc.items():
        if isinstance(v, ObjectId):
            result[k] = str(v)
        elif isinstance(v, datetime):
            result[k] = v.isoformat()
        elif isinstance(v, dict):
            result[k] = _serialize(v)
        elif isinstance(v, list):
            result[k] = [
                _serialize(i) if isinstance(i, dict)
                else str(i) if isinstance(i, ObjectId)
                else i.isoformat() if isinstance(i, datetime)
                else i
                for i in v
            ]
        else:
            result[k] = v
    return result


async def watch_inventory_events(db: AsyncIOMotorDatabase, sio: Any) -> None:
    """inventory_events insert 감시 → site room emit."""
    pipeline = [{"$match": {"operationType": "insert"}}]
    try:
        async with db.inventory_events.watch(pipeline) as stream:
            async for change in stream:
                doc = change.get("fullDocument", {})
                site_id = doc.get("site_id")
                if site_id:
                    await sio.emit(
                        "inventory_update",
                        {"type": "inventory_event", "data": _serialize(doc)},
                        room=f"site_{site_id}",
                    )
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        logger.error("inventory_events Change Stream 오류: %s", exc)


async def watch_batches(db: AsyncIOMotorDatabase, sio: Any) -> None:
    """batches insert/update/replace 감시 → site room emit."""
    pipeline = [{"$match": {"operationType": {"$in": ["insert", "update", "replace"]}}}]
    try:
        async with db.batches.watch(
            pipeline, full_document="updateLookup"
        ) as stream:
            async for change in stream:
                doc = change.get("fullDocument") or {}
                site_id = doc.get("site_id")
                if site_id:
                    await sio.emit(
                        "inventory_update",
                        {"type": "batches", "data": _serialize(doc)},
                        room=f"site_{site_id}",
                    )
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        logger.error("batches Change Stream 오류: %s", exc)


async def watch_alerts(db: AsyncIOMotorDatabase, sio: Any) -> None:
    """alerts insert 감시 → site room emit."""
    pipeline = [{"$match": {"operationType": "insert"}}]
    try:
        async with db.alerts.watch(pipeline) as stream:
            async for change in stream:
                doc = change.get("fullDocument", {})
                site_id = doc.get("site_id")
                if site_id:
                    await sio.emit(
                        "alert",
                        {"type": "alert", "data": _serialize(doc)},
                        room=f"site_{site_id}",
                    )
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        logger.error("alerts Change Stream 오류: %s", exc)


async def start_change_streams(
    db: AsyncIOMotorDatabase, sio: Any
) -> list[asyncio.Task]:
    """3개 Change Stream을 백그라운드 태스크로 실행."""
    tasks = [
        asyncio.create_task(watch_inventory_events(db, sio)),
        asyncio.create_task(watch_batches(db, sio)),
        asyncio.create_task(watch_alerts(db, sio)),
    ]
    logger.info("Change Stream 구독 시작 (3개 컬렉션)")
    return tasks
