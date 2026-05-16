"""내부 연동 엔드포인트.

POST /internal/snap  — Jetson 이 촬영한 JPEG를 업로드하는 수신 창구.
  image_name: MQTT snap 응답의 image_name (T_ID 매칭 키)
  file: RGB JPEG 바이너리

JetsonClientReal.shot_image() 가 image_name 기준 Future를 등록해 두고
이 핸들러가 도착한 JPEG 바이너리로 Future를 resolve 한다.
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, File, Form, Request, UploadFile

log = logging.getLogger(__name__)

router = APIRouter(prefix="/internal", tags=["internal"])


@router.post("/snap")
async def receive_snap_image(
    request: Request,
    image_name: str = Form(...),
    file: UploadFile = File(...),
) -> dict:
    jetson = request.app.state.services.get("jetson")
    image_pending: dict | None = getattr(jetson, "_image_pending", None)

    if image_pending is None or image_name not in image_pending:
        # ADR-022: HTTP는 MQTT보다 먼저 도착한다. shot_image()가 아직 Future를
        # 등록하기 전일 수 있으므로 _image_buffer에 적재해 두고 성공 응답한다.
        image_buffer: dict | None = getattr(jetson, "_image_buffer", None)
        if image_buffer is not None:
            jpeg = await file.read()
            image_buffer[image_name] = jpeg
            log.info("POST /internal/snap early arrival buffered image_name=%s size=%d", image_name, len(jpeg))
            return {"status": "success", "message": "image buffered"}
        log.warning("POST /internal/snap unknown image_name=%s", image_name)
        return {"status": "fail", "message": "unknown image_name"}

    fut = image_pending[image_name]
    if fut.done():
        log.warning("POST /internal/snap Future already done image_name=%s", image_name)
        return {"status": "fail", "message": "duplicate delivery"}

    jpeg = await file.read()
    fut.set_result(jpeg)
    log.info("POST /internal/snap image_name=%s size=%d bytes resolved", image_name, len(jpeg))
    return {"status": "success", "message": "image received"}
