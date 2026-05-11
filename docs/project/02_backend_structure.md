# 02. 백엔드 구조

## 아키텍처
3계층 구조 (헥사고날 → 변환, ADR-001)

```
backend/app/
  api/v1/          → 라우터 (엔드포인트)
    auth.py, dashboard.py, inventory.py, expiry.py
    analytics.py, alerts.py, monitoring.py, admin.py
    internal.py, scope.py, router.py
  services/        → 비즈니스 로직
    interfaces/    → ABC 인터페이스 (9개)
  repositories/    → DB 접근
    interfaces/    → ABC 인터페이스 (7개, ScanRepository 포함)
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
- Python 파일: 약 70개
- 엔드포인트: 53개 (health 1 + API 52)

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

## 의도적 미구현
```
AuthService.logout: Redis blacklist 미구현
InternalService: Depth Map → 수량 delta → batches 갱신 미구현
/internal/* 무인증 (네트워크 신뢰 가정)
session.commit()이 service 레이어에 있음
수동 트리거 제거됨 (/internal/trigger/*)
```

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
