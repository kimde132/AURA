# 내 담당 Jira 티켓 목록

> 포지션: 서버 인프라 + Backend API + Frontend (분배) + Device Control API (API 코드)
> 제외: [AI] Motion Inference, [HW] Jetson 구현

---

## S14P31S302-2 서버 인프라

### [INFRA] MongoDB Replica Set 구성
- Replica Set 설정 (rs.initiate())
- Change Stream 활성화 확인
- 9개 컬렉션 인덱스 생성 스크립트 작성

### [INFRA] MySQL 스키마 구성
- 14개 테이블 DDL 스크립트 작성
- 초기 마스터 데이터 INSERT (sites, zones, sections, slots, skus)
- 캘리브레이션 기준값 입력 (하드웨어 확정 후)

### [INFRA] 초기 데이터 세팅
- Docker 초기화 스크립트 구성 (docker-entrypoint-initdb.d/)
- sites / zones / sections / slots 초기 데이터 작성
- skus 초기 데이터 작성 (가상 약품 마스터)
- users 초기 데이터 작성 (슈퍼어드민 계정)
- alert_settings 기본값 INSERT
- capacity_settings 기본값 INSERT
- MongoDB 초기 컬렉션 / 인덱스 생성 스크립트

### [INFRA] 모니터링 스택 구성
- Prometheus 컨테이너 추가 (docker-compose.yml)
- Grafana 컨테이너 추가
- Pushgateway 컨테이너 추가
- Prometheus scrape 설정 (Backend API, MongoDB, Redis, Pushgateway)
- Grafana 대시보드 초기 설정

### [BE] Backend API 프로젝트 초기 세팅
- backend/ 디렉토리 구조 설계 (routers/, services/, schemas/, core/)
- FastAPI Swagger 메타데이터 설정 (태그 그룹, 보안 스키마, 버전 정보)
- Pydantic 스키마 모델 기반 자동 문서화 확인

### [BE] 인증 API 구현
- JWT 발급 / 검증 미들웨어
- POST /auth/login
- POST /auth/logout
- PATCH /auth/password

---

## S14P31S302-232 엣지 디바이스 인프라

### [BE] Device Control API 프로젝트 초기 세팅
- embedded/device_control_api/ 디렉토리 구조 설계 (routers/, services/, core/)
- FastAPI 프로젝트 초기화
- .env.example 항목 추가 (MQTT, S3, Analysis Server URL 등)

### [BE] 플로터 제어 API 구현
- POST /set-position (HOME / SECTION 절대 이동)
- POST /move (상대 이동, X/Y/Z 축 범위 초과 체크)
- GET /get-position (현재 x/y/z 좌표 반환)

### [BE] 촬영 및 분석 파이프라인 API 구현
- POST /shot-image (RGB Camera 촬영 트리거 엔드포인트)
- 왜곡 보정 (호모그래피) 처리
- S3 이미지 / Depth Map 업로드
- POST /analyze (Analysis Server 중계, overview / retry 분기)
- POST /submit (Backend API 전송, Nginx 경유)

### [BE] 이벤트 수신 및 상태 API 구현
- POST /events/activity-detected (access_confirmed / exit_confirmed)
- GET /status (장비 상태 조회)
- Prometheus Pushgateway Push 구현 (장비 텔레메트리)

### [BE] HW 팀 측정값 DB 반영
- Z축 min / max / optimal mm → HW 팀 측정 후 MySQL 등록
- X / Y축 최댓값 → 실물 선반 치수 측정 후 Section별 MySQL 등록
- 각 Section 시작점 좌표 → 캘리브레이션 후 MySQL 등록
- Depth Anything V2 최적 촬영 거리 → HW 팀 테스트 후 반영

---

## S14P31S302-4 AI 추론 엔진

### [BE] 스캔 결과 처리 API 구현
- POST /internal/scan/result 구현
- scan_sessions 생성 (status: RUNNING → FINISHED)
- scan_items 저장 (items[] 배열)
- SKU 매핑 로직 (barcode → ocr_text 보조 → UNKNOWN)
- Depth Map + Z축 위치 → 수량 delta 계산
- batches 컬렉션 갱신 (FEFO 순서 유지)
- inventory_events 생성
- inventory_snapshots 생성 (MySQL)
- POST /internal/scan/item-update (retry 결과 item_id 기준 갱신)

### [BE] FEFO 검증 및 실시간 Push 구현
- 열 단위 유통기한 순서 검증 (앞 < 뒤, 위 < 아래)
- FEFO 위반 감지 → alerts 컬렉션 insert
- MongoDB Change Stream 구독 구현
- Socket.io 실시간 Push 구현 (inventory_events, alerts)

---

## S14P31S302-5 유통기한 관리

### [BE] 유통기한 관리 API 구현
- GET /expiry/batches
- GET /expiry/risk-items (stock_low 뱃지 포함)
- GET /expiry/fefo/compliance
- GET /expiry/fefo/violations
- GET /expiry/fefo/by-zone
- 유통기한 임박 / 만료 감지 스케줄러
- FEFO 위반 알림 발송

### [FE] 유통기한 관리 화면 구현
- Expiry Tracking 서브 메뉴 레이아웃
- 유통기한 임박 현황 테이블
- FEFO 준수율 도넛 차트 (D3.js)
- FEFO 위반 현황 Bar 차트 (D3.js)
- 구역별 FEFO 준수율 조회

---

## S14P31S302-6 재고 관리

### [BE] 대시보드 API 구현
- GET /dashboard/inbound
- GET /dashboard/outbound
- GET /dashboard/validity
- GET /dashboard/capacity
- GET /dashboard/top-items
- GET /dashboard/validity-list
- GET /dashboard/watchlist

### [BE] 재고 관리 API 구현
- GET /inventory/stock
- GET /inventory/batches
- GET /inventory/events
- POST /inventory/manual
- POST /inventory/inbound
- 재고 부족 / stock_low / stock_empty 알림 발송

### [FE] 메인 대시보드 화면 구현
- 레이아웃 (사이드바, 헤더, 필터 바)
- KPI 카드 4개 비동기 병렬 로딩 (Promise.all)
- Inbound / Outbound KPI 카드 + D3.js 스파크라인
- Capacity KPI 카드 + D3.js Horizon Bar
- Validity KPI 카드 (D-day 뱃지)
- Top 5 Bar 차트 (D3.js)
- Validity Top List
- Stock Watchlist
- 기간 필터 (Today / 1 Week / 1 Month)
- 비교 기준 선택 (전일 / 전주 / 전월)
- 드릴다운 (창고 → Zone)
- 레드닷 전파 UI
- Socket.io 실시간 갱신 연동

### [FE] 재고 관리 화면 구현
- SKU별 재고 현황 테이블 (stock_low 뱃지 포함)
- 구역별 배치 현황 + 검색 / 필터
- 재고 변화 이력 조회
- 수동 재고 보정 UI
- 입고 등록 UI

---

## S14P31S302-40 계정 관리

### [BE] 계정 관리 API 구현
- GET / POST /admin/users
- PATCH /admin/users/{user_id}
- GET / POST / DELETE /admin/users/{user_id}/permissions
- GET / POST /admin/skus
- GET / PATCH /admin/capacity-settings
- GET / PATCH /alerts/settings/{alert_type}

### [FE] 계정 관리 화면 구현
- 로그인 화면
- 계정 관리 CRUD UI
- Zone 권한 설정 UI
- SKU 마스터 관리 UI
- 알림 / Capacity 설정 UI

---

## S14P31S302-3 AI 모니터링

### [BE] AI 모니터링 API 구현
- GET /monitoring/scan-logs
- GET /monitoring/ocr-accuracy
- GET /monitoring/motion-logs
- GET /monitoring/metrics
- GET /monitoring/device-status
- GET /monitoring/system-logs

### [FE] AI 모니터링 화면 구현
- AI 모니터링 콘솔 레이아웃
- 바코드 인식 정확도 히스토그램
- FPS / Latency 실시간 모니터링
- 장비 상태 모니터링
- 시스템 로그 조회

---

## S14P31S302-7 운영 인텔리전스

### [BE] 운영 통계 API 구현
- GET /analytics/consumption
- GET /analytics/outbound-frequency
- GET /analytics/zone-access
- GET /analytics/stats
- GET /analytics/events
- GET /analytics/kpi

### [FE] 운영 통계 화면 구현
- 소모량 집계 그래프
- Zone별 접근 빈도 히트맵 (D3.js)
- KPI 대시보드
- 이벤트 로그 조회

---

## S14P31S302-114 통합 테스트 & QA

### [QA] 엔드투엔드 시나리오 테스트
- 접근 감지 → 플로터 → 분석 → 재고 반영 → Push 전체 흐름
- FEFO 위반 감지 시나리오 (열 단위 유통기한 순서 위반)
- stock_low 경고 시나리오 (잔여 1~2개)
- 바코드 실패 → OCR 보조 → UNKNOWN 처리 시나리오
- SECTION_FINISH 흐름 테스트
- retry 루프 → item_id 기준 갱신 시나리오

### [QA] 성능 검증
- Depth 수량 계산 정확도 검증 (Step 1 — 초기 보정)
- Depth 수량 계산 정확도 검증 (Step 2 — 통합 테스트)
- FPS / Latency 기준값 달성 확인
- Change Stream → Socket.io Push 지연 측정
- DB 적재 속도 테스트

### [INFRA] 배포
- 버그 수정
- MVP 배포

---

## S14P31S302-115 시연 및 발표

### [QA] 시연 준비
- 시연 시나리오 작성
- 시연 환경 세팅 및 리허설

### [FE] README 작성
- 루트 README 작성 (프로젝트 개요, 디렉토리 구조, 실행 방법)
- 각 디렉토리별 README 작성 (backend/, embedded/, frontend/, ai/, infra/)