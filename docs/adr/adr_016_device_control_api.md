# ADR-016: Device Control API 설계

- **상태**: 확정
- **날짜**: 2026-05-09

## 배경

플로터 제어와 영상 촬영을 위한 별도 API 서버가 필요.

```
역할
  → 기업 분석 서버와 AI 추론 서버 사이의 중간 허브
  → MQTT로 Jetson 제어, HTTP로 클라우드 백엔드와 통신

배포 환경
  → 운영: 온프레미스 (모션 추론 서버와 같은 노트북)
  → 개발: EC2에 임시 배포 (네트워크 단순화 목적)

설계 압력
  → 호출 주체가 둘 (AI 추론 서버 / 기업 분석 서버) → 권한·페이로드 분리 필요
  → 딜레이 정책 (ADR-014)이 내부 비즈니스 로직으로 들어가야 함
  → 클라우드 백엔드 (FastAPI 본체) 와 분리되어야 함 (배포·확장 단위 다름)
```

---

## 결정 1. 엔드포인트 (현행 기준)

> ADR-027/029/031/033으로 엔드포인트 추가·변경됨.

### 결정 (초안 — 일부 변경됨)

~~**아래 5개 엔드포인트로 외부 인터페이스 고정**~~

```
~~POST /motion/event~~   → ~~AI 추론 서버에서 모션 감지 신호 수신~~ (ADR-033: /event/access로 변경)
POST /move           → 기업 분석 서버 호출, 현재 위치 기준 미세 이동
POST /set-position   → 기업 분석 서버(SSS) 전용 기준점 이동 (ADR-031 분리)
GET  /get-position   → 기업 분석 서버 호출, 현재 위치 반환
POST /shot-image     → 기업 분석 서버 호출, 촬영 후 JPEG 반환
```

**현행 엔드포인트 (ADR-031/033 반영)**
```
POST /event/access       → AI 서버 이벤트 수신 (PLOTTER_ENTER/EXIT) + 클라우드 relay
POST /scan-queue         → AI 서버 전용 스캔 섹션 큐 등록 (ADR-031 신설)
POST /move               → SSS 호출, 현재 위치 기준 미세 이동
POST /set-position       → SSS 전용 기준점 이동 (section_no 기반 goto_sec)
GET  /get-position       → SSS 호출, 현재 위치 반환
POST /shot-image         → SSS 호출, 촬영 후 JPEG 반환
POST /analyze/overview   → SSS → DCA 이미지 수신 + 기업 SSS forward (ADR-029 신설)
POST /analyze/retry      → SSS → DCA retry 이미지 수신 + 기업 SSS forward (ADR-029 신설)
```

### 이유

```
~~스캔 트리거는 별도 엔드포인트 두지 않음~~  (ADR-031에서 /scan-queue 신설)
  ~~→ 딜레이 로직은 내부 비즈니스 로직으로 캡슐화~~
  ~~→ /motion/event 수신만으로 흐름 자동 시작~~

set-position vs move 분리 (유지)
  → 기준점(절대 좌표) 이동 / 현재 위치 기준(상대 좌표) 이동 의미가 달라
    한 엔드포인트로 합치면 페이로드 분기 부담만 늘어남
```

---

## 결정 2. 호출 주체 분리

### 결정

~~**AI 추론 서버 → /motion/event 1개, 기업 분석 서버 → 나머지 4개**~~ (ADR-031/033 변경)

**현행 (ADR-031/033 반영)**
```
AI 서버
  → POST /event/access  (PLOTTER_ENTER/EXIT 이벤트, ADR-033)
  → POST /scan-queue    (스캔 섹션 목록 등록, ADR-031)

기업 분석 서버(SSS)
  → POST /shot-image, POST /move, POST /set-position, GET /get-position
  → POST /analyze/overview, POST /analyze/retry  (스캔 루프 주도, ADR-029)
```

~~```~~
~~AI 추론 서버~~
~~  → POST /motion/event 만 호출~~
~~  → "모션이 감지됐다"는 신호만 보내고, 후속 처리는 Device Control 내부~~
~~```~~

### 이유

```
권한·신뢰 경계 분리
  → AI 추론 서버는 "이벤트 발신자"
  → 기업 분석 서버는 "명령 실행자"
  → 두 클라이언트의 호출 가능 엔드포인트가 겹치지 않아야 보안 명확

페이로드 단순화
  → 호출 주체별로 엔드포인트가 분리되면 인증·검증 정책 단순
```

---

## 결정 3. 내부 비즈니스 로직 — 딜레이·스캔·결과 송신

> **ADR-029에서 스캔 루프 주체가 기업 SSS로 변경됨. 아래 2~3 항목은 폐기.**

### 결정 (초안 — 일부 폐기됨)

~~**/motion/event 수신을 기점으로 내부 상태기계가 자동 진행**~~

```
1. /event/access 수신 (PLOTTER_ENTER/EXIT)
   → person_count Redis 캐시 갱신
   → PLOTTER_EXIT + count==0 → 대기 큐 재개

~~2. 조건 충족~~
~~   → set-position → shot-image 루프 시작~~  (ADR-029 폐기: SSS가 루프 주도)

~~3. 스캔 결과의 next_action 처리~~
~~   → next_action 있음: move → shot-image 반복~~
~~   → next_action 없음: 클라우드 백엔드 POST /internal/scan/result 전송~~
   (ADR-029: DCA는 SECTION_FINISH 시에만 결과 전송. 루프 자체는 SSS 주도)

4. /scan-queue 수신 시: 순서대로 goto_sec + sleep(5.0) 후 SSS 역호출 대기
```

### 이유

```
ADR-014 정책의 단일 구현 지점 (유지)
  → 딜레이/인원 캐시 로직이 Device Control 내부에만 존재

~~스캔 트리거를 외부 노출하지 않음~~ (ADR-031로 /scan-queue 노출)
  → SSS가 /shot-image, /move, /analyze/overview 역호출로 루프 주도 (ADR-029/039)
```

---

## 결정 4. Mock 레이어 — 인터페이스 추상화

### 결정

**MQTT 발행, Jetson 응답, 기업 분석 서버 응답을 인터페이스로 추상화**

```
구성요소
  → MqttPublisher 인터페이스
  → JetsonClient 인터페이스
  → AnalysisServerClient 인터페이스

개발 환경
  → 각 인터페이스의 Mock 구현체로 대체
  → MQTT 브로커/Jetson/분석 서버 없이도 단독 실행 가능
```

### 이유

```
온프레미스 인프라 의존도 격리
  → 개발자 PC에서 통합 테스트 가능
  → CI에서도 동일 코드로 실행 가능

배포 환경 전환 단순화
  → 환경변수 + DI 만으로 Mock ↔ Real 전환
```

---

## 결정 5. 배포 환경 분리

### 결정

**Device Control API + MQTT + Jetson 은 온프레미스, FastAPI 백엔드는 클라우드 — 분리 유지**

```
온프레미스 노드
  → Device Control API (FastAPI 서버, 별도 인스턴스)
  → MQTT 브로커
  → Jetson (모션 추론)

클라우드 노드
  → FastAPI 백엔드 본체 (현 EC2)
  → MongoDB / MySQL / Redis

연결
  → Device Control → 클라우드 백엔드: HTTPS POST /internal/scan/result
  → 환경변수로 MQTT 브로커 호스트 분리 (코드 변경 없이 전환)
```

### 이유

```
배포·확장 단위 불일치
  → Device Control은 현장 노드 단위로 늘어남 (sites 추가 시)
  → 클라우드 백엔드는 단일 인스턴스 또는 수평 확장
  → 같은 프로세스에 두면 배포 빈도/책임 경계가 섞임

장애 격리
  → 클라우드 장애 시에도 Device Control은 로컬 큐로 버퍼링 가능 (Post-MVP)
  → 반대도 성립
```

---

## 결정 6. S3 이미지/영상 저장 — 미확정

### 결정

**S3 업로드는 추후 추가 가능성 있음 — 현재 미확정**

```
현재 범위
  → /shot-image 응답은 JPEG 바이너리 그대로 반환
  → 저장 의무 없음 (호출자가 처리)

추후 검토 항목
  → 위반 발생 시 증거 이미지 보관
  → AI 학습용 영상 수집
```

### 이유

```
현 단계 가치 불확실
  → 위반 검증 워크플로 / 학습 파이프라인이 명확해진 시점에 도입
  → 지금 고정하면 스토리지 비용/보존 정책 결정 부담만 발생
```

---

## 거부된 방향

```
별도 트리거 엔드포인트 (/scan/start 등)
  → 딜레이 로직이 외부에 노출 → ADR-014 정책 일관성 깨짐
  → 외부에서 강제 트리거 가능 → 의도치 않은 스캔

기존 클라우드 백엔드에 통합
  → 온프레미스/클라우드 분리 필요 (배포 단위 다름)
  → 장애 격리/네트워크 토폴로지 측면 불리
```

---

## 의존 사항

| 항목 | 내용 | 담당 |
|---|---|---|
| ADR-014 딜레이 정책 | 내부 비즈니스 로직에 반영 | 본 ADR과 정합 유지 |
| ADR-015 플로터-Section 매핑 | Section 단위 타이머 관리 | 본 ADR과 정합 유지 |
| 기업 분석 서버 페이로드 합의 | SlotResult.expiry_date / slot_depth 구조 | 분석 서버 측 |
| MQTT 브로커 인프라 | 온프레미스 노드 구성 | HW/Infra |
| Mock 구현체 | 개발/CI 환경용 | BE |
