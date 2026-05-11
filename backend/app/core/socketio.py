"""Socket.io 서버 인스턴스 및 이벤트 핸들러.

- async_mode="asgi": FastAPI(ASGI)와 통합
- cors_allowed_origins="*": CORS는 nginx 레이어에서 처리
- 클라이언트는 connect 시 auth로 site_id 전달 → site별 room에 join
"""
import socketio

sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins="*",
    logger=False,
    engineio_logger=False,
)


@sio.event
async def connect(sid, environ, auth):
    """클라이언트 연결 시 site_id room에 join."""
    site_id = auth.get("site_id") if auth else None
    if site_id:
        await sio.enter_room(sid, f"site_{site_id}")


@sio.event
async def disconnect(sid):
    pass
