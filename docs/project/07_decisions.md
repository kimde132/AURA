# 07. 주요 결정사항 요약

## ADR 목록

| # | 제목 | 결정 |
|---|---|---|
| 001 | 백엔드 아키텍처 | 헥사고날 → 3계층 전환 |
| 002 | 인터페이스 추가 | Repository/Service ABC 인터페이스 |
| 003 | DB 연결 방식 | 전역 변수 → app.state |
| 004 | JWT 인증 | OAuth2PasswordBearer → HTTPBearer |
| 005 | 대시보드 API | 7개 독립 엔드포인트 비동기 분리 |
| 006 | API 버전 | /api/v1 유지 |
| 007 | 공통 코드 테이블 | 미사용 (프론트 i18n 처리) |
| 008 | MongoDB Replica Set | Change Stream 필수로 구성 |
| 009 | Pushgateway | On-Premise 메트릭 Push 수신 |
| 010 | Socket.io | WebSocket 대비 Room/재연결 장점 |
| 011 | API 설계 결정 | meta 거부, is_stock_low 거부, 언어 A안 |
| 012 | 알림 스케줄러 | SKU별 임계값 + site별 timezone |
| 013 | FEFO 위반 감지 정책 | 피킹 위반 현황 존재 여부만 감지, 보충은 준수 가정 |
| 014 | Device Control API 딜레이 정책 | Section 단위 타이머, 기본 5초, 재진입 시 HOME 복귀 |
| 015 | 플로터-Section N:M 매핑 | plotters + plotter_sections 테이블, Rack 미도입 |
| 016 | Device Control API 설계 | 엔드포인트 5개, AI추론/분석서버 호출 주체 분리, Mock 레이어 |
| 017 | 저신뢰도 슬롯 처리 정책 | scan_logs 기록 후 스킵, pendingReview 미사용 |
| 018 | Inventory API 명명 및 응답 정책 | display_name, standard_qty, stock_status 6단계, section/zone denormalize |
| 019 | Alerts status 4단계 및 필드 정책 | pending/in_process/completed/cancelled, severity/title insert, target denormalize |
| 020 | slot 개념 제거 및 section 단위 재고 관리 | slots 테이블 제거, section이 재고 최소 단위, item_id 도입 |
| 021 | Section Capacity/Status 집계 정책 | worst-case 승격, 합산 기준 capacity_rate, overstock 제외 |
| 022 | MQTT Real 연동 구조 | paho+Future 브리지, T_ID(uuid4) 매칭, MQTT 10초/HTTP 30초 타임아웃, MQTT 인증(s302/1) |
| 023 | Frontend 빌드 구조 전환 | multi-stage Dockerfile, Jenkins docker build, nginx 서비스명 유지 |
| 024 | 분석 서버 응답 처리 파이프라인 | analyze_overview/retry 분리, Mock 우선 구현, ScanRepositoryMemory, MAX_ITERATIONS=20 |
| 025 | 선반 진열 정책 및 재고 계산 방식 확정 | MVP 한 층 진열 확정, 바코드/OCR 역할 재정의, depth Post-MVP 실측 조건부 검토, DDL 사전 확장 |
| 026 | 온프레미스 통신 아키텍처 확정 | AI 서버 단일 창구(Device Control API), camera_id+roi_id 매핑, relay 게이트웨이 (→ ADR-027로 연동 구조 확장) |
| 027 | AI 서버 ↔ Device Control API 연동 구조 확정 | /event/access, plotter_id 매핑, AI 캐시 동기화, snap HTTP multipart |
| 028 | Section ID 정수형 PK + section_name 분리 | INT AUTO_INCREMENT PK, 문자열 ID 포기, 표시용 section_name / 이동용 section_no 분리 |

## 핵심 정책 결정

### 재고 상태 6단계 (capacityRate 기준)
```
out_of_stock:  qty == 0
critical:      0 < rate < 0.20
warning:       0.20 <= rate < 0.70
watch:         0.70 <= rate < 0.95
normal:        0.95 <= rate <= 1.05  (알림 없음)
overstock:     rate > 1.05
```

### 유통기한 알림 정책
```
SKU별 warning_days/critical_days 설정 가능
NULL이면 alert_settings 기본값 (30일/7일) 사용
날짜 기준, 라벨 표시 (프론트 i18n)
```

### 알림 중복 방지
```
Redis 이전 상태 저장
상태 변화 시에만 알림 발송
Socket.io emit은 Change Stream 단일 경로
```

### standard_coverage 계산식
```
sum(min(currentQty, standard_qty)) / sum(standard_qty)
→ 상한 100% (overstock SKU 왜곡 방지)
```

### 언어 정책
```
Accept-Language 헤더로 분기
en → sku_name_en
ko (기본) → sku_name
응답 필드: display_name
```

### 공간 계층 (ADR-020)
```
Zone → Section → Batch (slot 레이어 제거)
section: 재고 관리 / 플로터 담당 / 타이머 최소 단위
화면 최소 공간 단위: section (ADR-011, ADR-018)
item_id: 기업 분석 서버 감지 항목 임시 ID (scan_items 저장, retry 기준점)
```

### 알림 발송 조건

**유통기한**
```
normal → expiry_warning  : 발송
normal → expiry_critical : 발송
expiry_warning → expiry_critical : 발송
any → expired : 발송
회복 : 발송 없음
```

**재고**
```
watch → warning : 발송
warning → critical : 발송
critical → out_of_stock : 발송
any → overstock : 발송
normal, watch : 발송 없음
회복 : 발송 없음
```

### FEFO 위반 감지 (피킹)
```
위반 조건: batch_1.qty == 0 이어야 하는데
          after 스캔에서 해당 expiry 잔존 시 경고
"누가"는 추적 안 함 → 위반 현황 존재 여부만 감지
노이즈 필터: delta <= 1 이면 보류 (오탐 방지)
fefo_compliant 필드: 피킹 시 동적 판정
보충 위반: 감지 안 함 (이상적 준수 가정)
```

### Device Control 딜레이 정책
```
트리거 단위: Section
조건: ROI 사람 == 0 AND 마지막 모션 후 N초
기본값: 5초 (관리자 설정 가능: 3초/5초/직접 입력)
재진입 시: 즉시 스캔 중단 → HOME 복귀 → 타이머 리셋
스캔보다 사람 작업 우선 (병목 방지)
타임아웃 중간 스캔 (30초+): Post-MVP
```

### Section Capacity/Status 정책
```
total_qty:     section 내 모든 SKU current_qty 합산
standard_qty:  section 내 모든 SKU standard_qty 합산
capacity_rate: total_qty / standard_qty  (standard_qty == 0 이면 0.0)
stock_status:  section 내 SKU 중 worst-case 승격
  심각도 순위: out_of_stock(0) > critical(1) > warning(2) > watch(3) > normal(4)
  overstock는 위험 승격 대상 제외 (normal과 동급 취급)
```

### 재고 적재 정책 (2026-05-11 확정)
```
섹션당 최대 3개 SKU
parcel당 label/barcode 1개
열 정렬 유지 (라벨 잘림 판단 기준)
Zone Detail main_sku 기각 (혼합 정책으로 대표 SKU 선정 기준 없음)
```

### 플로터 매핑 정책
```
타이머 단위: Section (플로터 담당 단위와 일치)
plotters + plotter_sections (N:M, priority 포함)
  → 플로터 1대 ↔ Section 여러 개
  → Section 1개 ↔ 플로터 여러 대
Camera-ROI 매핑: section_id 단위로 세분화
권한 단위: zone 유지 (rack/section 권한 미도입)
화면 최소 단위 section 유지 (plotter_id 응답 미노출)
Rack 레이어 미도입 — plotters 매핑으로 대체
```

### Device Control API
```
온프레미스 배포, 개발 환경은 EC2 임시 배포
호출 주체: AI 추론 서버(/motion/event), 기업 분석 서버(나머지 4개)
딜레이 로직은 내부 비즈니스 로직 (ADR-014)
Mock 레이어 인터페이스 추상화 (MQTT/Jetson/분석서버)
S3 이미지/영상 저장: 미확정 (추후 추가 가능)
```

### 온프레미스 통신 아키텍처 (ADR-026)
```
역할 분리:
  AI 서버:            감지/판단 전담. Device Control API 단일 창구로만 통신
  기업 분석 서버:     판단 전담. Device Control API로만 통신
  Device Control API: 판단 없이 전달/제어 전담 (게이트웨이)
    ZONE_EXIT/ROI_ENTER relay → 클라우드 POST /events/access
    장비 제어 → MQTT → Jetson
    스캔 결과 → 클라우드 POST /internal/scan/result
  클라우드 백엔드:    저장/표시 전담. Device Control API 단일 소스

camera_id + roi_id 매핑:
  AI 서버는 camera_id, roi_id만 전송 (zone_id 불필요)
  클라우드 백엔드가 camera_roi_mappings에서 zone_id, section_id 결정

event_type 매핑:
  exit            → ZONE_EXIT  (relay + 스캔 트리거)
  motion_detected → ROI_ENTER  (relay + 스캔 트리거)
  enter           → relay 없음 (로그만)
```

### 저신뢰도 슬롯 처리
```
confidence 80% 미만 → scan_logs 기록 + delta 계산 제외
before 값 유지, 다음 스캔에서 자연스럽게 덮어씌워짐
pendingReview 큐 미사용 (운영 복잡도/재고 오염 방지)
```

### Inventory API 명명 (ADR-018)
```
display_name (Accept-Language 분기), standard_qty (legacy alias 해제)
stock_status 6단계 enum, capacity_rate float
section_id / section_name / zone_name denormalize
GET /inventory/stock/{sku_id} 단건 조회 신설
location_label 은 backend 제공 ("{zone_name} / {section_name}")
```

### Alerts 필드 정책 (ADR-019)
```
status 4단계: pending / in_process / completed / cancelled
  (구 unread/read/dismissed 마이그레이션)
severity / title insert 시점 저장 (alert_type 별 매핑)
target denormalize: display_name / zone_name / section_name / slot_id
응답 카운트: pending_count, in_process_count, critical_count
```

### AI 서버 ↔ Device Control API 연동 (ADR-027)
```
엔드포인트
  POST /event/access  : AI 서버 → 이벤트 전달
  POST /set-position  : AI 서버 → section 이동 요청

공간·장비 매핑
  선반 1대 ↔ 플로터 1대 (물리적 1:1)
  선반 1대 → Section 여러 개 (ADR-015 N:M 유지)
  plotter_id = 선반 식별자
  roi_id = AI 서버 내부 전용 (외부 전달 안 함)
  camera_roi_mappings 테이블: roi_id 컬럼 제거, plotter_id 기반 매핑으로 전환

event_type
  PLOTTER_ENTER : 선반 접근 확정 → relay + 딜레이 후 스캔 트리거
  ZONE_EXIT     : Zone 이탈 확정 → relay
  ZONE_ENTER    : Zone 진입 → 로그만

/event/access 요청 필드
  event_type  : PLOTTER_ENTER | ZONE_EXIT | ZONE_ENTER
  camera_id   : 고정 카메라 식별자
  plotter_id  : 선반/플로터 식별자 (ZONE_EXIT/ENTER 시 null 가능)
  timestamp   : UTC ISO 8601

current_person_count 판단 주체
  AI 서버가 계산 후 /set-position 호출 시 전달
  Device Control API는 전달값 기준으로 이동 가능 여부만 판단 (자체 판단 없음)
  current_person_count > 0  → 이동 보류
  current_person_count == 0 → 이동 실행

응답 구조
  { "status": "success"|"fail", "message": "..." }
  백엔드 {"success": bool} 구조와 별도 — AI ↔ Device Control 구간 전용

timestamp 동기화
  AI 서버 로컬 캐시 DB에서 timezone 조회 (클라우드 왕복 제거)
  캐시 대상: timezone / delay_sec / camera_id→plotter_id 매핑
  동기화 트리거 1: AI 서버 기동 시 POST /internal/ai/settings-sync 호출 (pull)
  동기화 트리거 2: 클라우드 settings 변경 시 AI 서버로 webhook (push)

딜레이 정책 (ADR-014 연계)
  PLOTTER_ENTER 수신 후 조건 충족 시 스캔 트리거
  조건: current_person_count == 0 AND 마지막 모션 후 delay_sec 경과
  delay_sec: AI 서버 캐시에서 조회 (기본 5초, 관리자 변경 가능)
  재진입 시: 진행 중 스캔 중단 → HOME 복귀 → 타이머 리셋

ADR-026 변경 사항
  /motion/event            → /event/access
  camera_id + roi_id 매핑  → camera_id + plotter_id 매핑
  roi_id 클라우드 전달     → AI 서버 내부 전용
  ROI_ENTER                → PLOTTER_ENTER
  set-position 호출 주체   기업 분석 서버 전용 → AI 서버도 호출 가능
  timestamp 기준 미정      → UTC + AI 캐시 동기화
```

### 분석 서버 연동 정책 (ADR-024)
```
AnalysisServerInterface: analyze_overview / analyze_retry 분리
  (overview와 retry는 요청/응답 구조가 달라 단일 메서드로 표현 불가)
기업 문서의 sku 필드 → 우리 시스템 sku_id로 통일 (매핑 후 채워넣는 구조)
SKU 매핑 우선순위: barcode → skus.barcode 컬럼 조회, 실패 시 UNKNOWN
  read_success(판독 성공) / sku_identified(SKU 매핑 성공) 분리 관리
ScanRepository: Real 전환 전까지 in-memory (서버 재시작 시 초기화)
  Real 전환 시 ScanRepositoryMongo로 interface 교체
MAX_ITERATIONS=20: 무한루프 방지, 초과 시 강제 SECTION_FINISH + 에러 로그
MAX_RETRY=3: retry 상한, 초과 시 UNKNOWN 확정
AnalysisServerReal: 기업 측 API URL/인증 확정 후 구현 예정
```

### MQTT Real 연동 구조 상세 (ADR-022)
```
T_ID
  형식: str(uuid.uuid4()) — full uuid4, 명령 단위 고유 식별자
  용도: plotter/cmd 발행 시 생성 → plotter/res 수신 시 매칭 → Future resolve
  이전: task-{hex[:8]} 축약형 → 충돌 가능성 있어 full uuid4로 변경

토픽
  plotter/cmd (QoS 1): Device Control API → Jetson 명령 발행
  plotter/res (QoS 1): Jetson → Device Control API 응답 수신
  plotter/event, plotter/status: 미사용 확정

MQTT 인증
  username: s302, password: 1 (확정)
  paho 연결 시 username_pw_set() 적용
  환경변수: MQTT_USERNAME, MQTT_PASSWORD

타임아웃
  MQTT 응답(plotter/res) 대기: 10초
  HTTP 이미지 업로드(/internal/snap) 대기: 30초
  초과 시 MqttTimeoutError → HTTP 504

snap 이미지 전송 방식 (확정)
  MQTT snap 명령 → plotter/res { bool, image_name, ext } 수신
  Jetson이 별도 HTTP POST /internal/snap으로 JPEG 업로드
    → image_name 기준 Future resolve
  MQTT 응답 + HTTP 업로드 둘 다 도착해야 shot_image() 완료 (bytes 반환)
  순서: Jetson은 HTTP 업로드 완료 후 MQTT 응답 발송 (보장)
  depth 이미지 미사용 확정 — RGB JPEG만 전송

stop → home 정책
  stop 수신 시 Device Control API가 자동으로 home 후속 발행 (한 세트)
  PlotterService.stop(): jetson.stop() → jetson.home() 순서 보장

move_z
  XY 이동(goto_xy) 전: move_z("-z", section_z_mm) — 카메라 밀착 복귀
  XY 이동 후: move_z("+z", section_z_mm) — Z 재상승
  section_z_mm = NULL이면 move_z 스킵 (안전 처리)
```

### Section ID 설계 정책 (ADR-028)
```
결정: section_id → INT AUTO_INCREMENT PK

배경 및 이유
  기존: 'sec-A1', 'p1s1' 등 의미있는 문자열 ID 사용 검토
  폐기 이유:
    1. MVP 이후 플로터 재배치·섹션 재구성·다중 현장 확장 시
       문자열 ID 재발급 필요 → 외래키 연쇄 업데이트 문제
    2. SSS(Section Scan Server) section_id 타입이 integer
       → 문자열 전달 시 타입 불일치, 변환 비용 발생
    3. 의미있는 ID는 시간이 지나면 의미가 달라지거나
       재사용 불가능한 레거시 ID로 남음

컬럼 분리
  section_id   INT AUTO_INCREMENT PK  — DB 식별자 (SSS에 전달하는 integer)
  section_name VARCHAR(100)           — 표시용 레이블 (변경 가능)
  section_no   INT                    — 임베디드 이동 번호 (goto_sec.num)

역할 구분
  section_id  → SSS /analyze/overview 호출 시 전달 (DB PK, integer)
  section_no  → MQTT goto_sec.num (임베디드 플로터 이동 시퀀스 번호)
  section_name → 화면 표시, API 응답 denormalize용

영향 범위
  capacity_settings.section_id: VARCHAR → INT NULL
  camera_roi_mappings.section_id: VARCHAR → INT NULL
  plotter_sections.section_id: VARCHAR → INT
  AnalysisResponse.section_id: str → int
```

## 거부된 요청
```
meta envelope (§1.1): 프론트가 호출 시각 자체 기록
is_stock_low boolean: 6단계로 충분
피킹 배치 직접 추론: 다수 동시 피킹 시 신뢰도 없음
보충 후 OCR 역추적: 보충은 FEFO 준수 가정으로 불필요
Zone Detail main_sku: 섹션당 최대 3 SKU 혼합 정책으로 대표 SKU 선정 기준 없음
```

## API 설계 원칙 (주요)
```
1. 비율 필드는 0~1 범위 통일
2. 표시용 응답은 ID + 이름 함께 (denormalize)
3. 다국어는 Accept-Language 헤더
4. 화면 최소 공간 단위 = section
5. 재고 상태는 비율 기반 6단계
6. 충족률 상한 100%
7. 관련 데이터는 단일 엔드포인트 통합
8. envelope 최소화
9. 상태 라벨은 코드값, 번역은 프론트 i18n
```