# AURA 요구사항 명세서 (SRS)

> **AI 비전 기반 지능형 재고 자율 운영 시스템**
> 버전 1.0 · 2026-05-21

## 1. 개요

### 1.1 목적

본 문서는 AURA 시스템의 기능·비기능 요구사항을 정의하고, 개발·운영 단계의 의사결정 기준을 제공한다. 청중은 개발자·운영자·평가관·도입 검토 고객사를 포함한다.

### 1.2 범위

AURA는 의약품 진열대 위 박스 단위 SKU를 카메라+플로터+AI로 자동 감지하고, 클라우드에서 재고·유통기한·알림을 통합 운영하는 시스템이다. 본 SRS는 다음 범위에 한정한다:

**포함**:
- AI 비전 기반 자동 재고 인식 (DCA·Jetson·SSS 연동)
- 재고 변동 이벤트 처리 (절대값 reconcile)
- 유통기한 추적·FEFO 감지
- 실시간 알림 전파 (Change Stream + WebSocket)
- 멀티 사이트·다중 사용자 권한
- 운영자 수동 조정·입고·보충 요청
- 운영 통계·KPI

**제외**:
- 재고 발주·구매 시스템 연동
- 결제·청구
- 환자 처방 데이터 연동 (HIS 통합은 향후)
- 모바일 네이티브 앱 (반응형 웹만 제공)

### 1.3 정의·약어

| 용어 | 정의 |
|---|---|
| **SKU** | Stock Keeping Unit. 약품 식별 단위 (예: 타이레놀 500mg) |
| **FEFO** | First-Expired-First-Out. 만료 빠른 batch 우선 출고 정책 |
| **DCA** | Device Control API. 온프레미스 FastAPI 서버 (port 8001) |
| **SSS** | Section Scan Server. 외부 분석 서버 |
| **batch** | (sku, expiry_date) 단위 재고 묶음. `batches[]` 배열 요소 |
| **section** | 진열 섹션. plotter 카메라가 촬영 가능한 최소 영역 |
| **zone** | section 묶음. 처방·OTC 등 카테고리 |
| **site** | 운영 현장. 병원·약국 1개 |
| **person_count** | zone 내 사람 수. AI 카메라가 추정 |
| **ADR** | Architecture Decision Record. 설계 결정 기록 |

### 1.4 참조 문서

- [`docs/diagrams/system_architecture.md`](../diagrams/system_architecture.md) — 시스템 아키텍처
- [`docs/submission/erd_mysql.md`](erd_mysql.md), [`erd_mongodb.md`](erd_mongodb.md) — 데이터 모델
- [`docs/submission/api_spec.md`](api_spec.md) — API 명세
- [`docs/adr/`](../adr/) — 모든 설계 결정 (ADR-001 ~ 047)
- [`docs/api/sss/external_api.md`](../api/sss/external_api.md) — 외부 SSS 명세

---

## 2. 전체 설명

### 2.1 제품 관점

AURA는 단독 SaaS가 아닌 **하이브리드 시스템**이다:
- **온프레미스**: AI 카메라, AI 서버, DCA(:8001), Jetson 플로터, MQTT 브로커
- **클라우드 (AWS EC2)**: nginx, Backend FastAPI, MongoDB, MySQL, Redis, FE
- **외부**: SSS (기업 분석 서버), AWS S3 (이미지)

운영 환경:
- 병원·약국 등 의약품 진열대 보유 시설
- 한국어·영어 다국어 지원
- 24/7 운영 가능 (cron + 실시간 모두 활용)

### 2.2 제품 기능 (주요)

- F-001 자동 재고 인식 (AI 비전)
- F-002 재고 변동 이벤트 추적 (picking·replenishment)
- F-003 유통기한·FEFO 감지·알림
- F-004 멀티 사이트 권한 분리 (4단계 계층)
- F-005 운영자 수동 조정 (Inbound·Adjust·Refill request)
- F-006 실시간 알림 (WebSocket 0.3초 이내)
- F-007 KPI·통계·시계열 분석
- F-008 다국어 UI (한/영)
- F-009 시각화 대시보드

### 2.3 사용자 특성

| 페르소나 | 역할 | 권한 |
|---|---|---|
| **super_admin** | 전체 시스템 관리자 | 모든 site·모든 기능 |
| **ops_manager** | site 단위 운영 책임 | 자기 site 내 모든 기능 + SKU 생성·수정·사용자 관리 |
| **field_manager** | 현장 담당자 | 자기 site 내 *zone 권한 부여된 영역만* + 보충 요청 |
| **staff** | 일반 운영자 | 조회만 |

사용 환경:
- 데스크탑·태블릿 브라우저 (Chrome / Edge 최신)
- 한국어 모국어, 영어 보조

### 2.4 제약사항

- **하드웨어**: AI 카메라(고정), Jetson Orin(플로터), CoreXY 모터, Z 서보
- **네트워크**: 온프레미스 ↔ 클라우드 인터넷 연결 필수. MQTT(1883) + HTTP(8001) 외부 통신
- **OS**: Ubuntu 22.04 (EC2 + Jetson Humble)
- **언어**: Python 3.11 (BE·DCA), Node 20 (FE 빌드), C++ (Jetson ROS 2)
- **데이터베이스**:
  - MySQL 8.0 (관계형 정형 데이터)
  - MongoDB 6.0 **Replica Set rs0 필수** (Change Stream 활성화)
  - Redis 7 (알림 상태 캐시)
- **외부 의존**: AWS S3, 기업 SSS API, Let's Encrypt 인증서

### 2.5 가정·의존성

- 고객사가 AI 카메라·Jetson·MQTT 브로커를 현장 설치
- 진열대는 **한 층 진열 정책** (ADR-025) — 전면 감지 수 = 실재고
- SSS는 stateless, DCA 주도 루프 (ADR-039)
- 박스 단위 SKU 식별 — 낱개 단위는 향후
- 운영자가 사전에 SKU 마스터·capacity 등록

---

## 3. 기능 요구사항

### 3.1 인증·권한 (FR-AUTH)

| ID | 요구사항 | 우선순위 |
|---|---|---|
| FR-AUTH-001 | 사용자는 username·password로 로그인할 수 있다 | 필수 |
| FR-AUTH-002 | 로그인 성공 시 JWT access_token이 발급되며 1시간 후 만료 | 필수 |
| FR-AUTH-003 | 비밀번호 변경·리셋 요청·관리자 처리 흐름 | 필수 |
| FR-AUTH-004 | 첫 로그인 시 비밀번호 변경 강제 (`is_first_login=true`) | 필수 |
| FR-AUTH-005 | `/auth/me` 응답은 사용자 정보 + 4단계 접근 범위 포함 | 필수 |
| FR-AUTH-006 | 4가지 role 분리: `super_admin`, `ops_manager`, `field_manager`, `staff` | 필수 |
| FR-AUTH-007 | `field_manager`는 `zone_permissions`에 명시된 zone만 접근 | 필수 |
| FR-AUTH-008 | `super_admin`은 multi-customer 권한 (cross-site) | 권장 |

### 3.2 자동 재고 인식 (FR-SCAN)

| ID | 요구사항 | 우선순위 |
|---|---|---|
| FR-SCAN-001 | AI 카메라가 사람 진입(PLOTTER_ENTER)·이탈(PLOTTER_EXIT)을 감지해 DCA에 전송 | 필수 |
| FR-SCAN-002 | person_count == 0일 때만 플로터 이동·촬영 (안전 정책, ADR-029) | 필수 |
| FR-SCAN-003 | AI 서버가 스캔 대상 sections list를 DCA에 전송 (`POST /scan-queue`) | 필수 |
| FR-SCAN-004 | DCA는 sections 전체 순차 처리: goto_sec → snap → analyze → next_action → 다음 section → home | 필수 |
| FR-SCAN-005 | SSS의 next_action에 따라 분기: SECTION_FINISH/MOVE_FRONT/MOVE_BACK/MOVE_LEFT/RIGHT/UP/DOWN/NEXT_AREA/MOVE_*_SECTION | 필수 |
| FR-SCAN-006 | retry 케이스: SSS의 `retry_target_ids` 순회하며 `analyze_retry` 호출 | 필수 |
| FR-SCAN-007 | 한 스캔당 최대 반복 횟수 제한 (`SCAN_MAX_ITERATIONS`, 기본 20) | 필수 |
| FR-SCAN-008 | non-finish next_action 2회 누적 시 강제 SECTION_FINISH (시간 안전망) | 권장 |
| FR-SCAN-009 | 운영자 수동 스캔 트리거: `POST /api/v1/scans` → BE가 scan_id 생성 후 DCA `/scan-queue` 호출 (ADR-047) | 필수 |
| FR-SCAN-010 | scan 결과는 `scan_sessions`·`scan_items`·`scan_logs`에 적재 | 필수 |

### 3.3 재고 reconcile (FR-INV)

| ID | 요구사항 | 우선순위 |
|---|---|---|
| FR-INV-001 | 절대값 reconcile (ADR-041): `delta = scan_qty - before_qty` | 필수 |
| FR-INV-002 | `delta > 0` → replenishment, `delta < 0` → picking, `delta == 0` → 이벤트 미생성 | 필수 |
| FR-INV-003 | 초기 스캔 분기 (ADR-042): `sections.last_scanned_at IS NULL` → batches 초기화만, events 미생성 | 필수 |
| FR-INV-004 | `batches.total_qty` = `batches[]` 합. 절대값 동기화 | 필수 |
| FR-INV-005 | expiry_date별 batch 분리 (ADR-044) — FEFO 정렬 가능 | 필수 |
| FR-INV-006 | FEFO 위반 감지: picking 시 만료 빠른 batch가 안 줄고 늦은 batch만 줄어든 경우 (ADR-013) | 필수 |
| FR-INV-007 | 운영자가 수동 입고 등록 가능: `POST /inventory/inbound` | 필수 |
| FR-INV-008 | 운영자가 수동 재고 조정 가능: `POST /inventory/manual` (감소만, 증가는 inbound) | 필수 |
| FR-INV-009 | field_manager가 보충 요청 생성: `POST /inventory/refill-requests` | 권장 |
| FR-INV-010 | overstock 검증: 입고 시 capacity_settings 기준 초과 거절 | 권장 |

### 3.4 유통기한·FEFO (FR-EXP)

| ID | 요구사항 | 우선순위 |
|---|---|---|
| FR-EXP-001 | batch별 expiry_date 추적. `YYYY-MM-DD` string 통일 | 필수 |
| FR-EXP-002 | 4단계 분류: expired (만료) / critical (≤7일) / warning (≤30일) / normal | 필수 |
| FR-EXP-003 | 유통기한 임박·만료 알림 자동 발송 (`expiry_warning`·`expiry_critical`) | 필수 |
| FR-EXP-004 | FEFO 준수율 시계열 KPI (`/expiry/fefo/compliance`) | 권장 |
| FR-EXP-005 | FEFO 위반 목록 (`/expiry/fefo/violations`) — picking event 단위 | 필수 |
| FR-EXP-006 | zone별 FEFO 위반 통계 | 권장 |

### 3.5 알림 (FR-ALERT)

| ID | 요구사항 | 우선순위 |
|---|---|---|
| FR-ALERT-001 | 알림 종류 9종: `stock_warning`·`stock_critical`·`out_of_stock`·`stock_overstock`·`expiry_warning`·`expiry_critical`·`fefo_violation`·`scan_anomaly`·`system_health` | 필수 |
| FR-ALERT-002 | severity 3단계: `info` / `warning` / `critical` | 필수 |
| FR-ALERT-003 | 알림 라이프사이클: `pending` → `in_process` → `completed` | 필수 |
| FR-ALERT-004 | rank-based 발송: 악화(rank ↑) 시만 발송. 회복(rank ↓) 시 미발송 (ADR-012) | 필수 |
| FR-ALERT-005 | 회복 시 기존 pending 알림 auto-close (2026-05-20 정책 갱신) | 필수 |
| FR-ALERT-006 | reconcile 직후 자동 알림 잡 호출 (fire-and-forget) | 필수 |
| FR-ALERT-007 | cron daily 00:05 UTC fallback (APScheduler) | 권장 |
| FR-ALERT-008 | admin 수동 트리거: `POST /admin/alerts/trigger-stock`·`trigger-expiry` | 권장 |
| FR-ALERT-009 | MongoDB Change Stream → Socket.io로 0.3초 이내 FE 전파 | 필수 |
| FR-ALERT-010 | site별 socket.io room 격리 (multi-tenancy) | 필수 |
| FR-ALERT-011 | Redis로 prev_status 캐시 → 중복 알림 방지 | 필수 |

### 3.6 운영자 화면 (FR-UI)

| ID | 요구사항 | 우선순위 |
|---|---|---|
| FR-UI-001 | 대시보드: 알림 카드, 재고 카드, 유통기한 위험, Stock Watchlist, SKU Movement Top 5, Validity Top List, AI 모니터링 | 필수 |
| FR-UI-002 | SKU 목록 페이지: 검색·status 필터·정렬·페이지네이션 | 필수 |
| FR-UI-003 | SKU 상세 페이지: 기본정보 + Recent Stock Events + Validity Summary + Snapshot 보기 | 필수 |
| FR-UI-004 | 섹션 상세 페이지: SKU 분포 + Last Scan Information (detected·identified·unknown·delta·scan_at) | 필수 |
| FR-UI-005 | 유통기한 추적 페이지: chip 카운트 + 정렬·필터 + sku drill | 필수 |
| FR-UI-006 | 알림 목록·상세·읽음 처리 | 필수 |
| FR-UI-007 | 운영 통계 페이지 (`/operational-stats`) | 권장 |
| FR-UI-008 | 사용자 관리 (`/users`) — super_admin / ops_manager | 권장 |
| FR-UI-009 | AI 모니터링 콘솔 (`/ai-console`) — detection_metrics 시계열 | 권장 |
| FR-UI-010 | 다국어 토글 (한/영) — Accept-Language 헤더 + i18n | 필수 |

### 3.7 시스템 통합 (FR-SYS)

| ID | 요구사항 | 우선순위 |
|---|---|---|
| FR-SYS-001 | DCA ↔ Jetson MQTT 통신 (`plotter/cmd`·`plotter/res`·`plotter/state`) | 필수 |
| FR-SYS-002 | DCA가 한 snap 이미지를 BE(S3 업로드)·SSS(분석)로 동시 분기 (fire-and-forget) | 필수 |
| FR-SYS-003 | 단일 `scan_id` (int) — DCA·SSS·BE·MongoDB·MySQL·S3 모두 정합 (ADR-028) | 필수 |
| FR-SYS-004 | BE process_scan_result에서 scan_items·scan_sessions·inventory_events·batches 일괄 적재 | 필수 |
| FR-SYS-005 | barcode 매핑 실패 시 임시 SKU 자동 생성 (`tmp-{barcode}`) — 운영자 후속 정식 등록 | 권장 |
| FR-SYS-006 | DCA 인원 게이팅 큐 + TOCTOU 방어 — 명령이 영구 대기 안 됨 | 필수 |
| FR-SYS-007 | BE Change Stream 3개 컬렉션 watch — inventory_events·batches·alerts | 필수 |

---

## 4. 비기능 요구사항

### 4.1 성능 (NFR-PERF)

| ID | 요구사항 | 측정 기준 |
|---|---|---|
| NFR-PERF-001 | BE REST API 응답 시간 p95 < 500ms (정상 부하) | k6 load test |
| NFR-PERF-002 | 자동 알림 잡 트리거 후 FE 도달 < 1초 | end-to-end 시연 측정 |
| NFR-PERF-003 | DCA scan 1회 (1 section) < 30초 (Jetson + SSS 응답 포함) | 운영 로그 평균 |
| NFR-PERF-004 | MongoDB Change Stream 지연 < 300ms | watch → emit |
| NFR-PERF-005 | 동시 사용자 100명 처리 (시연·MVP 단계) | uvicorn 단일 worker로 충분 |
| NFR-PERF-006 | 18 SKU + 2 site 환경에서 알림 잡 1회 처리 < 0.5초 | check_stock_alerts 실측 |

### 4.2 가용성 (NFR-AVAIL)

| ID | 요구사항 | 비고 |
|---|---|---|
| NFR-AVAIL-001 | BE / DCA 단일 EC2 호스트 — SLA 99% (정전·재기동 허용) | docker `restart: unless-stopped` |
| NFR-AVAIL-002 | SSS 다운 시 시연 mock STUB으로 우회 (임시) | 향후 SSS 이중화 검토 |
| NFR-AVAIL-003 | Jetson MQTT 응답 timeout 시 가드 — 자동 SECTION_FINISH | non-finish 2회 누적 가드 |
| NFR-AVAIL-004 | 알림 잡 cron + fire-and-forget + admin 3 layer fallback | 어느 하나 실패해도 도달 |
| NFR-AVAIL-005 | DB 일일 자동 백업 (운영 도입 시) | mysqldump + mongodump |

### 4.3 보안 (NFR-SEC)

| ID | 요구사항 | 비고 |
|---|---|---|
| NFR-SEC-001 | HTTPS 종단 (nginx + Let's Encrypt) | 모든 외부 통신 TLS |
| NFR-SEC-002 | JWT HS256 — `JWT_SECRET` 32+ chars 랜덤 | `.env` 외부 비공개 |
| NFR-SEC-003 | 비밀번호 bcrypt hash (`$2b$12$...`) — 평문 저장 금지 | passlib |
| NFR-SEC-004 | role-based access control (RBAC) + zone_permissions | endpoint별 Depends 검증 |
| NFR-SEC-005 | site별 multi-tenancy 격리 (socket.io room + query 필터) | site_id 필터 자동 |
| NFR-SEC-006 | EC2 보안그룹 — DB 포트 외부 차단 (3306·27017·6379·8000) | nginx만 외부 노출 |
| NFR-SEC-007 | DB 비밀번호·AWS keys는 `.env`만 (소스 미포함) | `.gitignore` |
| NFR-SEC-008 | DCA `/internal/*` endpoint는 네트워크 단계 신뢰 (향후 mTLS·API key 추가 검토) | 현재 docker network 내부 |

### 4.4 확장성 (NFR-SCALE)

| ID | 요구사항 | 비고 |
|---|---|---|
| NFR-SCALE-001 | site 단위 수평 분할 가능 (multi-tenancy) | 모든 데이터에 site_id |
| NFR-SCALE-002 | SKU 1,000개·section 100개 환경에서 성능 저하 없음 | 인덱스 + 페이지네이션 |
| NFR-SCALE-003 | MongoDB sharded cluster 도입 가능 (스키마 변경 없음) | 필요 시 옵션 |
| NFR-SCALE-004 | 알림 잡이 무거워지면 별도 worker 분리 가능 (현재 미적용 — APScheduler in-process로 충분) | 향후 Celery 검토 |

### 4.5 유지보수성 (NFR-MAINT)

| ID | 요구사항 | 비고 |
|---|---|---|
| NFR-MAINT-001 | ADR 작성 의무 — 모든 큰 결정 (47개 작성) | `docs/adr/` |
| NFR-MAINT-002 | 진행 plan 분리 (`docs/plan/`) — 구현 완료 시 삭제 정책 | 이중 진실 소스 방지 |
| NFR-MAINT-003 | API 응답 일관성 — camelCase + envelope + Pydantic BaseModel 70+ endpoint | `system_conventions.md` |
| NFR-MAINT-004 | 마이그레이션 멱등 — 모든 SQL/JS 마이그레이션 재실행 안전 | INSERT IGNORE 등 |
| NFR-MAINT-005 | 의존성 명시 — `requirements.txt`, `package.json` | |
| NFR-MAINT-006 | 코드 스타일 — Python ruff, JS ESLint | (선택) |

### 4.6 사용성 (NFR-UX)

| ID | 요구사항 | 비고 |
|---|---|---|
| NFR-UX-001 | 반응형 디자인 — 데스크탑·태블릿 1280px+ | |
| NFR-UX-002 | 한국어·영어 i18n — UI 라벨·BE 응답 메시지 양쪽 | Accept-Language |
| NFR-UX-003 | 알림 실시간 표시 — 새로고침 없이 자동 등장·사라짐 | Socket.io |
| NFR-UX-004 | 빈 데이터 일관된 처리 — "데이터 없음" 메시지 + 시드 데이터 충분 (FE Empty UX) | |
| NFR-UX-005 | 시간 표시 KST (한국 표준시) tz-aware | (선택 — Last Scan Information 등 적용) |

### 4.7 호환성 (NFR-COMPAT)

| ID | 요구사항 |
|---|---|
| NFR-COMPAT-001 | 브라우저: Chrome 120+, Edge 120+, Safari 17+ |
| NFR-COMPAT-002 | OS: Ubuntu 22.04 (운영 EC2 + Jetson) |
| NFR-COMPAT-003 | MongoDB: 6.0 (rs0 필수) — 7.0 호환 |
| NFR-COMPAT-004 | MySQL: 8.0 (utf8mb4 필수) |
| NFR-COMPAT-005 | Python: 3.11+ |
| NFR-COMPAT-006 | Node: 20 LTS |
| NFR-COMPAT-007 | ROS 2: Humble (Jetson) |

### 4.8 다국어 (NFR-I18N)

| ID | 요구사항 |
|---|---|
| NFR-I18N-001 | UI 라벨 — FE i18n 사전 (`frontend/src/i18n/*`) 한/영 |
| NFR-I18N-002 | SKU 이름 — `sku_name`(ko) + `sku_name_en`(en) 모두 적재 |
| NFR-I18N-003 | Accept-Language 헤더로 BE가 응답 시 display_name 분기 |
| NFR-I18N-004 | 날짜 표시 — KST tz-aware (운영 정합 결정) |
| NFR-I18N-005 | 알림 메시지 한국어 (영문 메시지는 향후) |

---

## 5. 외부 인터페이스

### 5.1 사용자 인터페이스
- 웹 브라우저 SPA (Vanilla JS + Vite)
- Hash 라우팅 (`#/dashboard`, `#/inventory/skus` 등)
- Socket.io 실시간 알림

### 5.2 하드웨어 인터페이스
- **AI 고정 카메라**: RTSP 또는 HTTP 영상 → AI 서버
- **Jetson Orin**: ROS 2 노드, MQTT 클라이언트, CoreXY + Z 서보 제어
- **MQTT 브로커**: Mosquitto :1883 (TCP) + :9001 (WebSocket)

### 5.3 통신 인터페이스
- **HTTP/HTTPS**: REST API + Multipart 이미지 업로드
- **MQTT**: DCA ↔ Jetson (`plotter/cmd`·`plotter/res`·`plotter/state`)
- **WebSocket**: Socket.io (`inventory_update`·`alert` 이벤트)
- **MongoDB Wire Protocol**: BE ↔ MongoDB (motor async driver)
- **MySQL Protocol**: BE ↔ MySQL (aiomysql)

### 5.4 소프트웨어 인터페이스
- **AWS S3**: boto3 client, presigned URL 발급
- **외부 SSS**: `POST /analyze/overview`·`/analyze/retry` (multipart)
- **Let's Encrypt**: certbot CLI (인증서 자동 갱신)

---

## 6. 시스템 제약

### 6.1 기술 제약
- 한 site에 한 AI 카메라 + 한 plotter (현재 PoC) — 향후 N대 검토
- Jetson Z 모터 범위 [0, 55mm] (ADR-022 안전 한계)
- 단일 EC2 호스트 (멀티 host 분산은 향후)
- MongoDB Replica Set 단일 노드 (정식 HA 클러스터는 향후)

### 6.2 운영 제약
- 진열대는 한 층 진열 (ADR-025) — 다층은 향후
- 박스 단위 SKU만 (낱개 단위는 향후)
- 한국어·영어만 (다른 언어는 i18n 사전 추가)

### 6.3 법·정책 제약
- 의료기기 관리 규정 (해당 시 별도 인증 필요)
- 개인정보보호법 — 사용자 비밀번호 hash 저장
- 약사법 — 의약품 정보 표시 규정 (sku_name·expiry_date 정확)

---

## 7. 데이터 요구사항

### 7.1 정형 데이터 (MySQL)
- 16개 테이블 (계층·장치·마스터·이력)
- 모든 한글 컬럼 utf8mb4 charset
- FK 제약 + UNIQUE 제약
- 상세: [`erd_mysql.md`](erd_mysql.md)

### 7.2 비정형 데이터 (MongoDB)
- 10개 컬렉션 (스캔·이벤트·알림·AI 모니터링)
- Cross-DB 참조 — site_id·sku_id·section_id (FK 없음)
- 상세: [`erd_mongodb.md`](erd_mongodb.md)

### 7.3 파일 데이터 (S3)
- 스캔 이미지 (JPEG, ~1~3MB)
- 객체 경로: `scan-images/{scan_id}/section{section_id}/frame{frame_id}_<uuid>.jpg`
- 접근: BE의 presigned URL 발급

### 7.4 캐시 데이터 (Redis)
- 알림 prev_status: `stock_status:{site}:{sku}:{section}` → `normal`·`watch`·`warning`·`critical`·`out_of_stock`·`overstock`
- TTL 미설정 (영구). 시드 재시드 시 flush.

---

## 8. 우선순위 정리

### 8.1 시연·MVP 필수 (P0)

기능 요구사항 중 *필수* 표시 + 다음 비기능:
- NFR-PERF-001 (응답 시간), NFR-PERF-002 (알림 < 1초), NFR-PERF-004 (Change Stream < 300ms)
- NFR-SEC-001 (HTTPS), NFR-SEC-002 (JWT), NFR-SEC-005 (multi-tenancy)
- NFR-COMPAT-001 (브라우저), NFR-COMPAT-003 (MongoDB rs0), NFR-COMPAT-004 (MySQL utf8mb4)

### 8.2 운영 본격 (P1)
- NFR-AVAIL-005 (자동 백업)
- NFR-SCALE-002 (1000 SKU 성능)
- NFR-MAINT-006 (코드 스타일)
- NFR-SEC-008 (DCA mTLS)

### 8.3 향후 (P2)
- 모바일 네이티브 앱
- HIS 연동
- 다층 진열대
- 멀티 site 분산 host

---

## 9. 검증 방법

| 요구사항 카테고리 | 검증 방법 |
|---|---|
| 기능 요구사항 | E2E 시연 (`docs/demo/demo_scenario_v2.md`) + Postman/curl 테스트 |
| 성능 NFR-PERF | k6 또는 Locust load test + 운영 로그 측정 |
| 보안 NFR-SEC | OWASP top 10 체크리스트 + 외부 침투 테스트 (향후) |
| 가용성 NFR-AVAIL | 일주일 운영 무중단 모니터링 |
| 다국어 NFR-I18N | 한/영 토글 시연 + 응답 헤더 검증 |

---

## 10. 변경 이력

| 버전 | 날짜 | 변경 내용 |
|---|---|---|
| 0.1 | 2026-04-15 | 초안 작성 (기능 30개) |
| 0.5 | 2026-05-10 | ADR 통합 + 비기능 요구사항 보강 |
| 0.9 | 2026-05-20 | 시연 직전 기능 ID 재정리 + 우선순위 정합 |
| **1.0** | **2026-05-21** | **산출물 제출용 — SRS 표준 형식 완성** |

---

## 11. 부록

### 11.1 관련 ADR 목록
ADR-001 ~ 047 — `docs/adr/` 폴더 참조.

핵심 ADR:
- ADR-012 — 알림 발송 정책
- ADR-013 — FEFO 위반 정책
- ADR-015 — plotter-section N:M
- ADR-016 — DCA 분리 배포
- ADR-022 — Z 모터 안전 범위
- ADR-025 — 한 층 진열 정책
- ADR-028 — section_id INT 통일
- ADR-029 — DCA 인원 게이팅
- ADR-039 — SSS 연동·DCA 주도 루프
- ADR-041 — 절대값 reconcile
- ADR-042 — 초기 스캔 분기
- ADR-044 — batch by expiry_date
- ADR-047 — 운영자 수동 스캔 통합

### 11.2 용어 사전
[§1.3](#13-정의약어) 참조.

### 11.3 참고 자료
- SSAFY 14기 자율 프로젝트 산출물 표준
- IEEE 830-1998 SRS 가이드라인
- OWASP Application Security Verification Standard (ASVS)
