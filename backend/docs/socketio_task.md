# Socket.io + Change Stream 구현 작업 지시서

> 대상: Claude Code
> 작업 디렉토리: backend/
> 작성 기준: 2026-05-07
> 최종 갱신: 2026-05-07 (구현 완료)
> 상태: ✅ 구현 완료 — 검증 단계만 남음

---

## 컨텍스트

- FastAPI + python-socketio 비동기 스택
- MongoDB Change Stream → Socket.io emit 구조
- 프론트엔드: 바닐라 JS + socket.io-client

---

## 현재 구조

```
backend/app/
  core/
    config.py
    database.py     ← connect_mongo/disconnect_mongo (app.state 방식)
    deps.py
    security.py
  main.py           ← lifespan, FastAPI 앱
```

---

## 목표 구조

```
backend/app/
  core/
    socketio.py     ← 신규: Socket.io 서버 인스턴스
    changestream.py ← 신규: Change Stream 구독 로직
  main.py           ← 수정: Socket.io 마운트, lifespan에 Change Stream 추가
```

---

## 작업 지시

### Step 1. requirements.txt 패키지 추가

```
python-socketio[asyncio]==5.11.4
```

---

### Step 2. core/socketio.py 생성 ✅

Socket.io 서버 인스턴스를 정의한다.

```python
# core/socketio.py
import socketio

# CORS는 nginx가 처리하므로 cors_allowed_origins="*"
sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins="*",
    logger=False,
    engineio_logger=False,
)

# 이벤트 핸들러
@sio.event
async def connect(sid, environ, auth):
    """클라이언트 연결 시 site_id room에 join."""
    site_id = auth.get("site_id") if auth else None
    if site_id:
        await sio.enter_room(sid, f"site_{site_id}")

@sio.event
async def disconnect(sid):
    pass
```

---

### Step 3. core/changestream.py 생성 ✅

MongoDB Change Stream을 구독하고 Socket.io로 emit한다.

> **원안 대비 개선 두 가지가 반영됨:**
> 1. `batches.watch(..., full_document="updateLookup")` — update 이벤트도 fullDocument를 받아 site_id를 추출할 수 있음. 원안은 update 시 site_id를 못 받아 스킵되는 문제가 있었다.
> 2. `asyncio.CancelledError`를 별도로 re-raise — lifespan에서 `task.cancel()` 호출 시 정상 종료되도록 (일반 Exception에 흡수되지 않게).

```python
# core/changestream.py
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
```

---

### Step 4. main.py 수정 ✅

Socket.io 마운트 및 lifespan에 Change Stream 시작 추가.

> **원안 대비 차이:** MongoDB 연결 실패 시 Change Stream 시작을 안전하게 스킵하도록 가드 추가. 기존 lifespan의 "DB 연결 실패해도 앱 부팅은 계속" 정책과 일관성 유지.

```python
# 추가할 import
import socketio as _sio_lib
from app.core.changestream import start_change_streams
from app.core.socketio import sio

# lifespan 수정
@asynccontextmanager
async def lifespan(app: FastAPI):
    # 기존 DB 연결 코드 유지
    for name, connector in (...):
        ...

    # Change Stream 구독 시작 - MongoDB 연결 실패 시 스킵
    cs_tasks: list = []
    mongo_client = getattr(app.state, "mongo_client", None)
    if mongo_client is not None:
        try:
            db = mongo_client[settings.MONGODB_DATABASE]
            cs_tasks = await start_change_streams(db, sio)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Change Stream 시작 실패 (앱은 계속 기동): %s", exc)

    yield

    # Change Stream 종료
    for task in cs_tasks:
        task.cancel()
    for name, disconnector in (...):
        ...

# Socket.io ASGI 앱 마운트 (파일 하단, 라우터 등록 이후)
socket_app = _sio_lib.ASGIApp(sio, other_asgi_app=app)

# 주의: uvicorn은 socket_app을 실행해야 함
# CMD ["uvicorn", "app.main:socket_app", "--host", "0.0.0.0", "--port", "8000"]
```

---

### Step 5. Dockerfile CMD 수정 ✅

```dockerfile
# 변경 전
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

# 변경 후
CMD ["uvicorn", "app.main:socket_app", "--host", "0.0.0.0", "--port", "8000"]
```

---

### Step 6. HEALTHCHECK URL 확인 ✅

Dockerfile healthcheck가 `http://localhost:8000/`을 호출하는데
`socket_app = ASGIApp(sio, other_asgi_app=app)` 형태로 FastAPI 앱을 감싸므로
`/` 라우터(`health_check`)가 그대로 응답한다. 변경 불필요.

---

## 프론트엔드 연동 가이드 (참고용)

```javascript
// socket.io-client 설치
// npm install socket.io-client

import { io } from "socket.io-client";

const socket = io("https://k14s302.p.ssafy.io", {
  auth: { site_id: "site-001" },
  path: "/socket.io/",
});

socket.on("inventory_update", (data) => {
  console.log("재고 변동:", data);
  // 대시보드 갱신 로직
});

socket.on("alert", (data) => {
  console.log("알림:", data);
  // 알림 센터 Push 로직
});
```

---

## 완료 체크리스트

- [x] requirements.txt python-socketio 추가
- [x] core/socketio.py 생성
- [x] core/changestream.py 생성
- [x] main.py 수정 (Socket.io 마운트 + lifespan Change Stream)
- [x] Dockerfile CMD 수정
- [ ] 서버 기동 확인 (uvicorn app.main:socket_app)
- [ ] /socket.io/ 엔드포인트 응답 확인

---

## 검증 가이드 (구현 후 실행)

```bash
# 1. 로컬 기동 (backend/ 에서)
uvicorn app.main:socket_app --host 0.0.0.0 --port 8000

# 2. 헬스체크 - FastAPI 라우터 정상 응답 확인
curl -i http://localhost:8000/
# 기대: 200 OK, {"status":"ok","service":"smart-inventory-backend"}

# 3. Socket.io 핸드셰이크 응답 확인
curl -i "http://localhost:8000/socket.io/?EIO=4&transport=polling"
# 기대: 200 OK + sid/upgrades/pingInterval/pingTimeout 포함 페이로드

# 4. (선택) Change Stream 동작 확인
#    MongoDB shell에서 alerts 컬렉션에 site_id 포함 문서를 insert 후
#    socket.io-client로 site_{site_id} room에 연결하면 "alert" 이벤트 수신
```

> **Change Stream 전제:** MongoDB가 **replica set 모드**로 실행 중이어야 함.
> standalone mongod는 Change Stream을 지원하지 않으니 docker-compose에 `--replSet` 설정 여부를 사전 확인할 것.