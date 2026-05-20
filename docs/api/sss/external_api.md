# SSS (Section Scan Server) External API

> 외부 기업이 제공하는 분석 서버 API. DCA가 multipart/form-data로 호출하고 next_action을 받아 motion 루프를 돌린다.
> 본 문서는 우리 측 호출자(DCA) 관점의 컨트랙트 정리이며, 기업 측 공식 스펙이 별도로 존재할 경우 그쪽이 정본이다.

## 1. 메타

### Base URL
환경변수 `SSS_MODE` (또는 `SSS_BASE_URL` override).

| mode | URL | 용도 |
|---|---|---|
| `local` (디폴트) | `http://52.78.20.134:9000` | 우리가 운영하는 GPU EC2 — 실질 운영 |
| `enterprise` | `http://paymentinapp.iptime.org:9000` | 기업 측 서버 — 불안정 |

코드 위치: `onpremise/embedded/device_control_api/app/real/analysis_server_real.py:33-47`

### 호출자
- DCA `motion_service.execute_analyze_overview` / `execute_analyze_retry` → `AnalysisServerReal.analyze_overview/retry`
- 코드 위치: `onpremise/embedded/device_control_api/app/services/motion_service.py:75-172`

### 통신 규약
- HTTP `POST`, `Content-Type: multipart/form-data`
- 타임아웃: 60초 (`_HTTP_TIMEOUT`)
- 인증: 없음 (내부망 가정)
- 응답: JSON. 모든 form 필드는 string으로 전송 (DCA가 `str()` 캐스팅 후 전달)
- None 값인 선택 필드는 form에 **포함하지 않음** (SSS 선택 필드 생략 규칙)

### 엔드포인트 목록
| 메서드 | 경로 | 용도 |
|---|---|---|
| POST | `/analyze/overview` | 섹션 도착 후 overview 촬영 이미지 분석. next_action 반환 |
| POST | `/analyze/retry` | 특정 item 재촬영 결과 분석. next_action 반환 |

ADR-031에 따라 `/set-position`은 SSS 소속이 아니며 DCA 측 엔드포인트로 분리되었다. SSS는 위 두 개만 제공한다.

---

## 2. POST `/analyze/overview`

### 2-1. Request (multipart/form-data)

| 필드 | 타입 | 필수 | DCA가 보내는 값 | 비고 |
|---|---|---|---|---|
| `scan_id` | string | ✅ | DCA scan_id를 `str()` 변환 | int 통일이지만 SSS 인터페이스는 string |
| `section_id` | string | ✅ | DB `section_id`를 `str()` 변환 | DB는 INT, SSS 인터페이스는 string |
| `frame_id` | string | ✅ | DCA frame 카운터(1-based)를 `str()` 변환 | 매 `snap` 성공마다 +1, RETRY 시 증가 없음 |
| `image` | binary (file) | ✅ | jetson `shot_image()`의 JPEG 바이너리 | filename: `image.jpg`, content-type: `image/jpeg` |
| `x_mm` | string(number) | ⬜ | plotter 현재 X | None이면 미전송 |
| `y_mm` | string(number) | ⬜ | plotter 현재 Y | None이면 미전송 |
| `z_mm` | string(number) | ⬜ | plotter 현재 Z (overview는 보통 30mm) | None이면 미전송 |
| `camera_id` | string | ⬜ | DCA 환경변수 `CAMERA_ID` | None이면 미전송 |
| `calibration_id` | string | ⬜ | calibration 식별자 | None이면 미전송 |

코드 위치: `onpremise/embedded/device_control_api/app/real/analysis_server_real.py:53-98`

### 2-2. Response (application/json)

스키마는 `AnalysisResponse` pydantic 모델 기준. (`onpremise/embedded/device_control_api/app/models/analysis.py:48-93`)

#### 공통 필드 (모든 mode)

| 필드 | 타입 | 비고 |
|---|---|---|
| `scan_id` | int | 요청 echo (int로 응답) |
| `mode` | `"overview"` \| `"retry"` | 응답 모드 |
| `section_id` | int \| string | 요청 echo. 기업 SSS가 string으로 줄 수 있어 pydantic validator가 int 변환 시도 |
| `frame_id` | int | 요청 echo |
| `next_action` | string | 다음 motion 명령 — 아래 표 참조 |
| `next_action_mm` | float | 이동 거리(mm). 기본 0.0 |
| `reason` | string \| null | next_action 결정 이유 (디버그) |
| `target_item_id` | int \| null | retry 대상 단일 item_id (응답 메타) |

#### `next_action` 값 집합

> **retry 의도는 `next_action` 값이 아니라 `retry_target_ids` 필드로 표현**된다 (ADR-039 §retry 분기 기반).
> SSS는 retry가 필요한 경우에도 `next_action`에는 *어디로 이동해서 재촬영할지*(MOVE_* 또는 SECTION_FINISH)를 반환하고, retry 대상 item_id는 `retry_target_ids: list[int]`에 담는다.
> `next_action == "RETRY"` 값은 정의되지 않으며 실제 SSS 응답에 나타나지 않는다 (샘플 참조).

| 값 | DCA 처리 |
|---|---|
| `SECTION_FINISH` | 섹션 스캔 종료. 집계 후 BE로 scan/result 전송 |
| `MOVE_FRONT` | Z 감소 후 재촬영 + overview 재호출 (Z=0 미만 clamp) |
| `MOVE_BACK` | Z 증가 후 재촬영 + overview 재호출 |
| `MOVE_LEFT` / `MOVE_RIGHT` / `MOVE_UP` / `MOVE_DOWN` | XY 이동 후 재촬영 + overview 재호출 |
| `NEXT_AREA` / `MOVE_RIGHT_SECTION` / `MOVE_UP_SECTION` | XY 이동(+x/+y 방향) 후 재촬영 + overview 재호출 |
| `null` / `""` | `SECTION_FINISH`와 동일 처리 |
| 그 외(미정의값, `"RETRY"` 포함) | DCA가 WARN 로깅 후 `SECTION_FINISH` 강제 처리. 운영 로그에 떴다면 SSS 측 응답 형식 위반이므로 AI 팀 보고 필요. |

재촬영 후 SSS 호출 분기 (DCA `_run_post_recapture_analysis`):
- `retry_target_ids` 비어있음 → `/analyze/overview` 재호출
- `retry_target_ids` 있음 → 각 `target_item_id`별 `/analyze/retry` 호출 (MAX_RETRY=3)

처리 코드: `onpremise/embedded/device_control_api/app/api/v1/scan_queue.py:32-40, 133-238`

#### overview 모드 전용

| 필드 | 타입 | 비고 |
|---|---|---|
| `retry_target_ids` | list[int] | retry 대상 item_id 목록. 비어있지 않으면 DCA가 재촬영 후 `/analyze/retry`로 분기 (ADR-039) |
| `retry_target_column` | int \| null | RETRY 대상 column 인덱스 |
| `detected_item_count` | int | 이번 프레임 감지 총 개수 |
| `read_success_count` | int | 바코드/OCR 읽기 성공 개수 |
| `read_fail_count` | int | 읽기 실패 개수 |
| `items` | list[AnalysisItem] | 전체 아이템 (v1 호환) |
| `confirmed_items` | list[AnalysisItem] | save_status=CONFIRMED (v2) |
| `pending_items` | list[AnalysisItem] | save_status=PENDING (v2) |
| `retry_items` | list[AnalysisItem] | save_status=RETRY_REQUIRED (v2) |
| `skipped_items` | list[AnalysisItem] | save_status=SKIPPED (v2, 저장 생략) |
| `confirmed_count` / `pending_count` / `retry_count` / `skipped_count` | int | 각 분류 개수 |
| `visual_column_summary` | dict \| null | 컬럼 단위 요약 (시각화/통계) |
| `visual_row_summary` | dict \| null | 행 단위 요약 |
| `horizontal_progress` | dict \| null | 다음 frame_window 추정 (`rightmost_success_x2_ratio_in_frame`, `next_frame_window`) |
| `frame_window` | dict \| null | 이번 프레임 윈도우 (`section_x_start_ratio` 등) |

v1과 v2 응답 형식을 둘 다 지원한다. DCA는 `confirmed_items`/`pending_items`/`retry_items`/`skipped_items` 중 하나라도 있으면 v2로 판단해 분류별 저장 (`motion_service.py:231-251`).

#### `AnalysisItem` 스키마

| 필드 | 타입 | 비고 |
|---|---|---|
| `item_id` | int | 필수 |
| `sku_id` | string \| null | **DCA가 sku 매핑 후 채움 — SSS는 반환하지 않음** |
| `barcode` | string \| null | GS1 형식 등 |
| `expiry_date` | string \| null | `YYYY-MM-DD` |
| `read_success` | bool | |
| `read_method` | `"barcode"` \| `"ocr"` \| null | |
| `quantity` | int | 기본 1 |
| `reason` | string \| null | 읽기 결과 이유 |
| `ocr_text` | string \| null | |
| `view_row_index` / `view_col_index` | int \| null | view(촬영창) 기준 위치 |
| `visual_row_index` / `visual_col_index` | int \| null | 시각적 row/col |
| `row_index` / `col_index` | int \| null | 논리적 row/col |
| `center_x_ratio` / `center_y_ratio` | float \| null | 프레임 내 중심 위치 비율 |
| `is_clipped_left/right/top/bottom` | bool | 잘림 여부 |
| `needs_retry` | bool | |
| `retry_count` | int | |
| `save_status` | string \| null | `CONFIRMED` \| `PENDING` \| `RETRY_REQUIRED` \| `SKIPPED` (v2) |
| `save_reason` | string \| null | |
| `column_status` | string \| null | `SAFE_COLUMN` \| `RETRY_COLUMN` \| `CLIPPED_COLUMN` \| `PAST_CLIPPED_COLUMN` |
| `column_reason` | string \| null | |
| `label_bbox` | dict \| null | `{cls_id, cls_name, conf, x1, y1, x2, y2, width, height}` |
| `barcode_bbox` | dict \| null | 동일 구조 |

### 2-3. Response 샘플

| 상황 | 파일 |
|---|---|
| 모두 성공, SECTION_FINISH | [`samples/overview_finish_all_success.json`](samples/overview_finish_all_success.json) |
| 모두 RETRY, MOVE_FRONT 필요 | [`samples/overview_move_front_all_retry.json`](samples/overview_move_front_all_retry.json) |
| 일부 CONFIRMED + 일부 RETRY, MOVE_FRONT 필요 | [`samples/overview_move_front_mixed.json`](samples/overview_move_front_mixed.json) |

> 샘플의 `scan_id`/`section_id`/`frame_id` 값은 swagger UI에서 임의로 입력한 값이며 실제 운영 트래픽 값이 아니다. 컨트랙트 검증용 참고 자료.

---

## 3. POST `/analyze/retry`

### 3-1. Request (multipart/form-data)

| 필드 | 타입 | 필수 | DCA가 보내는 값 | 비고 |
|---|---|---|---|---|
| `scan_id` | string | ✅ | DCA scan_id `str()` | |
| `section_id` | string | ✅ | DB section_id `str()` | |
| `target_item_id` | string | ✅ | overview 응답의 `retry_target_ids[i]` | int → str |
| `retry_count` | string | ✅ | 1-based 시도 횟수 (i+1) | int → str |
| `image` | binary | ✅ | **재촬영 없이 직전 overview 이미지 재사용** | `motion_service`가 동일 image_data 전달 |
| `x_mm` / `y_mm` / `z_mm` | string(number) | ⬜ | retry 시점 plotter 위치 | |
| `camera_id` / `calibration_id` | string | ⬜ | | |
| `overview_x_mm` / `overview_y_mm` / `overview_z_mm` | string(number) | ⬜ | 직전 overview 촬영 시점의 위치 | retry 분기점 추적용 |

코드 위치: `onpremise/embedded/device_control_api/app/real/analysis_server_real.py:100-156`

### 3-2. Response

`AnalysisResponse`와 동일 스키마. 단 retry mode에서는 다음 필드가 의미 있음:

| 필드 | 타입 | 비고 |
|---|---|---|
| `mode` | `"retry"` | |
| `read_success` | bool | retry 결과 성공 여부 |
| `item` | AnalysisItem \| null | 재시도한 단일 item 결과 |
| `next_action` | string | 보통 다음 retry 또는 `SECTION_FINISH`. RETRY 분기 안에서는 motion 이동 명령은 잘 안 옴 |

`items` 필드도 채워서 응답하는 경우가 있으며, DCA는 `items` 리스트를 순회해 저장한다 (`motion_service.py:162-163`).

---

## 4. 에러 처리

### HTTP 레벨
- 4xx/5xx → `httpx.HTTPStatusError` 발생 → `RuntimeError("SSS 응답 오류 status=...")` 변환
- 응답이 JSON이 아닌 경우 → `RuntimeError("SSS 응답 파싱 오류: ...")` 변환
- 코드 위치: `analysis_server_real.py:158-180`

### Application 레벨
- `next_action`이 정의되지 않은 값 → DCA가 WARN 로깅 후 `SECTION_FINISH` 강제 처리
- snap 실패 (jetson 통신 오류) → `_handle_section_finish` 호출 후 종료
- `MAX_ITERATIONS=20`(`scan_queue.py:25`) 초과 → 강제 종료

### 타임아웃 정책
- HTTP 60초 (`_HTTP_TIMEOUT`)
- 분석 자체가 오래 걸리는 경우(특히 enterprise 모드) 빈번하게 발생 가능

---

## 5. 호출 시퀀스 요약

```
DCA scan_queue _scan_section
 ├─ jetson.shot_image()  ← image_data 획득
 ├─ POST /analyze/overview  (scan_id, section_id, frame_id, image, x/y/z_mm, camera_id, calibration_id)
 │     response = AnalysisResponse
 │
 ├─ while True (max 20회):
 │    next_action 분기:
 │      SECTION_FINISH                 → break (집계 + BE /internal/scan/result)
 │      MOVE_FRONT/BACK                → move_z + snap + POST /analyze/overview (frame_id++)
 │      MOVE_LEFT/RIGHT/UP/DOWN, XY    → move + snap + POST /analyze/overview (frame_id++)
 │      RETRY                          → for target_id in retry_target_ids:
 │                                          POST /analyze/retry (target_id, retry_count=i+1)
 │                                          → break on SECTION_FINISH
 │      unknown                        → WARN + 강제 종료
 │
 └─ 정상 종료 → emit "finished"
```

---

## 6. 정합성 메모

- **타입 불일치 (의도된 변환)**: DCA·DB는 `scan_id`/`section_id`를 int로 통일했지만(ADR-030 / result.md C1), SSS 인터페이스는 string으로 정의되어 있어 DCA가 `str()` 변환 후 전송. 응답 시 `AnalysisResponse.section_id`에 pydantic validator를 두어 string → int 시도.
- **frame_id 카운터**: DCA가 단독으로 1부터 매기며 SSS는 echo만 한다. swagger 테스트 시 0을 임의 입력한 흔적이 응답 샘플에 남아 있음(실 운영은 1-based).
- **sku_id**: SSS는 sku_id를 반환하지 않는다. DCA가 `barcode → sku_id` 매핑을 별도로 수행한다(`motion_service.py:260-262`).
- **v1 ↔ v2 응답 호환**: DCA는 `confirmed_items` 등 v2 필드가 하나라도 있으면 v2 분기, 없으면 v1(`items` only) 분기로 동작 (`motion_service.py:231-251`).

---

## 7. 변경 이력

| 일자 | 내용 |
|---|---|
| 2026-05-19 | 최초 작성 (기업 측 swagger 캡처 + DCA 코드 기준) |
