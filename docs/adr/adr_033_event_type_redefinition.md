# ADR-033: event_type 집합 재정의 및 relay 전략 확정

## 날짜
2026-05-14

## 상태
확정 (2026-05-24 확장 추가 — ENTER 도 BE relay)

## 배경
ADR-027 기준 event_type 집합: `PLOTTER_ENTER | ZONE_EXIT | ZONE_ENTER`

실제 구현 과정에서 아래 문제 확인:
- AI 서버가 ZONE_ENTER 대신 PLOTTER_EXIT 이벤트를 발생시킴
- ZONE_ENTER(Zone 진입 로그용)는 실용 가치 없음 → 제거
- PLOTTER_EXIT(인원 선반 이탈 확정)가 ZONE_EXIT(Zone 이탈)보다 의미 정밀도 높음

## 결정

### event_type 허용값 재정의

| event_type | 설명 | DCA 처리 |
|------------|------|---------|
| PLOTTER_ENTER | 인원 선반 접근 확정 | 인원 캐시 갱신 + relay 생략 (DCA 내부 전용) |
| PLOTTER_EXIT | 인원 선반 이탈 확정 | 인원 캐시 갱신 + ZONE_EXIT로 변환 relay |
| ZONE_EXIT | Zone 전체 이탈 | 인원 캐시 갱신 + 그대로 relay |

ZONE_ENTER 제거: 로그 외 처리 불필요, AI 서버 미발송.

### DCA relay 전략 (_RELAY_MAP)

```python
_RELAY_MAP: dict[str, str] = {
    "PLOTTER_EXIT": "ZONE_EXIT",   # 클라우드 /events/access relay 시 변환
    "ZONE_EXIT":    "ZONE_EXIT",   # 그대로 relay
    # PLOTTER_ENTER: relay 생략 (DCA 내부 전용, person_count 캐시 갱신만)
}
```

### 클라우드 백엔드 수신 허용값
`ZONE_EXIT | PLOTTER_ENTER | PLOTTER_EXIT` (Literal 타입 선언)

PLOTTER_EXIT는 DCA relay 외 장비가 직접 전달하는 경우를 대비해 유지.

## 2026-05-24 확장 — ENTER 도 BE relay (zone access lifecycle 수집)

### 배경
2026-05-21 청소에서 ENTER relay 를 dead path 로 간주해 제거했음. 이후 비즈니스
로직 검토 결과 다음 use case 들이 ENTER 도 BE 가 수신해야 가능함을 확인:

- **abnormal_access alert (이미 alert_type 정의됨)** — 비정상 zone 접근 패턴 detect.
  ENTER 시점·duration·history 없이는 detect 로직 구현 불가.
- **Audit log (약품/의료 도메인 compliance)** — 누가 언제 어디서 무엇을 했는지 추적.
  ENTER → 행동 → EXIT lifecycle 모두 BE 에 모이는 게 약품 관리 요건과 정합.
- **대시보드 "현재 zone 안 사람 있음" 실시간 표시** — socket.io broadcast 가
  ENTER 받아야 즉시 가능. EXIT 만으론 진입 시점 모름.
- **multi-source 통합 확장성** — vision 외 RFID, badge reader 등 도입 시
  동일 endpoint 로 합류 (ADR-033 원래 "외부 장비 도입 시 재정의" 조항 선제 대비).

### 결정
- DCA `_RELAY_MAP` 에 `"PLOTTER_ENTER": "ZONE_ENTER"` 추가 — ENTER 도 BE 로 relay
- BE `ZoneAccessEventRequest.event_type` Literal 을 `["ZONE_ENTER", "ZONE_EXIT"]` 로 확장
- BE `handle_access_event` 는 event_type 별 분기 없이 동일 흐름 (mongo 저장 + socket emit) — ENTER/EXIT 차이는 저장된 `event_type` 필드로 구분
- DCA 의 person_count 캐시 + plotter 차단 (queue_service) 은 ENTER/EXIT 둘 다로 동일 동작 — 변경 없음

### 책임 분리 (재확인)
- **DCA**: device control + person_count 캐시 + plotter 차단 (real-time, low latency)
- **BE**: zone access lifecycle 영구 저장 + audit + abnormal_access detect + 대시보드 broadcast

DCA 의 person counting 은 그대로 단독 처리. BE 는 별도 cache 유지 없이 mongo
event log 만 영구 보관 (Event Sourcing 패턴).

### 영향 파일 (갱신)
- DCA `motion.py:_RELAY_MAP`
- BE `models/events.py:ZoneAccessEventRequest.event_type` Literal
- BE `api/v1/events.py` — ENTER/EXIT 동일 흐름 (코드 변경 거의 없음)

## 2026-05-21 갱신 — AI 단일 source 가정에 따른 dead Literal 청소

운영 source가 AI 1개로 확정 (ADR-026 DCA 단일 창구). 외부 장비 직접 호출 경로 없음.

### DCA 수신 정의 변경
- `motion.py:AccessEvent.event_type` Literal에서 `ZONE_EXIT` 제거 — AI가 ZONE_EXIT 발송 안 함
- `motion.py:_RELAY_MAP`에서 `"ZONE_EXIT": "ZONE_EXIT"` 행 제거 — dead path
- `motion_service.py:_EXIT_EVENTS = frozenset({"PLOTTER_EXIT"})` — ZONE_EXIT 제거 (수신 가능성 없음)

### BE 수신 정의 변경
- `events.py:ZoneAccessEventRequest.event_type: Literal["ZONE_EXIT"]` — DCA relay 후 ZONE_EXIT만 도착. PLOTTER_* 제거

### 외부 장비 도입 시 재정의
- 새 source가 ZONE_EXIT 또는 PLOTTER_*를 직접 전달하는 시나리오 발생 시 본 갱신을 되돌리고 Literal/RELAY_MAP 복원.
- ADR-026(DCA 단일 창구)이 유효한 한 본 청소가 정합.

### 영향 파일 (갱신)
- DCA `motion.py`, `motion_service.py`
- BE `models/events.py`

## ADR-027 변경 사항
- event_type `ZONE_ENTER` 제거
- event_type `PLOTTER_EXIT` 추가
- PLOTTER_ENTER relay 정책: relay 포함 → relay 생략 (DCA 내부 처리 전용)
- relay 변환 테이블 명문화 (PLOTTER_EXIT → ZONE_EXIT 타입 변환)

## 이유
- 기업 AI서버의 실제 구현(PLOTTER_EXIT 발송)에 맞게 스펙 동기화
- PLOTTER_ENTER relay 제거: 클라우드에 저장되는 이벤트는 실질적 이탈·접근만
- PLOTTER_EXIT → ZONE_EXIT 변환: 클라우드 저장 형식 통일 (ZONE_EXIT로만 저장)

## 영향 범위
- DCA `api/v1/motion.py`: `AccessEvent` Literal 타입, `_RELAY_MAP`
- 클라우드 백엔드 `api/v1/events.py`: `ZoneAccessEventRequest` 허용 event_type
- AI 서버: event_type 전달값을 PLOTTER_ENTER/PLOTTER_EXIT 기준으로 통일
