"""유통기한 도메인 Repository.

MongoDB batches 컬렉션에 대한 조회만 담당.
status 분류(normal/warning/critical/expired)나 days_remaining 계산은 service에서 처리한다.

batches[].expiry_date는 'YYYY-MM-DD' string으로 통일됨 (expiry_date_string_unify plan).
이 repo의 expiry_before/expiry_after 인자는 datetime을 받지만 MongoDB 쿼리 시
string으로 자동 변환해 비교한다 (datetime vs string 비교는 MongoDB가 처리 안 함).
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.repositories.interfaces.expiry_repo_interface import ExpiryRepositoryInterface


def _to_iso(v: Any) -> str | None:
    """datetime/date/string 어떤 형태든 'YYYY-MM-DD' string으로 정규화.

    batches.expiry_date가 string으로 적재되므로 비교 쿼리도 string이어야 한다.
    """
    if v is None:
        return None
    if isinstance(v, str):
        return v[:10]
    if isinstance(v, datetime):
        return v.strftime("%Y-%m-%d")
    if isinstance(v, date):
        return v.isoformat()
    return None


class ExpiryRepository(ExpiryRepositoryInterface):
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db

    async def find_unwound_batches(
        self,
        site_id: str,
        zone_id: str | None = None,
        sku_id: str | None = None,
        expiry_before: datetime | None = None,
        expiry_after: datetime | None = None,
        sort: str = "asc",
        skip: int = 0,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """batches 배열을 unwind하여 개별 배치 단위 도큐먼트를 반환.

        반환 row 형태:
            { site_id, zone_id, section_id, sku_id,
              batch_id, expiry_date, qty, registered_at, source, fefo_status }
        """
        match: dict[str, Any] = {"site_id": site_id}
        if zone_id:
            match["zone_id"] = zone_id
        if sku_id:
            match["sku_id"] = sku_id

        pipeline: list[dict[str, Any]] = [
            {"$match": match},
            {"$unwind": "$batches"},
        ]

        # expiry_date is null인 batch(운영 자동 적재 시 SSS가 못 읽은 케이스)는 항상 제외.
        # _days_remaining/_classify가 None 처리 못 해서 500 유발.
        expiry_match: dict[str, Any] = {"$ne": None}
        if expiry_before is not None:
            expiry_match["$lte"] = _to_iso(expiry_before)
        if expiry_after is not None:
            expiry_match["$gte"] = _to_iso(expiry_after)
        pipeline.append({"$match": {"batches.expiry_date": expiry_match}})

        pipeline.extend([
            {"$project": {
                "_id": 0,
                "site_id": 1, "zone_id": 1, "section_id": 1, "sku_id": 1,
                "fefo_status": 1,
                "batch_id": "$batches.batch_id",
                "expiry_date": "$batches.expiry_date",
                "qty": "$batches.qty",
                "registered_at": "$batches.registered_at",
                "source": "$batches.source",
            }},
            {"$sort": {"expiry_date": 1 if sort == "asc" else -1}},
            {"$skip": skip},
            {"$limit": limit},
        ])

        return await self.db.batches.aggregate(pipeline).to_list(length=limit)

    async def count_unwound_batches(
        self,
        site_id: str,
        zone_id: str | None = None,
        sku_id: str | None = None,
        expiry_before: datetime | None = None,
        expiry_after: datetime | None = None,
    ) -> int:
        match: dict[str, Any] = {"site_id": site_id}
        if zone_id:
            match["zone_id"] = zone_id
        if sku_id:
            match["sku_id"] = sku_id

        pipeline: list[dict[str, Any]] = [
            {"$match": match},
            {"$unwind": "$batches"},
        ]
        # expiry_date is null인 batch(운영 자동 적재 시 SSS가 못 읽은 케이스)는 항상 제외.
        # _days_remaining/_classify가 None 처리 못 해서 500 유발.
        expiry_match: dict[str, Any] = {"$ne": None}
        if expiry_before is not None:
            expiry_match["$lte"] = _to_iso(expiry_before)
        if expiry_after is not None:
            expiry_match["$gte"] = _to_iso(expiry_after)
        pipeline.append({"$match": {"batches.expiry_date": expiry_match}})
        pipeline.append({"$count": "n"})

        docs = await self.db.batches.aggregate(pipeline).to_list(length=1)
        return int(docs[0]["n"]) if docs else 0

    async def count_by_expiry_buckets(
        self,
        site_id: str,
        bucket_thresholds: list[tuple[str, datetime | None, datetime | None]],
        zone_id: str | None = None,
    ) -> dict[str, int]:
        """주어진 (라벨, lower_inclusive, upper_inclusive) 경계로 배치 수를 집계.

        service가 today 기준으로 expired/critical/warning/normal 경계를 만들어 전달한다.
        """
        match: dict[str, Any] = {"site_id": site_id}
        if zone_id:
            match["zone_id"] = zone_id

        result: dict[str, int] = {label: 0 for label, _, _ in bucket_thresholds}
        for label, lower, upper in bucket_thresholds:
            range_: dict[str, Any] = {}
            if lower is not None:
                range_["$gt"] = _to_iso(lower)
            if upper is not None:
                range_["$lte"] = _to_iso(upper)
            pipeline: list[dict[str, Any]] = [
                {"$match": match},
                {"$unwind": "$batches"},
            ]
            if range_:
                pipeline.append({"$match": {"batches.expiry_date": range_}})
            pipeline.append({"$count": "n"})
            docs = await self.db.batches.aggregate(pipeline).to_list(length=1)
            result[label] = int(docs[0]["n"]) if docs else 0
        return result
