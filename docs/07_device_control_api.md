# Device Control API 명세

> 문서 유형: 내부 개발용
> 대상: HW 담당자, 백엔드 개발자
> 위치: On-Premise (FastAPI)
> 연관 문서: 02_시스템_아키텍처.md, 03_기능_명세.md (F-028, H-002)
> 실제 구현 시 FastAPI 자동 생성 Swagger로 대체

---

## 개요

Device Control API는 On-Premise에 위치한 FastAPI 서버다. 아래 역할을 담당한다.

- Motion Inference PC로부터 Activity Detected 이벤트를 수신
- Jetson에 MQTT 명령을 발행하여 플로터 이동 제어
- RGB Camera 촬영 트리거 및 이미지 수신
- Depth Anything V2 추론 결과(Depth Map) 수신
- 왜곡 보정(호모그래피) 처리
- Analysis Server로 이미지 전송 및 next_action 수신
- 재고 변화 데이터를 AWS Backend API로 POST (Nginx 경유)
- JPEG 이미지 및 Depth Map을 S3에 직접 업로드
- Prometheus Pushgateway로 장비 텔레메트리 Push
- Jetson Z축 위치 정보 관리

---

## 좌표계 정의

플로터는 X/Y/Z 3축으로 이동하며 모든 단위는 **실제 물리 세계 mm**를 사용한다.

> 모터 스텝 → mm 변환은 캘리브레이션으로 확정한다.
> `실제 거리(mm) = 모터 스텝 수 × 스텝당 이동거리(mm)`

### 축 정의

| 축 | 방향 | 원점(0) | 설명 |
|---|---|---|---|
| X축 | 좌우 | 선반 왼쪽 끝 | 오른쪽으로 이동할수록 증가 |
| Y축 | 상하 | 선반 상단 | 아래로 이동할수록 증가 |
| Z축 | 깊이 | 선반 앞면 | 카메라가 멀어질수록 증가 |

### 축 범위 (하드웨어 캘리브레이션 후 확정)

| 축 | 최솟값 | 최댓값 | 최적 촬영 거리 | 비고 |
|---|---|---|---|---|
| X축 | 0mm | HW 팀 측정 후 확정 | — | 선반 너비에 따라 Section별로 다름 |
| Y축 | 0mm | HW 팀 측정 후 확정 | — | 선반 높이에 따라 Section별로 다름 |
| Z축 | HW 팀 측정 후 확정 | HW 팀 측정 후 확정 | HW 팀 테스트 후 확정 | 카메라 최소 이격거리, 레일 최대 길이, Depth Anything V2 최적 거리 |

> 아래 값은 HW 팀 실물 선반/플로터 제작 완료 후 측정하여 MySQL에 등록한다.
> - Z축 최소값: 카메라 렌즈 보호를 위한 물리적 최소 이격거리
> - Z축 최대값: Z축 레일 최대 이동 길이
> - Z축 최적값: Depth Anything V2 정확도가 가장 높은 촬영 거리
> - X/Y축 최댓값: 실물 선반 치수 측정 후 Section별로 등록
> - 각 Section 시작점 좌표: `/set-position` 기준값으로 MySQL에 저장

---

## 공통 사항

### Base URL
```
http://localhost:8001
```

> On-Premise 내부 통신이므로 HTTP 사용. AWS → On-Premise 인바운드 포트는 노출하지 않는다.

### 인증
Analysis Server와의 통신은 API Key 기반 인증을 사용한다.

```
X-API-Key: {api_key}
```

### 공통 응답 형식

**성공**
```json
{
  "success": true,
  "data": { ... },
  "message": null
}
```

**실패**
```json
{
  "success": false,
  "data": null,
  "message": "에러 메시지"
}
```

---

## 1. 플로터 이동 제어

---

### POST /move
**현재 위치 기준 미세 이동**

Analysis Server의 `next_action` + `next_action_mm` 응답을 받아 플로터를 현재 위치 기준으로 이동시킨다. 모든 거리값은 실제 물리 세계 mm 단위다.

> `set-position`과의 차이: `/move`는 현재 위치 기준 상대 이동. `/set-position`은 기준점으로 절대 이동.
> 이동 후 좌표가 축 범위를 벗어나면 400 에러를 반환하고 이동하지 않는다.

**Request**
```json
{
  "direction": "LEFT",
  "distance_mm": 80
}
```

**direction 목록**

| 값 | 축 | 설명 |
|---|---|---|
| `LEFT` | X축 | 왼쪽 이동 (X 감소) |
| `RIGHT` | X축 | 오른쪽 이동 (X 증가) |
| `UP` | Y축 | 위쪽 이동 (Y 감소) |
| `DOWN` | Y축 | 아래쪽 이동 (Y 증가) |
| `FORWARD` | Z축 | 선반 방향 전진 (Z 감소) |
| `BACKWARD` | Z축 | 선반 반대 방향 후진 (Z 증가) |

**Response 200**
```json
{
  "success": true,
  "data": {
    "position": {
      "x_mm": 120,
      "y_mm": 0,
      "z_mm": 450
    },
    "moved_mm": 80,
    "direction": "LEFT"
  }
}
```

**Response 400 — 범위 초과**
```json
{
  "success": false,
  "data": {
    "requested_position": {
      "x_mm": -10,
      "y_mm": 0,
      "z_mm": 450
    },
    "axis": "X",
    "min_mm": 0,
    "max_mm": 1200
  },
  "message": "X축 범위 초과: 요청 위치(-10mm)가 허용 범위(0~1200mm)를 벗어났습니다"
}
```

---

### POST /set-position
**기준 위치로 절대 이동**

촬영 시작 전 해당 Section 시작점으로 초기 진입할 때만 사용한다. `HOME`, `SECTION` 등 사전 정의된 기준 위치로 이동한다.

**Request**
```json
{
  "position": "SECTION",
  "section_id": "sec_A1"
}
```

**position 목록**

| 값 | 설명 |
|---|---|
| `HOME` | 플로터 초기 위치 (대기 위치) |
| `SECTION` | 특정 Section 시작점 (`section_id` 필수) |

**Response 200**
```json
{
  "success": true,
  "data": {
    "position": {
      "x_mm": 0,
      "y_mm": 0,
      "z_mm": 450
    },
    "target_position": "SECTION",
    "section_id": "sec_A1"
  }
}
```

---

### GET /get-position
**현재 플로터 위치 조회**

Jetson으로부터 현재 x/y/z 좌표를 반환한다.

**Response 200**
```json
{
  "success": true,
  "data": {
    "x_mm": 120,
    "y_mm": 0,
    "z_mm": 450,
    "is_moving": false,
    "last_updated_at": "2026-05-01T14:23:00Z"
  }
}
```

---

## 2. 촬영 및 분석

---

### POST /shot-image
**현재 위치 촬영 및 Depth Map 생성**

RGB Camera로 선반을 촬영하고 Jetson에서 Depth Anything V2로 Depth Map을 생성한다. 왜곡 보정(호모그래피)을 적용한 후 이미지와 Depth Map을 S3에 업로드한다.

**Request**
```json
{
  "scan_id": 101,
  "shot_type": "before",
  "slot_id": "A-3",
  "section_id": "sec_A1"
}
```

**shot_type 목록**

| 값 | 설명 |
|---|---|
| `before` | 접근 확정 전 기준 이미지 |
| `after` | 이탈 확정 후 비교 이미지 |
| `patrol` | 정기 순찰 촬영 (H-003) |

**Response 200**
```json
{
  "success": true,
  "data": {
    "scan_id": 101,
    "shot_type": "before",
    "image_url": "s3://bucket/site_001/scan_101_before.jpg",
    "depth_map_url": "s3://bucket/site_001/scan_101_depth.png",
    "z_position_mm": 450,
    "captured_at": "2026-05-01T14:23:00Z"
  }
}
```

> 왜곡 보정(호모그래피)은 이미지 저장 전 Device Control API 내부에서 처리한다. Analysis Server와 Backend API는 항상 보정된 이미지를 수신한다.

---

### POST /analyze
**Analysis Server로 이미지 전송 및 결과 수신**

촬영된 이미지를 Analysis Server로 전송하고 바코드 인식 결과와 next_action을 수신한다.

**Request**
```json
{
  "scan_id": 101,
  "section_id": "sec_A1",
  "frame_id": 0,
  "image_url": "s3://bucket/site_001/scan_101_before.jpg",
  "mode": "overview",
  "x_mm": 120,
  "y_mm": 0,
  "z_mm": 450
}
```

**mode 목록**

| 값 | 설명 |
|---|---|
| `overview` | 전체 슬롯 스캔 |
| `retry` | 특정 item 재시도 (`target_item_id` 필수) |

**retry 요청 시 추가 필드**
```json
{
  "scan_id": 101,
  "section_id": "sec_A1",
  "frame_id": 0,
  "image_url": "s3://...",
  "mode": "retry",
  "target_item_id": 2,
  "retry_count": 1,
  "overview_x_mm": 0,
  "overview_y_mm": 0,
  "overview_z_mm": 450
}
```

**overview 응답 200**
```json
{
  "success": true,
  "data": {
    "scan_id": 101,
    "mode": "overview",
    "section_id": "sec_A1",
    "frame_id": 0,
    "next_action": "SECTION_FINISH",
    "next_action_mm": 0,
    "reason": "section_completed",
    "target_item_id": null,
    "retry_target_ids": [],
    "detected_item_count": 36,
    "read_success_count": 34,
    "read_fail_count": 2,
    "items": [
      {
        "item_id": 1,
        "sku": null,
        "barcode": "0075300094713",
        "ocr_text": "ABC-123 EXP 2026-08-30",
        "expiry_date": "2026-08-30",
        "read_success": true,
        "read_method": "barcode",
        "quantity": 1
      },
      {
        "item_id": 2,
        "sku": null,
        "barcode": null,
        "ocr_text": null,
        "expiry_date": null,
        "read_success": false,
        "read_method": null,
        "quantity": 1,
        "reason": "read_failed"
      }
    ]
  }
}
```

**retry 응답 200**
```json
{
  "success": true,
  "data": {
    "scan_id": 101,
    "mode": "retry",
    "section_id": "sec_A1",
    "target_item_id": 2,
    "next_action": "MOVE_BACK",
    "next_action_mm": 30,
    "reason": "retry_completed_return_to_overview",
    "read_success": true,
    "item": {
      "item_id": 2,
      "sku": null,
      "barcode": "0075300094713",
      "ocr_text": "ABC-123 EXP 2026-09-10",
      "expiry_date": "2026-09-10",
      "read_success": true,
      "read_method": "ocr",
      "quantity": 1
    }
  }
}
```

> `next_action`이 `RETRY`이면 `/analyze` retry 모드로 재시도.
> `next_action`이 `SECTION_FINISH`이면 스캔 완료 → `/submit` 호출.
> `MOVE_*` 계열이면 `/move` 후 `/analyze` 반복.

---

### POST /submit
**최종 스캔 결과를 Backend API로 전송**

SECTION_FINISH 수신 후 누적된 items 전체와 Depth 데이터를 AWS Backend API로 POST한다. Nginx를 경유한다.

**Request**
```json
{
  "scan_id": 101,
  "site_id": "site_001",
  "zone_id": "zone_A",
  "section_id": "sec_A1",
  "detected_item_count": 36,
  "read_success_count": 34,
  "read_fail_count": 2,
  "items": [
    {
      "item_id": 1,
      "sku": null,
      "barcode": "0075300094713",
      "ocr_text": "ABC-123 EXP 2026-08-30",
      "expiry_date": "2026-08-30",
      "read_success": true,
      "read_method": "barcode",
      "quantity": 1
    }
  ],
  "slot_depth": [
    {
      "item_id": 1,
      "depth_map_url": "s3://...",
      "z_position_mm": 450
    }
  ],
  "image_before_url": "s3://bucket/site_001/scan_101_before.jpg",
  "image_after_url": "s3://bucket/site_001/scan_101_after.jpg"
}
```

**Response 200**
```json
{
  "success": true,
  "data": {
    "scan_id": 101,
    "submitted_at": "2026-05-01T14:25:00Z"
  }
}
```

---

## 3. 이벤트 수신

---

### POST /events/activity-detected
**Motion Inference PC로부터 선반 접근 확정 이벤트 수신**

Motion Inference PC가 선반 접근을 확정하면 이 엔드포인트로 이벤트를 전달한다. Device Control API는 이를 받아 플로터 제어 루프를 시작한다.

**Request**
```json
{
  "site_id": "site_001",
  "zone_id": "zone_A",
  "section_id": "sec_A1",
  "event_type": "access_confirmed",
  "confirmed_at": "2026-05-01T14:22:50Z"
}
```

**event_type 목록**

| 값 | 설명 |
|---|---|
| `access_confirmed` | 선반 접근 확정 → Before 촬영 트리거 |
| `exit_confirmed` | 이탈 확정 → After 촬영 트리거 |

**Response 200**
```json
{
  "success": true,
  "data": {
    "scan_id": 101,
    "status": "scan_started"
  }
}
```

---

## 4. 상태 조회

---

### GET /status
**Device Control API 전체 상태 조회**

Prometheus Pushgateway로 Push하기 전 내부 상태를 확인한다.

**Response 200**
```json
{
  "success": true,
  "data": {
    "api_status": "online",
    "mqtt_connected": true,
    "camera_connected": true,
    "jetson": {
      "status": "online",
      "temperature_c": 55.1,
      "memory_usage_pct": 72.4,
      "current_position": {
        "x_mm": 120,
        "y_mm": 0,
        "z_mm": 450
      }
    },
    "rgb_camera": {
      "status": "online",
      "last_shot_at": "2026-05-01T14:23:00Z"
    },
    "last_updated_at": "2026-05-01T14:23:05Z"
  }
}
```

---

### GET /metrics
**Prometheus Pull용 메트릭 엔드포인트**

> 현재 설계에서는 Pushgateway 방식으로 확정되어 이 엔드포인트는 내부 참조용이다.
> Prometheus exposition 포맷으로 응답한다.

**Response 200 (text/plain)**
```
# HELP device_control_mqtt_connected MQTT 연결 상태
# TYPE device_control_mqtt_connected gauge
device_control_mqtt_connected 1

# HELP jetson_temperature_celsius Jetson 온도
# TYPE jetson_temperature_celsius gauge
jetson_temperature_celsius 55.1

# HELP jetson_memory_usage_percent Jetson 메모리 사용률
# TYPE jetson_memory_usage_percent gauge
jetson_memory_usage_percent 72.4

# HELP rgb_camera_connected RGB 카메라 연결 상태
# TYPE rgb_camera_connected gauge
rgb_camera_connected 1
```

---

## 5. 제어 루프 흐름

Analysis Server와의 전체 제어 루프를 정리한다.

```
Motion Inference PC
    ↓ POST /events/activity-detected (access_confirmed)
Device Control API
    ↓ POST /set-position (Section 시작점)

[Before 스캔]
    ↓ POST /shot-image (shot_type: before)
    ↓ POST /analyze (mode: overview)
    ↓ next_action 분기
      ├── MOVE_* → POST /move → POST /shot-image → POST /analyze 반복
      ├── RETRY  → 대상 위치 이동 → POST /shot-image → POST /analyze (mode: retry)
      │           retry 완료 후 overview 위치 복귀 → POST /analyze 재개
      └── SECTION_FINISH → Before 스캔 완료

Motion Inference PC
    ↓ POST /events/activity-detected (exit_confirmed)
Device Control API

[After 스캔]
    ↓ POST /set-position (Section 시작점 복귀)
    ↓ POST /shot-image (shot_type: after)
    ↓ POST /analyze (mode: overview)
    ↓ next_action 분기
      ├── MOVE_* → POST /move → POST /shot-image → POST /analyze 반복
      ├── RETRY  → 대상 위치 이동 → POST /analyze (mode: retry) → 복귀
      └── SECTION_FINISH → After 스캔 완료
    ↓ POST /submit → Nginx → Backend API (전체 items + Depth 전송)
    ↓ POST /set-position (HOME, 대기 위치 복귀)
```

---

## 6. MQTT 토픽 구조

Jetson과의 내부 통신에 사용하는 MQTT 토픽이다.

| 토픽 | 방향 | 설명 |
|---|---|---|
| `{site_id}/motor/cmd` | Device Control API → Jetson | 모터 이동 명령 |
| `{site_id}/motor/status` | Jetson → Device Control API | 모터 상태 응답 |
| `{site_id}/camera/trigger` | Device Control API → Jetson | 촬영 트리거 |
| `{site_id}/camera/result` | Jetson → Device Control API | JPEG + Depth Map |

> QoS 레벨: 1 (at least once)
> 브로커: 로컬 Mosquitto

---

## 추후 고려사항

- **재시도 로직**: Analysis Server 응답 타임아웃 시 재시도 횟수 및 간격 정의 필요
- **동시성 처리**: 여러 Zone에서 동시 접근 이벤트 발생 시 큐(Queue) 처리 방식 정의 필요
- **정기 순찰 스케줄러**: H-003 구현 시 `/shot-image` (shot_type: patrol) 자동 호출 스케줄러 추가