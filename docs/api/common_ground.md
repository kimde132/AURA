# AURA 시스템 공통 기반 문서

> 대상: 백엔드 / AI / 기업 분석 서버 / 하드웨어 전체 팀
> 목적: 모든 팀이 공유해야 하는 용어, 식별자 체계, 공간 구조, 통신 흐름을 정의합니다.
> 이 문서를 먼저 읽고 각 팀별 API 명세서를 참조하세요.
> 최종 확정 기준: ADR-027 (2026-05-13)

---

# 1. 시스템 한 줄 요약

```text
고정 카메라가 사람의 플로터 접근을 감지하면
플로터가 해당 구획으로 이동하여 촬영하고
기업 분석 서버가 재고를 판독하여
클라우드 백엔드가 재고 현황을 갱신한다
```

---

# 2. 공간 계층 구조

모든 팀이 동일한 공간 개념을 사용해야 합니다.

```text
Site (현장)
 └── Zone (물리 구역, 예: 창고 A동)
      └── Section (선반 구획, 재고 관리 최소 단위)
           └── Batch (동일 SKU의 유통기한 단위)
```

| 개념 | 정의 | 비고 |
| --- | --- | --- |
| **Site** | 서비스가 운영되는 현장 전체 | MVP: 병원 창고 1개 |
| **Zone** | 고정 카메라 1대가 커버하는 물리 구역 | 논리적 공간 단위 |
| **Section** | 선반 내 세부 구획 | 스캔/재고/타이머 최소 단위 |
| **Batch** | 동일 SKU의 유통기한 묶음 | 재고 수량 관리 단위 |

제거된 개념:
```text
Slot  → 제거됨 (ADR-020). Section이 최소 단위
Rack  → 미도입. plotters ↔ sections 매핑으로 대체
```

---

# 3. 장비 구조

```text
플로터(Plotter) 1대 = 선반 가구 + 이동 장치 + 카메라의 결합 Unit
플로터 1대           → Section 여러 개 담당 (N:M 매핑)
Section 1개          → 플로터 여러 대 가능 (대형 현장)
```

| 장비 | 역할 | 위치 |
| --- | --- | --- |
| **고정 카메라** | Zone 전체 촬영, 사람 진입/이탈/모션 감지 | 천장·벽면 고정 |
| **플로터** | 선반+이동장치+카메라 결합 Unit. plotter_id로 식별. UI에서는 "선반"으로 표시 | 현장 고정 |
| **플로터 카메라** | 선반 전면 근접 촬영, 재고/바코드/OCR 인식 | 플로터에 장착 |
| **Jetson** | 플로터 모터 제어, 카메라 촬영 실행 | 플로터 내장 |

---

# 4. 식별자 체계

모든 팀이 동일한 식별자를 사용해야 합니다. 임의로 변경하지 마세요.

| 식별자 | 형식 | 예시 | 사용 주체 |
| --- | --- | --- | --- |
| `site_id` | string | `site-001` | 클라우드 백엔드 내부 |
| `zone_id` | string | `zone-A` | 클라우드 백엔드 내부 |
| `section_id`   | integer | `1`, `2`       | 전체 팀 공통 (DB PK, int) |
| `section_code` | string  | `S-1`, `S-2`   | AI 서버 (calibration.json 기준, 영상 임베딩용) |
| `section_no`   | integer | `1`, `2`       | 임베디드, Device Control API (goto_sec.num) |
| `section_name` | string  | `의약품 1구역` | 화면 표시용 |
| `camera_id`    | string  | `camera-001`   | AI 서버, Device Control API |
| `plotter_id`   | string  | `plotter-001`  | AI 서버, Device Control API |
| `scan_id`      | integer | `101`          | Device Control API, 기업 분석 서버 |
| `item_id`      | string  | 분석 서버 부여 | 기업 분석 서버, Device Control API |

**식별자별 주의사항:**

```text
site_id / zone_id
  → 클라우드 백엔드가 내부적으로 관리
  → AI 서버, 기업 분석 서버는 직접 사용하지 않음
  → camera_id + plotter_id 기반으로 클라우드가 자동 매핑

camera_id / plotter_id
  → 명명 규칙: {타입}-{숫자} (예: camera-001, plotter-001) (ADR-032)

camera_id
  → 고정 카메라 식별자 (플로터 카메라 아님)
  → AI 서버가 환경변수로 보유

plotter_id
  → 선반/플로터 식별자
  → AI 서버가 calibration.json 픽셀 영역 기반으로 결정
  → settings-sync로 수신한 section_mappings로 section_code → section_id 변환

roi_id
  → AI 서버 내부 전용. camera_roi_mappings의 pixel 영역으로 대체됨
  → 외부 API로 전달하지 않음

section_id
  → int 타입. DB PK. 전 레이어 int 통일 (ADR-028/030)

section_code
  → AI 서버 calibration.json 기준 "S-1", "S-2" 형태 (대문자) (ADR-032)

item_id
  → 기업 분석 서버가 스캔 응답에서 감지 항목마다 부여하는 임시 ID
  → 스캔 세션 내에서만 유효 (영구 키 아님)
  → retry 시 재촬영 대상 지정에 사용
```

---

# 5. 전체 시스템 통신 흐름

```text
온프레미스 (현장 로컬)
──────────────────────────────────────────────────────────
[고정 카메라]
    │ 영상 스트림
    ▼
[AI 서버 (YOLO + MediaPipe)]
    │ 사람 감지 / 플로터 영역 진입 감지
    │ POST /event/access       (이벤트 + 인원수)
    │ POST /scan-queue         (탐색할 section 목록)
    ▼
[Device Control API :8001]
    │ 이벤트 relay / 큐 관리 / 인원 상태 캐시
    │                          ┌── POST /events/access  (relay)
    │ HTTPS ──────────────────▶│ 클라우드 백엔드
    │                          └── POST /internal/scan/result (스캔 결과)
    │ MQTT
    ▼
[Jetson + 플로터]
    │ 모터 이동 / 카메라 촬영
    │ JPEG 이미지
    ▼
[기업 분석 서버]
    │ OCR / 바코드 판독 / next_action 결정
    │ POST /move, /set-position, /shot-image, retry
    └──────────────────────────────────────────────▶ Device Control API

클라우드 (AWS EC2 k14s302.p.ssafy.io)
──────────────────────────────────────────────────────────
[nginx :443]
    ▼
[FastAPI 백엔드 :8000]
    │ 재고 반영 / 이벤트 저장 / 알림 발송
    ├── MongoDB (이벤트, 스캔 결과, 알림)
    ├── MySQL   (sections, SKU, 사용자)
    └── Redis   (캐시, 중복 방지)
         │
         ▼ Change Stream
    [Socket.io] ──▶ [Web Dashboard]

AI 서버 ──▶ nginx ──▶ 클라우드 백엔드  (settings-sync, 직접 통신)
```

---

# 6. 각 팀 담당 범위

| 팀 | 구현 담당 | 호출하는 API | 호출받는 API |
| --- | --- | --- | --- |
| **백엔드 (우리)** | FastAPI 백엔드, Device Control API | - | POST /events/access, POST /internal/scan/result, POST /api/v1/internal/ai/settings-sync |
| **AI 서버** | AI 추론, 감지 로직, 캐시 DB | POST /event/access, POST /scan-queue, POST /api/v1/internal/ai/settings-sync | - |
| **기업 분석 서버** | OCR/바코드 판독, 스캔 루프 주도 | POST /move, POST /set-position, POST /shot-image, POST /analyze/overview, POST /analyze/retry | POST /analyze/overview, POST /analyze/retry |
| **하드웨어** | Jetson, 플로터 모터, 카메라 | - | MQTT plotter/cmd |

---

# 7. API 문서 목록

각 팀은 아래 문서를 참조하세요.

| 문서 | 대상 팀 | 내용 |
| --- | --- | --- |
| `docs/api/ai_api_spec_final.md` | AI 서버 ↔ Device Control API | /event/access, /scan-queue, settings-sync |
| `docs/api/08_enterprise_integration_spec.md` | 기업 분석 서버 ↔ Device Control API | /move, /set-position, /shot-image, /analyze/* |
| `docs/project/04_api_endpoints.md` | 전체 | 클라우드 백엔드 전체 엔드포인트 |

---

# 8. 용어 통일

팀마다 다르게 부르는 용어를 통일합니다.

| 통일 용어 | 사용하지 않는 표현 | 설명 |
| --- | --- | --- |
| **플로터 (Plotter)** | rack, 랙, 선반, 장비, 로봇 | 선반+이동장치+카메라 결합 Unit. 코드: plotter_id. UI 표시: 선반(Shelf) |
| **Section** | slot, 구획, 칸 | 선반 내 세부 구획 (재고 최소 단위) |
| **고정 카메라** | 천장 카메라, IP 카메라 | Zone 감시용 카메라 |
| **플로터 카메라** | 이동 카메라, RGB 카메라 | 플로터에 장착된 촬영 카메라 |
| **기업 분석 서버** | 분석 서버, AI 서버 | 기업이 제공하는 OCR/바코드 판독 서버 |
| **AI 서버** | 추론 서버, 감지 서버 | 우리 팀이 구현하는 고정 카메라 추론 서버 |
| **스캔 세션** | 스캔, 촬영 세션 | 플로터가 한 번 순회하는 단위 |

> **"선반(Shelf)"은 UI 표시 전용 표현입니다.**
> 코드/DB/API에서는 반드시 `plotter_id`를 사용하세요.
> 문서 작성 시 혼용하지 마세요.

---

# 9. 공통 규칙

## 9-1. timestamp

```text
모든 API의 timestamp는 UTC ISO 8601 형식을 사용합니다.
예: "2026-05-13T06:30:00Z"

AI 서버: 로컬 캐시 DB의 timezone 설정 기준으로 UTC 변환 후 전송
기업 분석 서버: UTC 기준 전송
클라우드 백엔드: UTC 저장, 화면 표시 시 site.timezone 기준 변환
```

## 9-2. 응답 구조

```text
클라우드 백엔드 API (FastAPI)
  { "success": true, "data": {...}, "message": null }

Device Control API ↔ AI 서버 / 기업 분석 서버 구간
  { "status": "success"|"fail", "message": "..." }
```

## 9-3. 인원 상태 판단 주체

```text
AI 서버가 고정 카메라 기준으로 인원수를 계산하여 전달
Device Control API가 전달받은 값을 내부 캐시에 보관
모든 장비 제어 요청(set-position / move / shot-image / retry) 시
Device Control API가 캐시 기준으로 이동 가능 여부 자체 판단
```

## 9-4. camera_id → zone_id 매핑

```text
AI 서버는 zone_id를 직접 알지 않습니다.
camera_id + plotter_id → camera_roi_mappings 테이블 → zone_id / section_id
매핑은 클라우드 백엔드 또는 Device Control API에서 처리합니다.
```

---

# 10. 미확정 항목 (전체 팀 협의 필요)

| 항목 | 내용 | 관련 팀 |
| --- | --- | --- |
| `plotter_id` 명명 규칙 | `plotter-01` 형식 확정 필요 | AI / Device Control |
| `camera_id` 명명 규칙 | `fixed-camera-01` 형식 확정 필요 | AI / Device Control |
| `section_id` vs `section_no` | 기업 분석 서버와 우리 시스템 간 매핑 기준 | 백엔드 / 기업 분석 서버 |
| AI 서버 캐시 저장 방식 | SQLite vs 메모리 캐시 | AI |
| snap 이미지 전송 방식 | MQTT 바이너리 / HTTP multipart / 공유 파일시스템 | HW / Device Control |