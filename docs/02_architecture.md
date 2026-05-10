# 02. 아키텍처

## 1. 전체 구조

본 시스템은 **온프레미스**(현장 노드)와 **AWS 클라우드**(중앙 서버)로 구성된 하이브리드 아키텍처다.
온프레미스에서 카메라·AI 추론·장비 제어가 이루어지고, 분석 결과는 클라우드로 전송되어 저장·서빙·모니터링된다.

```
[온프레미스]                                [AWS 클라우드 — EC2]
                                            ┌─────────────────────────┐
Fixed Camera ──► Motion Inference           │ nginx (SSL, 443)        │
                  │                         │   ├─ Web Dashboard      │
                  │ HTTP /motion/event      │   ├─ Backend API (8000) │
                  ▼                         │   └─ Socket.io          │
            Device Control API (8001) ──────┼─► Backend API           │
                  │                         │       │                 │
                  ├─ MQTT ──► Jetson        │       ├─ MongoDB        │
                  │           └─ OAK-D Pro  │       ├─ MySQL          │
                  │                         │       └─ Redis          │
                  └─ HTTP ──► 기업 분석 서버│                         │
                                            │ Prometheus + Grafana    │
                                            │ Pushgateway (9091)      │
                                            └─────────────────────────┘
                                                     ▲
                                                     │ Push (메트릭)
                                            온프레미스 컴포넌트들
```

### 배포 단위 분리 (ADR-016)
| 노드 | 구성 |
|---|---|
| 온프레미스 | Device Control API, Mosquitto, Jetson |
| 클라우드 (EC2) | Backend API, MongoDB, MySQL, Redis, Frontend, 모니터링 스택 |

**이유**: 배포 빈도/책임 경계가 다르고, 장애 격리가 필요하기 때문.

---

## 2. 백엔드 3계층 구조 (ADR-001)

```
backend/app/
├── api/v1/             # 라우터 (엔드포인트)
│   ├── auth.py, scope.py, dashboard.py
│   ├── inventory.py, expiry.py, analytics.py
│   ├── alerts.py, monitoring.py, admin.py
│   ├── internal.py        # /internal/scan/result, /internal/scan/item-update
│   └── router.py
│
├── services/           # 비즈니스 로직
│   └── interfaces/        # ABC 인터페이스 (ADR-002)
│
├── repositories/       # DB 접근 (Mongo / MySQL / Redis)
│   └── interfaces/        # ABC 인터페이스
│
├── models/             # Pydantic DTO
│
├── core/
│   ├── config.py          # pydantic-settings (URL 조립, ADR-003)
│   ├── database.py        # 연결 객체 → app.state 보관
│   ├── deps.py            # FastAPI 의존성 (HTTPBearer, get_language)
│   ├── security.py        # JWT, bcrypt
│   ├── socketio.py        # Socket.io AsyncServer
│   ├── changestream.py    # MongoDB Change Stream 구독
│   ├── scheduler.py       # APScheduler 인스턴스
│   └── alert_jobs.py      # 유통기한·재고 알림 잡
│
└── main.py             # socket_app = ASGIApp(sio, other_asgi_app=app)
```

### 핵심 통계
- Python 파일: 약 70개
- 엔드포인트: 53개 (health 1 + API 52)

### 주요 ADR 반영
| ADR | 결정 |
|---|---|
| ADR-001 | 헥사고날 → 3계층 (Router/Service/Repository) |
| ADR-002 | Repository/Service ABC 인터페이스 |
| ADR-003 | DB 연결을 전역 변수 → `app.state` |
| ADR-004 | OAuth2PasswordBearer → HTTPBearer |
| ADR-006 | API 버전 `/api/v1` 유지 |

---

## 3. 인증 (JWT + Redis Blacklist)

```
방식     : HTTPBearer (ADR-004)
로그인   : POST /api/v1/auth/login (JSON body)
토큰     : access_token (JWT, 1시간)
로그아웃 : Redis 블랙리스트에 jti 등록 → get_current_user에서 매 요청 검증
```

Swagger의 BearerAuth 섹션에 `access_token` 입력하여 인증된 요청 가능.

---

## 4. 다국어 (Accept-Language, ADR-011)

```
헤더            응답 필드
─────────────────────────────
Accept-Language: en  → display_name = sku_name_en
Accept-Language: ko  → display_name = sku_name (기본)
```

`core/deps.get_language` 의존성에서 분기.

---

## 5. 실시간 Push: MongoDB Change Stream + Socket.io (ADR-008, ADR-010)

```
MongoDB Change Stream          Socket.io
──────────────────────────────────────────
inventory_events (insert) ──► "inventory_update" emit
batches          (update) ──► "inventory_update" emit
alerts           (insert) ──► "alert" emit
```

### Room 전략
- `site_{site_id}` 기준 room join
- 클라이언트 connect 시 `auth.site_id`로 자동 join

### Replica Set 필수 (ADR-008)
Change Stream은 Replica Set 환경에서만 동작. EC2 단일 노드에서도 `rs0`으로 초기화하여 사용.

### 프론트 연결 예시
```javascript
const socket = io("https://k14s302.p.ssafy.io", {
  auth: { site_id: "site-001" },
  path: "/socket.io/",
  transports: ["polling", "websocket"],
});
socket.on("inventory_update", (data) => { ... });
socket.on("alert", (data) => { ... });
```

---

## 6. 알림 스케줄러 (APScheduler, ADR-012)

### 스케줄
```
UTC 00:00 → check_expiry_alerts (유통기한 체크)
UTC 00:05 → check_stock_alerts  (재고 상태 체크)
```

site별 timezone 기준으로 분기 실행.

### 동작 흐름
```
1. site별 timezone 으로 today 계산
2. batches 컬렉션 전체 조회
3. SKU별 warning_days/critical_days 적용
   (NULL 이면 alert_settings 기본값 사용)
4. Redis 이전 상태와 비교
5. 상태 변화 시에만 alerts insert
6. Change Stream 이 insert 감지 → Socket.io emit
```

### Redis 상태 키
```
expiry_status:{site_id}:{sku_id}:{batch_id}
stock_status :{site_id}:{sku_id}:{slot_id}
```

---

## 7. 스캔 처리 흐름 (InternalService)

ADR-013, ADR-014, ADR-015, ADR-017 의 정책을 단일 진입점에서 통합 처리.

```
Device Control API
  └─ POST /api/v1/internal/scan/result
        │
        ▼
InternalService.process_scan_result
  1. scan_sessions RUNNING upsert
  2. section 단위 before snapshot (find_batch_documents)
  3. slot_results 순회
     ├─ confidence < 0.80     → scan_logs 기록 후 스킵 (ADR-017)
     ├─ SKU 매핑 실패          → scan_logs 기록 후 스킵
     ├─ before/after delta 계산 (depth_mm / sku.depth_mm)
     ├─ |delta| ≤ 1            → 노이즈 필터로 스킵 (ADR-013)
     ├─ delta < 0 (피킹)       → FEFO 차감 + 위반 감지
     │                            batch_1 depleted + 잔존 → fefo_compliant=false
     └─ delta > 0 (보충)       → OCR expiry 기반 신규/병합, fefo_compliant=true
  4. replace_batches + insert_inventory_event(detected_by=system, batches_affected)
  5. FEFO 위반 시 alerts insert (alert_type="fefo_violation")
  6. scan_sessions FINISHED + 집계값 갱신
```

---

## 8. Device Control API 내부 흐름 (ADR-014, ADR-016)

```
AI 추론 서버 ──► POST /motion/event ──► MotionService.handle_event
                                              │
                                              ▼
                            Section별 타이머 관리 (asyncio.Task)
                              · person_count == 0 AND 마지막 모션 후 5초 → _run_scan
                              · 재진입 시 즉시 cancel + jetson.home() (ADR-014 결정 4)
                                              │
                                              ▼
                  set_position → shot_image → analyze (next_action 루프)
                                              │
                                              ▼
                  next_action == None 시  POST {BACKEND_URL}/api/v1/internal/scan/result
```

Mock 모드(`DEVICE_MOCK_MODE=true`): MQTT/Jetson/분석 서버를 인터페이스 추상화하여 단독 실행 가능.

---

## 9. nginx 설정 요지

```nginx
# /api/* → Backend API (8000)
location /api/ {
    proxy_pass http://backend:8000/api/;
}

# /socket.io/ → WebSocket 업그레이드 처리
location /socket.io/ {
    proxy_pass http://backend:8000/socket.io/;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
}

# /* → 프론트 정적 파일 서빙 (Jenkins 가 떨궈둠)
location / {
    root /usr/share/nginx/html;
    try_files $uri $uri/ /index.html;
}
```

---

## 10. 의도적 미구현 / 기술 부채

| 항목 | 비고 |
|---|---|
| `/internal/*` 무인증 | 네트워크 신뢰 가정. 향후 API key/mTLS 도입 |
| `session.commit()` 이 service 레이어에 위치 | 향후 UoW 패턴 검토 |
| `models/inventory.py` 에 dashboard 모델 포함 | `models/dashboard.py` 분리 권장 |
| Prometheus `/metrics` 미구현 | 보안 아키텍처 결정 후 진행 |
| Grafana 대시보드 | 데이터 누적 후 구성 |
| `depth_mm → after_qty` 환산식 단순화 | HW 실측 후 보정 |

---

## 11. ADR 인덱스

| # | 제목 |
|---|---|
| 001 | 백엔드 아키텍처 (3계층) |
| 002 | Repository/Service ABC 인터페이스 |
| 003 | DB 연결을 app.state 로 |
| 004 | JWT 인증 HTTPBearer |
| 005 | 대시보드 API 7개 분리 |
| 006 | API 버전 `/api/v1` |
| 007 | 공통 코드 테이블 미사용 |
| 008 | MongoDB Replica Set |
| 009 | Pushgateway |
| 010 | Socket.io |
| 011 | API 설계 결정 (meta 거부, 언어 A안) |
| 012 | 알림 스케줄러 |
| 013 | FEFO 위반 감지 정책 |
| 014 | Device Control API 딜레이 정책 |
| 015 | 플로터-Section N:M 매핑 |
| 016 | Device Control API 설계 |
| 017 | 저신뢰도 슬롯 처리 정책 |

상세는 `docs/adr/` 디렉토리.
정책 요약은 `docs/project/07_decisions.md`.
