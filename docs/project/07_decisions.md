# 07. 주요 결정사항 요약

> ADR 상세는 `docs/adr/` 개별 파일 참조.
> 이 문서는 ADR 목록 오버뷰 + 전 팀 공유 수치 정책만 유지.

## ADR 번복/수정 관계

| 원본 ADR | 번복/수정 ADR | 관계 |
|---|---|---|
| ADR-013 | ADR-041 | 재고 절대값 전환(ADR-041) 후에도 FEFO 피킹 위반 감지 로직 유지 |
| ADR-025 | ADR-041 | 한 층 진열 정책(ADR-025)이 절대값 전환의 전제 조건 |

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
| 013 | FEFO 위반 감지 정책 | 피킹 위반 현황 존재 여부만 감지, 보충은 준수 가정 → ADR-041에서도 FEFO 감지 유지 확인 → ADR-044에서 expiry_date별 batch 단위 확정으로 FEFO 기준 강화 |
| 014 | Device Control API 딜레이 정책 | Section 단위 타이머, 기본 5초, 재진입 시 HOME 복귀 |
| 015 | 플로터-Section N:M 매핑 | plotters + plotter_sections 테이블, Rack 미도입 |
| 016 | Device Control API 설계 | 엔드포인트 분리, Mock 레이어 |
| 017 | 저신뢰도 슬롯 처리 정책 | scan_logs 기록 후 스킵, pendingReview 미사용 |
| 018 | Inventory API 명명 및 응답 정책 | display_name, standard_qty, stock_status 6단계, section/zone denormalize |
| 019 | Alerts status 4단계 및 필드 정책 | pending/in_process/completed/cancelled, severity/title insert, target denormalize |
| 020 | slot 개념 제거 및 section 단위 재고 관리 | slots 테이블 제거, section이 재고 최소 단위, item_id 도입. **기업 SSS는 여전히 slot_id를 응답에 포함하나 DCA 모델에서 의도적으로 제외 (Pydantic extra 필드 무시)** |
| 021 | Section Capacity/Status 집계 정책 | worst-case 승격, 합산 기준 capacity_rate, overstock 제외 |
| 022 | MQTT Real 연동 구조 | paho+Future 브리지, T_ID(uuid4) 매칭, 타임아웃, MQTT 인증(s302/1) |
| 023 | Frontend 빌드 구조 전환 | multi-stage Dockerfile, Jenkins docker build |
| 024 | 분석 서버 응답 처리 파이프라인 | analyze_overview/retry 분리, Mock 우선, ScanRepositoryMemory |
| 025 | 선반 진열 정책 및 재고 계산 방식 확정 | MVP 한 층 진열, 바코드/OCR 역할 재정의, DDL 사전 확장 → ADR-041 재고 절대값 전환의 전제 |
| 026 | 온프레미스 통신 아키텍처 확정 | AI 서버 단일 창구(DCA), relay 게이트웨이 |
| 027 | AI 서버 ↔ Device Control API 연동 구조 확정 | /event/access, plotter_id 매핑, settings-sync |
| 028 | Section ID 정수형 PK + section_name 분리 | INT AUTO_INCREMENT PK, section_name/no 분리 |
| 029 | 스캔 루프 주체 및 역할 확정 | 기업 분석 서버 주도 루프, DCA 큐+캐시 기반 실행 판단 |
| 030 | Section 식별자 체계 확정 | section_id(INT) + section_code(VARCHAR) 추가, 레이어별 사용 분리 |
| 031 | /set-position 엔드포인트 분리 | SSS용 /set-position, AI 서버용 /scan-queue 신설 |
| 032 | 식별자 명명 규칙 확정 | site/plotter/camera-001 숫자, zone-A/B 알파벳, section_code S-1/S-2 |
| 033 | event_type 집합 재정의 및 relay 전략 확정 | PLOTTER_EXIT 추가, ZONE_ENTER 제거, relay 변환 테이블 확정 |
| 034 | calibration 연동 구조 확정 (B안) | AI 서버 calibration.json → MongoDB upsert, pixel 컬럼 폐기 |
| 035 | refill-requests 복수 SKU 개별 수량 지정 | items: [{sku_id, requested_qty}] 배열로 교체 |
| 036 | 분석 서버 retry 이동 로직 + Z축 정책 확정 | bbox 중심 동적 이동량 (X:4.062px/mm, Y:4.026px/mm), overview Z=30mm, close-up Z=0mm, XY범위 425×610mm, 안정화 2초 |
| 037 | DCA 큐 게이팅 범위 + MQTT 타임아웃 정책 확정 | /set-position 큐 게이팅 추가 (/move와 동일 정책). goto_sec/goto_xy 60s 등 액션별 개별 타임아웃 도입 (기존 단일 10s 폐기) |
| 038 | GPU EC2 분석 서버 독립 배포 | [레거시] enterprise SSS 연동 완료로 폐기. feature/sss-self-impl 브랜치에 보존. → ADR-039로 대체. 분석 서버: GPU EC2(52.78.20.134, t3.medium, ap-northeast-2), pyzbar+OpenCV 기반. GS1-128 판독 불가로 자체 SSS 한계 확인 후 enterprise SSS 복귀 결정. |
| 039 | SSS 연동 전략 | enterprise SSS(paymentinapp.iptime.org:9000) 메인 연결. 자체 SSS(onpremise/analysis) 삭제 → feature/sss-self-impl 보존. DCA 주도 루프: /scan-queue → goto_sec → snap(1회) → z_home → analyze/overview → next_action 분기(SECTION_FINISH/MOVE_*). 재촬영 후 호출은 응답의 `retry_target_ids` 유무로 분기(있으면 analyze_retry, 없으면 analyze_overview). 상세는 `docs/plan/scan_queue_retry_branch_alignment.md` 참조. SSS_MODE=local\|enterprise 환경변수 유지. Mock 전환은 ANALYSIS_MOCK_MODE + /mock-control 페이지(ADR-046). |
| 040 | MySQL aura 유저 생성 방식 | init SQL + Jenkins Setup MySQL User 스테이지 이중 방어. docker-compose MYSQL_USER 환경변수는 볼륨 재초기화 시에만 적용되므로, init SQL(신규 배포 자동) + Jenkins(기존 배포 매 빌드 멱등 실행)로 보완 |
| 041 | 재고 관리 기준값 방식 전환 | depth delta 방식 폐기, 스캔 절대값 기반으로 전환. scan_qty vs before_qty(batches.total_qty) → delta → picking/replenishment 이벤트 발생. FEFO 감지(ADR-013) 유지. ADR-025 한 층 진열이 전제 조건 |
| 042 | 초기 스캔 정책 — last_scanned_at 기준 | sections.last_scanned_at IS NULL → 초기 스캔 판정. 초기 스캔: batches 초기화만, inventory_events 미생성(INBOUND 폭발 방지). 이후 스캔부터 delta 이벤트 발생 |
| 043 | GS1-128 바코드 파싱 정책 | _extract_gtin(): AI(01) GTIN 14자리 추출. _extract_expiry(): AI(17) YYMMDD → YYYY-MM-DD, DD=00 → 월말일 변환. SSS expiry_date 우선, null 시 바코드에서 자동 추출 |
| 044 | batch 단위 유통기한별 확정 | batch = (section_id, sku_id, expiry_date) 단위. 입고 시점은 스캔으로 알 수 없어 기준 불가. GS1-128 AI(17) 파싱으로 유통기한 항상 확보 가능(ADR-043 연계). 같은 expiry_date → qty 합산. 다른 expiry_date → 별도 batch. expiry_date=null 허용(GS1-128 아닌 바코드 대응). 입고 시점은 inventory_events로만 추적. 수동 입고(POST /inventory/inbound)는 lot 번호까지 기록 가능. ADR-013 FEFO 감지 유지(expiry_date별 batch가 FEFO 기준). ADR-043 GS1-128 파싱의 논리적 완성 |
| 045 | MongoDB → MySQL 동기화 Post-MVP 확정 | E2E 안정화 이전에는 MongoDB 풍부 저장에 집중. Change Stream → MySQL scan_logs 동기화는 E2E 안정화 이후 진행. 현재 changestream.py 핸들러 추가 보류. scan_items/scan_sessions에 SSS 응답 원본 필드 전부 보존(풍부 저장 우선). ADR-008 MongoDB Replica Set Change Stream 인프라 활용 예정 |
| 046 | Mock 모드 제어 방식 확정 | ANALYSIS_MOCK_MODE 환경변수 대신 런타임 전환으로 변경. /mock-control 웹 페이지에서 Mock ON/OFF + 시나리오 선택. 시나리오 6개: 즉시 성공/RETRY/MOVE_UP_SECTION/MOVE_FRONT+RETRY/일부 PENDING/전량 실패. scan_id별 call_count로 시나리오 단계 제어. 메모리 기반 → DCA 재시작 시 Mock OFF. mock_state.py(상태), scenarios.py(응답), mock_control.py(API). |
| 047 | DCA DB 의존성 제거 — BE REST API + asyncio 변수 전환 | DCA의 MySQL(section 좌표 조회) 및 Redis(person_count 캐시) 직접 접근 폐기. section 조회: section_repo_mysql.py → section_repo_http.py 교체, BE GET /internal/sections/{section_id} 호출. person_count: Redis 키 → asyncio 변수(단일 프로세스이므로 충분). 근거: DB 포트(3306/6379) 인터넷 노출 제거(보안), aiomysql/redis 드라이버 완전 제거, 스키마 변경이 BE에만 격리. BE가 DCA Redis 키를 읽지 않음을 확인(jwt:blacklist/expiry_status/stock_status만 사용). |

---

## 핵심 수치 정책

### 재고 상태 6단계 (capacityRate 기준)
```
out_of_stock:  qty == 0
critical:      0 < rate < 0.20
warning:       0.20 <= rate < 0.70
watch:         0.70 <= rate < 0.95
normal:        0.95 <= rate <= 1.05  (알림 없음)
overstock:     rate > 1.05
```

### Section Capacity/Status 집계
```
total_qty:     section 내 모든 SKU current_qty 합산
standard_qty:  section 내 모든 SKU standard_qty 합산
capacity_rate: total_qty / standard_qty  (standard_qty == 0 이면 0.0)
stock_status:  section 내 SKU 중 worst-case 승격
  심각도 순위: out_of_stock(0) > critical(1) > warning(2) > watch(3) > normal(4)
  overstock는 위험 승격 대상 제외 (normal과 동급 취급)
```

### standard_coverage 계산식
```
sum(min(currentQty, standard_qty)) / sum(standard_qty)
→ 상한 100% (overstock SKU 왜곡 방지)
```

### 유통기한 알림 정책
```
SKU별 warning_days/critical_days 설정 가능
NULL이면 alert_settings 기본값 (30일/7일) 사용
날짜 기준, 라벨 표시 (프론트 i18n)
```

### 알림 발송 조건

**유통기한**
```
normal → expiry_warning  : 발송
normal → expiry_critical : 발송
expiry_warning → expiry_critical : 발송
any → expired            : 발송
회복                     : 발송 없음
```

**재고**
```
watch → warning          : 발송
warning → critical       : 발송
critical → out_of_stock  : 발송
any → overstock          : 발송
normal, watch            : 발송 없음
회복                     : 발송 없음
```

### 알림 중복 방지
```
Redis 이전 상태 저장
상태 변화 시에만 알림 발송
Socket.io emit은 Change Stream 단일 경로
```

### 언어 정책
```
Accept-Language 헤더로 분기
  en → sku_name_en
  ko (기본) → sku_name
응답 필드: display_name
```

---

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
