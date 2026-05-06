# 개발 할일 목록 (TODO List)

> 작성 기준: 2026-05-04
> 연관 문서: 02_시스템_아키텍처.md, 03_기능_명세.md, 06_api_spec.md, 07_device_control_api.md

---

## Sprint 1 — 인프라 + 데이터 파이프라인

### EC2 + Docker Compose 환경 구성
- [ ] EC2 인스턴스 생성 및 보안 그룹 설정
- [ ] Docker, Docker Compose 설치
- [ ] docker-compose.yml 작성 (Nginx, Frontend, Backend, MongoDB, MySQL, Redis, Grafana, Prometheus, Pushgateway)
- [ ] 환경변수 관리 (.env 파일 구성)

### Nginx
- [ ] nginx.conf 작성 (리버스 프록시, SSL 설정)
- [ ] `/api/*` → Backend API 라우팅
- [ ] `/*` → Frontend 정적 파일 서빙

### MongoDB
- [ ] EC2 자체 구축 + Replica Set 구성
- [ ] Change Stream 활성화 확인
- [ ] 7개 컬렉션 인덱스 생성 스크립트 작성

### MySQL
- [ ] 14개 테이블 DDL 스크립트 작성
- [ ] 초기 마스터 데이터 INSERT (sites, zones, sections, slots, skus)
- [ ] 캘리브레이션 기준값 입력 (하드웨어 팀 확정 후)

### Redis
- [ ] Redis 구성 및 연결 확인
- [ ] JWT 세션, 중복 이벤트 방지 키 TTL 설정

### 인증
- [ ] JWT 발급 / 검증 미들웨어 구현
- [ ] POST /auth/login
- [ ] POST /auth/logout
- [ ] PATCH /auth/password

---

## Sprint 2 — Device Control API (On-Premise)

### 프로젝트 기본 구성
- [ ] FastAPI 프로젝트 초기화
- [ ] MQTT 클라이언트 (Mosquitto) 연결 구성
- [ ] S3 업로드 유틸리티 구현

### 플로터 제어 API
- [ ] POST /set-position
- [ ] POST /move (축 범위 초과 체크 포함)
- [ ] GET /get-position

### 촬영 및 분석
- [ ] POST /shot-image (RGB Camera 촬영 + Depth Anything V2 추론)
- [ ] 왜곡 보정 (호모그래피) 처리
- [ ] S3 이미지 업로드
- [ ] POST /analyze (Analysis Server 중계, overview / retry 분기)
- [ ] POST /submit (Backend API 전송, Nginx 경유)

### 이벤트 수신
- [ ] POST /events/activity-detected (access_confirmed / exit_confirmed)

### 상태 및 모니터링
- [ ] GET /status
- [ ] Prometheus Pushgateway Push 구현 (장비 텔레메트리)

---

## Sprint 3 — Backend API 핵심 로직

### 스캔 결과 수신 및 처리
- [ ] POST /internal/scan/result
  - [ ] scan_sessions 생성 (status: RUNNING)
  - [ ] scan_items 저장 (items[] 배열)
  - [ ] SKU 매핑 (barcode → ocr_text 보조 → UNKNOWN)
  - [ ] Depth Map + Z축 → 수량 delta 계산
  - [ ] batches 컬렉션 갱신 (FEFO 순서 유지)
  - [ ] inventory_events 생성
  - [ ] inventory_snapshots 생성 (MySQL)
  - [ ] scan_sessions 집계값 업데이트 (status: FINISHED)
- [ ] POST /internal/scan/item-update (retry 결과 item_id 기준 갱신)

### FEFO 검증
- [ ] 열 단위 유통기한 순서 검증 (앞 < 뒤, 위 < 아래)
- [ ] FEFO 위반 감지 → alerts 컬렉션 insert

### Change Stream + Socket.io
- [ ] MongoDB Change Stream 구독 구현
- [ ] Socket.io 실시간 Push 구현
- [ ] inventory_events → 대시보드 갱신 Push
- [ ] alerts → 알림 센터 실시간 Push

### 알림 발송 로직
- [ ] 유통기한 임박 / 만료 감지 스케줄러
- [ ] 재고 부족 / 소진 감지
- [ ] 재고 1~2개 이하 경고 (stock_low)
- [ ] FEFO 위반 알림

---

## Sprint 4 — 나머지 Backend API

### 재고 관리
- [ ] GET /dashboard/inbound
- [ ] GET /dashboard/outbound
- [ ] GET /dashboard/validity
- [ ] GET /dashboard/capacity
- [ ] GET /dashboard/top-items
- [ ] GET /dashboard/validity-list
- [ ] GET /dashboard/watchlist
- [ ] GET /inventory/stock
- [ ] GET /inventory/batches
- [ ] GET /inventory/events
- [ ] POST /inventory/manual
- [ ] POST /inventory/inbound

### 유통기한·FEFO
- [ ] GET /expiry/batches
- [ ] GET /expiry/risk-items
- [ ] GET /expiry/fefo/compliance
- [ ] GET /expiry/fefo/violations
- [ ] GET /expiry/fefo/by-zone

### 운영 통계
- [ ] GET /analytics/consumption
- [ ] GET /analytics/outbound-frequency
- [ ] GET /analytics/zone-access
- [ ] GET /analytics/stats
- [ ] GET /analytics/events
- [ ] GET /analytics/kpi

### 알림
- [ ] GET /alerts
- [ ] PATCH /alerts/{alert_id}
- [ ] GET /alerts/settings
- [ ] PATCH /alerts/settings/{alert_type}

### AI 모니터링
- [ ] GET /monitoring/scan-logs
- [ ] GET /monitoring/ocr-accuracy
- [ ] GET /monitoring/motion-logs
- [ ] GET /monitoring/metrics
- [ ] GET /monitoring/device-status
- [ ] GET /monitoring/system-logs

### 관리자
- [ ] GET /admin/users
- [ ] POST /admin/users
- [ ] PATCH /admin/users/{user_id}
- [ ] GET /admin/users/{user_id}/permissions
- [ ] POST /admin/users/{user_id}/permissions
- [ ] DELETE /admin/users/{user_id}/permissions/{zone_id}
- [ ] GET /admin/skus
- [ ] POST /admin/skus
- [ ] GET /admin/capacity-settings
- [ ] PATCH /admin/capacity-settings

---

## Sprint 5 — 프론트엔드

### 공통
- [ ] 레이아웃 (사이드바, 헤더, 필터 바)
- [ ] Socket.io 연결 및 실시간 수신 처리
- [ ] 알림 센터 UI
- [ ] 권한별 조회 범위 Scope 적용

### 메인 대시보드
- [ ] Inbound / Outbound KPI 카드 + D3.js 스파크라인
- [ ] Validity KPI 카드 (D-day 뱃지)
- [ ] Capacity KPI 카드 + D3.js Horizon Bar
- [ ] Inbound / Outbound Top 5 D3.js Bar 차트
- [ ] Validity Top List
- [ ] Stock Watchlist
- [ ] 기간 필터 (Today / 1 Week / 1 Month)
- [ ] 비교 기준 선택 (전일 / 전주 / 전월)
- [ ] 드릴다운 (창고 → Zone)
- [ ] 레드닷 전파 UI

### 재고 관리
- [ ] SKU별 재고 현황 테이블 (Capacity, 부족 수량 포함)
- [ ] 구역별 배치 현황 + 검색 / 필터
- [ ] 재고 변화 이력 조회
- [ ] 수동 재고 보정 + 입고 등록 UI

### 유통기한·FEFO
- [ ] Expiry Tracking 서브 메뉴
- [ ] FEFO 준수율 도넛 차트
- [ ] FEFO 위반 현황 Bar 차트
- [ ] 구역별 FEFO 준수율 조회

### 운영 통계
- [ ] 소모량 집계 그래프
- [ ] Zone별 접근 빈도 히트맵
- [ ] KPI 대시보드
- [ ] 이벤트 로그 조회

### AI 모니터링
- [ ] 바코드 / OCR 정확도 히스토그램
- [ ] FPS / Latency 실시간 모니터링
- [ ] 장비 상태 모니터링
- [ ] 시스템 로그 조회

### 관리자
- [ ] 계정 관리 CRUD
- [ ] Zone 권한 설정
- [ ] SKU 마스터 관리
- [ ] 알림 · Capacity 설정

---

## Sprint 6 — 통합 테스트 + 안정화

### 엔드투엔드 시나리오 테스트
- [ ] 고정 카메라 → 접근 감지 → 플로터 이동 → 촬영 → 분석 → 재고 반영 → 대시보드 Push
- [ ] FEFO 위반 감지 시나리오 (열 단위 유통기한 순서 위반)
- [ ] 재고 1~2개 이하 경고 시나리오
- [ ] 바코드 실패 → ocr_text 보조 매핑 → UNKNOWN 처리 시나리오
- [ ] retry 루프 → SECTION_FINISH 시나리오

### 검증
- [ ] Depth 수량 계산 정확도 검증 (Step 1 초기 보정)
- [ ] Depth 수량 계산 정확도 검증 (Step 2 통합 테스트)
- [ ] 기업측 JSON 협의 완료 후 블로커 항목 구현

### 성능 테스트
- [ ] FPS, Latency 기준값 달성 여부 확인
- [ ] DB 적재 속도 테스트
- [ ] Change Stream → Socket.io Push 지연 측정

### 배포
- [ ] 버그 수정
- [ ] MVP 배포

---

## 미확정 항목 (블로커)

> 아래 항목은 외부 확정 전까지 구현 보류

- [ ] 기업측 slot_depth 필드 협의 (depth_map_url, z_position_mm)
- [ ] Z축 min / max / optimal mm 값 (하드웨어 캘리브레이션)
- [ ] X / Y축 최댓값 (선반 실물 치수 측정)
- [ ] 각 Section 시작점 좌표 (set-position 기준값)
- [ ] Depth Anything V2 최적 촬영 거리 테스트