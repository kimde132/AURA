# 02. 백엔드 구조

## 아키텍처
3계층 구조 (헥사고날 → 변환, ADR-001)

```
backend/app/
  api/v1/          → 라우터 (엔드포인트)
    auth.py, dashboard.py, inventory.py, expiry.py
    analytics.py, alerts.py, monitoring.py, admin.py
    events.py, internal.py, scans.py, scope.py, router.py
  services/        → 비즈니스 로직
    interfaces/    → ABC 인터페이스 (11개)
  repositories/    → DB 접근
    interfaces/    → ABC 인터페이스 (9개, ScanRepository 포함)
  models/          → Pydantic 스키마
  core/
    config.py      → pydantic-settings, URL 조립
    database.py    → MongoDB/MySQL/Redis 연결 (app.state 방식)
    deps.py        → FastAPI 의존성 (HTTPBearer, get_language)
    security.py    → JWT, bcrypt
    socketio.py    → Socket.io AsyncServer
    changestream.py → MongoDB Change Stream 구독
    scheduler.py   → APScheduler 인스턴스
    alert_jobs.py  → 유통기한/재고 알림 잡
  main.py          → socket_app = ASGIApp(sio, other_asgi_app=app)
```

## 총 파일 수
- Python 파일: 약 80개
- 엔드포인트: 62개 (health 1 + API 61)

## 주요 설정
```python
# main.py
app = FastAPI(
    docs_url="/api/v1/docs",
    redoc_url="/api/v1/redoc",
    openapi_url="/api/v1/openapi.json",
)
socket_app = ASGIApp(sio, other_asgi_app=app)

# Dockerfile CMD
CMD ["uvicorn", "app.main:socket_app", "--host", "0.0.0.0", "--port", "8000"]
```

## 인증
```
방식: HTTPBearer (JWT)
로그인: POST /api/v1/auth/login (JSON body)
토큰: access_token (JWT, 1시간)
Swagger: BearerAuth 섹션에 토큰 입력
```

## 다국어
```
Accept-Language 헤더로 분기
  en → sku_name_en 반환
  ko (기본) → sku_name 반환
응답 필드: display_name
```

## 의도적 미구현 / 확정 사항
```
AuthService.logout: Redis blacklist 구현 완료 (jti TTL 기반 무효화)
InternalService: 스캔 절대값 기반 재고 갱신 구현 완료 (ADR-041/042/043/044)
  → scan_qty vs before_qty delta → picking/replenishment 이벤트
  → is_initial_scan(last_scanned_at IS NULL) → batches 초기화만
  → GS1-128 AI(01) GTIN 추출, AI(17) 유통기한 추출
  → (section_id, sku_id, expiry_date) batch 단위
/internal/* 무인증 (네트워크 신뢰 가정, 향후 API Key/mTLS 도입 예정)
session.commit()이 service 레이어에 있음
수동 트리거 제거됨 (/internal/trigger/*)
```

## Device Control API 구조 (온프레미스)

```
onpremise/embedded/device_control_api/app/

  api/v1/
    motion.py      → POST /event/access (AI 서버 이벤트 수신 + 클라우드 relay)
    plotter.py     → POST /stop, POST /move,
                      POST /set-position, GET /get-position, POST /shot-image
                      ※ /set-position: {position_type, section_id: int, section_no: int}
                      ※ /move: direction=LEFT|RIGHT|UP|DOWN|FRONT|BACK (enterprise 매핑 포함)
                      ※ /move-z 폐기 — /move FRONT/BACK으로 통합 (ADR-039)
    scan_queue.py  → POST /scan-queue (AI 서버 스캔 구역 큐 등록, ADR-031)
    sections.py    → Section CRUD 5개 엔드포인트 (JWT 인증, JWT_SECRET 없으면 스킵)
    internal.py    → POST /internal/snap (Jetson JPEG 수신, T_ID Future resolve)
    router.py
    ※ analyze.py 삭제 — ADR-039 DCA 주도 루프 전환으로 SSS→DCA proxy 불필요

  services/
    motion_service.py   → handle_event (person_count 캐시 갱신, ZONE_EXIT 시 큐 재개)
                           + execute_analyze_overview / execute_analyze_retry
                           (기업 AI서버 요청 SSS forward → SECTION_FINISH 집계 → 클라우드 전송)
                           ※ _run_scan 루프 제거됨. 스캔 루프 주체는 기업 AI 서버.
    queue_service.py    → person_count asyncio 변수 + asyncio.Queue 인원 대기 큐
                           (ADR-047 적용 완료 — Redis person_count 캐시 제거, asyncio 변수로 통합)
    plotter_service.py  → Jetson 제어 위임 (stop/move/move_z/set_position/get_position/shot_image)
    section_service.py  → Section CRUD 비즈니스 로직

  services/interfaces/
    jetson_client_interface.py    → home, stop, move, move_z,
                                     set_position_by_type, get_position, shot_image
    analysis_server_interface.py  → analyze_overview, analyze_retry
    site_config_interface.py
    mqtt_publisher_interface.py

  repositories/
    interfaces/
      section_repo_interface.py
      scan_repo_interface.py
    section_repo_http.py    → BE GET /internal/sections/{section_id} 호출로 section 좌표 조회 (ADR-047 적용 완료, 기존 section_repo_mysql.py 폐기)
    scan_repo_memory.py     → in-memory 스캔 세션 (재시작 시 초기화)

  models/
    analysis.py   → AnalysisItem, AnalysisResponse (SSS 응답 스키마)
    section.py    → SectionCreate, SectionResponse, SectionUpdate

  real/
    jetson_client_real.py    → MQTT plotter/cmd 발행 + T_ID(uuid4) Future 매칭
    mqtt_publisher_real.py   → paho-mqtt v2, plotter/res 구독, 인증 s302/1
    analysis_server_real.py  → SSS HTTP multipart POST

  mock/
    jetson_client_mock.py
    mqtt_publisher_mock.py
    analysis_server_mock.py
    site_config_mock.py

  core/
    config.py   → MQTT 브로커/인증, SSS URL, Mock 모드, JWT 설정, BACKEND_URL
                   (ADR-047 적용 완료 — MySQL/Redis 설정 제거, BACKEND_URL 추가)
    deps.py     → 서비스 빌드/주입 (build_services: QueueService,
                   MotionService, PlotterService, SectionService)
                   (ADR-047 적용 완료 — aiomysql pool 제거)
```

### internal.py 엔드포인트 상세 (클라우드 백엔드)

| 엔드포인트 | 추가 시점 | 설명 |
|-----------|---------|------|
| POST /internal/scan/result | 초기 | DCA → 클라우드 스캔 결과 전송 |
| POST /internal/scan/item-update | 초기 | 스캔 아이템 개별 수정 |
| POST /internal/scan/state | ADR-039 | DCA → BE 스캔 진행 단계 push (accepted/moving/scanning/analyzing/finished/error) + Socket.io `scan_state` emit |
| POST /internal/ai/settings-sync | ADR-034 | AI 서버 calibration push + timezone/section_mappings 반환 |
| GET  /internal/sections/{section_id} | ADR-047 | DCA section 좌표 조회 (외 by-no, by-mapping, CRUD 7종) |
| POST /events/access | ADR-029 | DCA relay 수신 (ZONE_EXIT 이벤트 저장 + Socket.io emit) |
| POST /scans | ADR-039 | 운영자 수동 스캔 트리거 (JWT 필수). BE가 scan_id 생성 → DCA `/scan-queue` 호출 |

## nginx 설정
```nginx
location /api/ {
    proxy_pass http://backend:8000/api/;
}
location /socket.io/ {
    proxy_pass http://backend:8000/socket.io/;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
}
```
