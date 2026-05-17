# SSAFY 연동용 최종 정리 문서

날짜: 2026년 5월 4일
분류: 멘토자료

## 장비 제어 / Section 설정 / 이미지 분석 연동 / SKU 기준 재고량 관리 / 장비 측정값 정리

---

# 0. 공유 범위 및 구현 범위 안내

본 문서는 SSAFY 측에서 장비 제어 서버, section 설정 화면, scan 결과 저장 DB, 재고량 대시보드를 구현할 때 참고하기 위한 연동 문서입니다.

먼저 구현 범위를 명확히 구분합니다.

```
SSAFY 측 구현 범위
- 장비 제어 FastAPI
- section 설정 UI
- section 좌표 저장
- scan 상태 관리
- 분석 서버 API 호출
- 분석 결과 DB 저장
- SKU별 재고량 계산
- section 전체 상품 개수 계산
- 대시보드 표시
- 장비/카메라 보정값 측정 및 관리
```

```
기업 측 제공 범위
- 이미지 분석 서버
- 촬영 이미지 분석
- label / barcode / OCR 판독
- SKU 또는 barcode/OCR 결과 반환
- 판독 성공/실패 결과 반환
- 다음 action 반환
```

주의할 점은 아래와 같습니다.

```
장비 제어 API(`/move`, `/set-position`, `/get-position`, `/shot-image`)는 SSAFY 측 구현 대상입니다.

분석 API(`/analyze/overview`, `/analyze/retry`)는 기업 측 분석 서버에서 제공 예정인 API입니다.
SSAFY 측은 해당 API를 직접 구현하는 것이 아니라, 촬영 이미지와 scan 정보를 전달하여 호출하는 역할입니다.

DB 테이블, section 설정 UI, calibration JSON, FRONT/BACK retry 흐름은 SSAFY 측 구현을 위한 권장 구조이며, 실제 구현 범위와 우선순위는 개발 상황에 따라 조정 가능합니다.
```

---

# 1. 문서 목적

본 시스템의 핵심 목적은,

**선반 section 안에 있는 상품을 감지하고, 최종적으로 SKU 기준 재고량을 파악하는 것**입니다.

즉, 목표는 아래와 같습니다.

```
1. 장비가 특정 section 위치로 이동
2. 카메라로 section 촬영
3. 촬영 이미지를 기업 측 분석 서버로 전달
4. 분석 서버가 상품/라벨/barcode/OCR 결과 반환
5. SSAFY 측 DB에 결과 저장
6. section 안의 전체 상품 개수 계산
7. SKU별 재고량 계산
8. UNKNOWN 수량 관리
9. 대시보드 표시
```

---

# 2. 최종 재고 기준

## 2-1. 최종 목표는 SKU 기준 재고량 파악

정확한 최종 목표는 아래와 같습니다.

```
특정 section 안에 전체 상품이 몇 개인지 파악하고,
그중 SKU-A가 몇 개인지,
SKU-B가 몇 개인지,
SKU-C가 몇 개인지 파악하는 것
```

예시:

```
Section A-1 전체 상품 개수: 36개

그중
- SKU-A: 12개
- SKU-B: 8개
- SKU-C: 14개
- SKU 식별 실패: 2개
```

즉:

```
section_total_quantity
= section 안에서 감지된 전체 상품/item 개수

sku_quantity
= SKU별 재고 수량
```

실제 재고 관리의 핵심 기준은 **SKU별 quantity**입니다.

---

## 2-2. 수량 계산 전제

초기 기준에서는 아래 전제로 계산합니다.

```
감지된 item 1개 = 상품 1개
상품 1개당 대표 label/barcode 1개가 보인다고 가정
```

다만 실제 환경에서는 아래 상황이 있을 수 있습니다.

```
- 상품은 있지만 label이 안 보이는 경우
- 앞줄 상품만 보이고 뒤쪽 상품은 가려지는 경우
- 한 상품에 label이 2개 이상 잡히는 경우
- label은 보이지만 상품 전체가 보이지 않는 경우
```

따라서 초기 재고 수량은 **카메라에서 감지 가능한 전면 상품/item 기준**으로 계산합니다.

뒤쪽에 가려진 상품까지 정확히 계산하려면 별도 촬영 방식이나 추가 기준이 필요합니다.

---

## 2-3. 재고 계산 단계

```
1단계. section 안에 감지된 전체 상품/item 개수를 센다.
2단계. 감지된 상품을 barcode/OCR 결과로 SKU별로 분류한다.
3단계. SKU 식별 실패 항목은 UNKNOWN으로 관리한다.
```

예시:

```
Section A-1에서 총 36개 item 감지

SKU-A: 12개
SKU-B: 8개
SKU-C: 14개
UNKNOWN: 2개

검산:
12 + 8 + 14 + 2 = 36
```

---

# 3. SKU 식별 기준

본 프로젝트에서는 **분석 서버가 SKU를 최종 확정해서 반환하는 방식이 아니라**,

분석 서버가 barcode / OCR 판독 결과를 반환하고, **SSAFY 측 DB에서 상품 마스터 데이터를 기준으로 SKU를 매핑하는 방식**을 기준으로 합니다.

즉, 역할은 아래처럼 나눕니다.

```
분석 서버
= barcode 판독값, OCR 원문, 유통기한 등 이미지 분석 결과 반환

SSAFY 측 백엔드 / DB
= barcode 또는 OCR 결과를 상품 마스터와 매칭하여 SKU 확정
```

---

## 3-1. 분석 서버가 반환하는 값

분석 서버는 이미지에서 읽은 barcode 또는 OCR 결과를 반환합니다.

예시:

```
{
  "sku":null,
  "barcode":"8801234567890",
  "ocr_text":"ABC-123 EXP 2026-08-30",
  "expiry_date":"2026-08-30",
  "read_success":true,
  "read_method":"barcode"
}
```

여기서 `sku`는 기본적으로 `null`일 수 있습니다.

SKU 확정은 SSAFY 측 DB에서 수행합니다.

---

## 3-2. SSAFY 측에서 SKU를 매핑하는 방식

SSAFY 측에서는 분석 서버가 반환한 `barcode` 또는 `ocr_text`를 기준으로 상품 마스터 테이블과 매칭합니다.

예시:

```
분석 서버 반환값:
barcode = 8801234567890
ocr_text = ABC-123 EXP 2026-08-30

SSAFY 상품 마스터:
barcode 8801234567890 → SKU-A

최종 저장:
sku = SKU-A
barcode = 8801234567890
expiry_date = 2026-08-30
```

---

## 3-3. 상품 마스터 테이블 권장 구조

SSAFY 측 DB에는 아래와 같은 상품 마스터 테이블이 필요할 수 있습니다.

```
products
- id
- sku
- barcode
- product_name
- category
- brand
- etc.
```

예시:

| sku | barcode | product_name | category |
| --- | --- | --- | --- |
| SKU-A | 8801234567890 | Product A | Snack |
| SKU-B | 8809876543210 | Product B | Drink |
| SKU-C | 8805555555555 | Product C | Food |

---

## 3-4. SKU 매핑 우선순위

SKU 매핑은 아래 순서를 권장합니다.

```
1. barcode 값이 있으면 barcode 기준으로 products 테이블 조회
2. barcode 매칭에 성공하면 해당 SKU로 확정
3. barcode가 없거나 매칭 실패 시 OCR text 기반으로 보조 매칭
4. 그래도 매칭 실패 시 UNKNOWN으로 처리
```

예시:

```
Case 1. barcode 매칭 성공
barcode = 8801234567890
→ SKU-A

Case 2. barcode 없음, OCR로 매칭 성공
ocr_text = "ABC-123 EXP 2026-08-30"
→ SKU-A

Case 3. barcode/OCR 모두 매칭 실패
→ UNKNOWN
```

---

## 3-5. scan_items 저장 기준

분석 서버 응답을 받은 직후에는 raw 결과를 우선 저장하고,

SSAFY 측에서 SKU 매핑 후 `sku` 값을 갱신하는 구조를 권장합니다.

예시:

```
1. 분석 서버 응답 저장
   barcode = 8801234567890
   ocr_text = ABC-123 EXP 2026-08-30
   sku = null

2. 상품 마스터 매칭
   barcode 8801234567890 → SKU-A

3. scan_items 갱신
   sku = SKU-A
```

`scan_items`에는 아래 필드를 두는 것을 권장합니다.

```
scan_items
- scan_id
- section_id
- item_id 또는 slot_id
- sku
- barcode
- ocr_text
- expiry_date
- read_success
- read_method
- reason
- quantity
```

---

## 3-6. UNKNOWN 처리 기준

barcode/OCR 판독은 성공했더라도 상품 마스터에서 매칭되지 않으면 SKU를 확정할 수 없습니다.

따라서 아래 경우는 `UNKNOWN`으로 관리합니다.

```
1. barcode 판독 실패
2. OCR 판독 실패
3. barcode/OCR 값은 있으나 상품 마스터 매칭 실패
4. SKU 확정 불가
```

예시:

```
{
  "sku":"UNKNOWN",
  "barcode":"8800000000000",
  "ocr_text":"UNMATCHED PRODUCT TEXT",
  "expiry_date":"2026-08-30",
  "read_success":true,
  "reason":"barcode_or_ocr_read_but_sku_mapping_failed"
}
```

이 경우 `read_success`와 `sku_identified`를 분리해서 관리하면 좋습니다.

```
read_success
= barcode/OCR 판독 성공 여부

sku_identified
= 상품 마스터 기준 SKU 매핑 성공 여부
```

---

## 3-7. 정리

최종 기준은 아래와 같습니다.

```
분석 서버는 SKU를 최종 확정하지 않고,
barcode / OCR / expiry_date 등 이미지 분석 결과를 반환합니다.

SSAFY 측은 반환된 barcode / OCR 결과를 상품 마스터 DB와 매칭하여 SKU를 확정합니다.

SKU 매칭에 실패한 항목은 UNKNOWN으로 관리합니다.
```

이 방식이면 분석 서버는 이미지 판독에 집중하고,

SSAFY 측은 서비스 DB 기준으로 SKU 재고량을 안정적으로 관리할 수 있습니다.

---

# 4. 전체 역할 분리

## 4-1. SSAFY 측 담당

```
1. 장비 제어 FastAPI 구현
2. 장비 이동 / 위치 설정 / 이미지 촬영
3. section 설정 UI 구현
4. section별 장비 좌표 저장
5. 촬영 이미지를 기업 측 분석 서버로 업로드
6. 분석 서버 응답값에 따라 장비 이동 / 재촬영 수행
7. 분석 결과를 DB에 저장
8. section 안의 전체 상품 개수 계산
9. SKU별 재고량 계산
10. UNKNOWN 수량 관리
11. 이전 scan 결과와 현재 scan 결과 비교
12. 대시보드 표시
13. 장비/카메라 보정값 측정 및 관리
```

---

## 4-2. 기업 측 분석 서버 담당

```
1. 업로드된 이미지 분석
2. 상품 또는 label 감지
3. barcode / OCR 판독
4. SKU / barcode / 유통기한 등 판독 결과 반환
5. 판독 성공 / 실패 결과 반환
6. 다음 이동 또는 재촬영을 위한 action 반환
```

---

# 5. 기존 안내 내용과 최종 변경점

| 항목 | 기존 | 최종 |
| --- | --- | --- |
| 재고 기준 | section 총량 위주 설명 | 최종 기준은 SKU별 재고량 |
| section 총량 | 단순 재고 총량 | section 안의 전체 감지 item 개수 |
| SKU별 수량 | 부가 정보 수준 | 핵심 재고 관리 기준 |
| UNKNOWN 수량 | 미정 | 감지는 됐지만 SKU 식별 실패한 수량으로 관리 |
| section 설정 | section 번호 정도만 가정 | 화면에서 section 영역 드래그 후 현재 장비 좌표와 함께 저장 |
| section 좌표 관리 | 명확하지 않음 | SSAFY 측 DB 또는 설정 테이블에서 관리 |
| 분석 결과 저장 | 미정 | SSAFY 측 DB에 저장 |
| scan 이력 | 미정 | scan 단위 저장 권장 |
| 재고 변화량 | 미정 | 이전 scan과 현재 scan 비교로 계산 |
| 장비 측정값 | 일부 이동값만 고려 | 해상도, 시야, px/mm, FRONT/BACK, 초점, 복귀 오차까지 측정 |
| 내부 분석 로직 | 세부 논의 가능 | SSAFY 측에는 공식 응답 JSON과 action 처리 기준만 공유 |

---

# 6. 최종 시스템 구조

```
[SSAFY 프론트]
- section 드래그 설정
- scan 시작 / 종료 화면
- section별 전체 상품 개수 표시
- SKU별 재고량 표시
- UNKNOWN 수량 표시
- 실패 항목 표시
- 대시보드 표시

        ↓

[SSAFY 백엔드]
- section 좌표 저장
- scan 상태 관리
- 분석 결과 DB 저장
- section_total_quantity 계산
- SKU별 quantity 계산
- UNKNOWN quantity 계산
- 이전 scan과 현재 scan 비교
- 대시보드 데이터 제공

        ↓

[SSAFY 장비 FastAPI]
- set-position
- move
- get-position
- shot-image

        ↓

[기업 측 분석 서버]
- 이미지 분석
- 상품 / label / barcode / OCR 판독
- 판독 결과 반환
- 다음 action 반환
```

---

# 7. 장비 제어 FastAPI 기준

SSAFY 측 장비 제어 서버는 장비를 실제로 움직이고 이미지를 촬영하는 역할만 담당합니다.

```
장비 서버는 판단하지 않습니다.
어디로 이동할지, 다시 찍을지, 종료할지는 분석 서버 응답값을 보고 SSAFY 측 제어 루프에서 처리합니다.
```

---

## 7-1. `POST /move`

현재 위치 기준으로 상대 이동합니다.

```
{
  "direction":"RIGHT",
  "distance_mm":80
}
```

direction 예시:

```
LEFT
RIGHT
UP
DOWN
FRONT
BACK
```

주의:

```
FRONT/BACK은 카메라가 상품에 가까워지거나 멀어지는 방향을 의미합니다.
실제 장비 축 이름이 Z축 또는 다른 명령어라면 SSAFY 측 장비 명령에 맞게 매핑하면 됩니다.
```

---

## 7-2. `POST /set-position`

HOME 또는 특정 section 시작 위치로 이동합니다.

```
{
  "position_type":"SECTION",
  "section_id":"A-1"
}
```

또는 번호 기준도 가능합니다.

```
{
  "position_type":"SECTION",
  "section_no":1
}
```

position_type 예시:

```
HOME
SECTION
CUSTOM
```

---

## 7-3. `GET /get-position`

현재 장비 좌표를 조회합니다.

```
{
  "status":"success",
  "x_mm":120,
  "y_mm":40,
  "z_mm":10
}
```

이 API는 section 등록 시 현재 장비 위치를 저장하는 데 사용됩니다.

---

## 7-4. `POST /shot-image`

현재 위치에서 카메라 이미지를 촬영하고 JPEG 파일을 반환합니다.

```
Content-Type: image/jpeg
JSON 반환 아님
base64 반환 아님
JPEG 파일 바이너리 반환
```

권장 사항:

```
- 컬러 이미지 유지
- 과도한 압축 금지
- OCR / barcode 분석을 위해 화질 유지
- 분석 서버에 전달되는 이미지와 동일한 해상도 유지
```

---

# 8. Section 설정 기능

section 설정 UI와 section 좌표 저장 기능은 **SSAFY 측 구현 대상**입니다.

기업 측 분석 서버는 전달받은 `section_id`와 이미지를 기준으로 분석합니다.

## 8-1. section 등록 권장 흐름

```
1. 장비를 원하는 선반 위치로 이동
2. shot-image 호출
3. 현재 카메라 이미지를 프론트 화면에 표시
4. 사용자가 section 영역을 드래그
5. get-position 호출
6. 현재 장비 x/y/z 좌표 획득
7. section_id, section_name, image_roi, x/y/z 좌표 저장
```

## 8-2. section 저장 데이터 예시

```
{
  "section_id":"A-1",
  "section_no":1,
  "section_name":"Shelf A / Section 1",
  "x_mm":120,
  "y_mm":40,
  "z_mm":10,
  "image_roi": {
    "x1":120,
    "y1":80,
    "x2":980,
    "y2":720
  },
  "camera_id":"CAM_01",
  "description":"왼쪽 하단 시작 section"
}
```

---

# 9. Section 관리 API 권장안

아래 API는 장비 FastAPI가 아니라 **SSAFY 서비스 백엔드 API**로 구현하는 것을 권장합니다.

해당 구조는 권장안이며, SSAFY 측 서비스 구조에 맞게 단순화하거나 수정 가능합니다.

```
POST /sections
GET /sections
GET /sections/{section_id}
PUT /sections/{section_id}
DELETE /sections/{section_id}
```

---

# 10. 분석 서버 호출 시 전달 정보

아래 API는 **기업 측 분석 서버에서 제공 예정인 API**입니다.

SSAFY 측은 해당 API를 구현하는 것이 아니라, 촬영 이미지를 해당 API로 전달하고 분석 결과 JSON을 수신합니다.

```
POST /analyze/overview
POST /analyze/retry
```

---

## 10-1. overview 분석 시 최소 전달 정보

```
- scan_id
- section_id
- frame_id
- image
```

## 10-2. overview 분석 시 함께 전달하면 좋은 정보

```
- 현재 장비 좌표 x_mm, y_mm, z_mm
- camera_id
- calibration_id
```

---

## 10-3. retry / close-up 분석 시 최소 전달 정보

```
- scan_id
- section_id
- target_item_id 또는 target_slot_id
- retry_count
- image
```

## 10-4. retry / close-up 분석 시 함께 전달하면 좋은 정보

```
- 현재 장비 좌표 x_mm, y_mm, z_mm
- 원래 overview 촬영 위치 overview_x_mm, overview_y_mm, overview_z_mm
- camera_id
- calibration_id
```

---

## 10-5. item_id / slot_id 용어 안내

현재 문서에서는 외부 공유용으로 `item_id`라는 표현을 사용합니다.

단, 분석 서버 내부 또는 초기 구현에서는 `slot_id`라는 이름을 사용할 수 있습니다.

```
item_id 또는 slot_id
= 분석 서버가 감지 항목마다 부여하는 임시 ID
```

SSAFY 측에서는 이름 자체보다 아래 목적이 중요합니다.

```
retry 또는 close-up 결과를 기존 감지 항목에 다시 반영하기 위한 기준 ID
```

따라서 실제 연동 시에는 기업 측 분석 서버의 최종 응답 필드명에 맞춰 `item_id` 또는 `slot_id` 중 하나로 통일합니다.

---

# 11. 분석 서버 응답 구조

분석 서버는 SSAFY 측에서 전달한 이미지를 분석한 뒤, 현재 이미지 기준의 판독 결과와 다음 행동값을 반환합니다.

SSAFY 측은 분석 서버 응답을 받아 아래 작업을 수행합니다.

```
1. 판독 결과를 DB에 저장
2. SKU별 재고량을 집계
3. section 전체 상품 개수를 계산
4. next_action에 따라 장비 이동 / 재촬영 / section 종료 처리
```

---

## 11-1. overview 응답 예시

```
{
  "scan_id":101,
  "mode":"overview",
  "section_id":"A-1",
  "frame_id":0,
  "next_action":"SECTION_FINISH",
  "next_action_mm":0,
  "reason":"section_completed",
  "target_item_id":null,
  "retry_target_ids": [],
  "detected_item_count":36,
  "read_success_count":34,
  "read_fail_count":2,
  "items": [
    {
      "item_id":1,
      "sku":"SKU-A",
      "barcode":"8801234567890",
      "expiry_date":"2026-08-30",
      "read_success":true,
      "read_method":"barcode",
      "quantity":1
    },
    {
      "item_id":2,
      "sku":null,
      "barcode":null,
      "expiry_date":null,
      "read_success":false,
      "read_method":null,
      "quantity":1,
      "reason":"read_failed"
    }
  ]
}
```

주의:

```
expiry_date는 OCR 또는 barcode 정보에서 확인 가능한 경우에만 반환됩니다.
확인되지 않는 경우 null로 저장합니다.
```

---

## 11-2. 주요 응답 필드 설명

| 필드명 | 설명 |
| --- | --- |
| `scan_id` | 현재 scan ID |
| `mode` | 분석 모드. overview 또는 retry |
| `section_id` | 분석 대상 section ID |
| `frame_id` | 현재 frame 번호 |
| `next_action` | SSAFY 측에서 다음에 수행해야 할 행동 |
| `next_action_mm` | 이동이 필요한 경우 권장 이동 거리 |
| `reason` | 해당 action을 반환한 이유 |
| `target_item_id` | 재촬영 또는 이동 기준이 되는 대상 ID |
| `retry_target_ids` | 재촬영이 필요한 항목 목록 |
| `detected_item_count` | 현재 이미지에서 감지된 item 수 |
| `read_success_count` | SKU 식별에 성공한 수 |
| `read_fail_count` | SKU 식별에 실패한 수 |
| `items` | 판독된 상품 상세 결과 목록 |

---

## 11-3. retry 응답 예시

```
{
  "scan_id":101,
  "mode":"retry",
  "section_id":"A-1",
  "frame_id":0,
  "target_item_id":2,
  "next_action":"MOVE_BACK",
  "next_action_mm":30,
  "reason":"retry_completed_return_to_overview",
  "read_success":true,
  "item": {
    "item_id":2,
    "sku":"SKU-B",
    "barcode":"8809876543210",
    "expiry_date":"2026-09-10",
    "read_success":true,
    "read_method":"ocr",
    "quantity":1
  }
}
```

SSAFY 측은 retry 응답을 받으면 `target_item_id` 또는 `target_slot_id` 기준으로 기존 `scan_items` 데이터를 갱신합니다.

---

## 11-4. 응답값과 DB 저장 기준

분석 서버 응답값은 그대로 최종 재고량이 아니라, SSAFY 측 DB에서 집계하기 위한 원천 데이터입니다.

```
overview 응답 수신
→ items를 scan_items에 저장
→ read_success = true인 항목은 SKU 기준 집계 대상
→ read_success = false인 항목은 UNKNOWN 또는 retry 대상으로 관리
→ next_action 확인
→ 이동 / 재촬영 / section 종료 처리
```

```
retry 응답 수신
→ target_item_id 기준으로 기존 scan_items 갱신
→ 성공하면 해당 item의 SKU / barcode / expiry_date 반영
→ 실패하면 retry_count 증가 또는 UNKNOWN 유지
→ 필요 시 원래 overview 위치로 복귀
```

---

# 12. next_action 값 기준

| next_action | 의미 | SSAFY 측 처리 |
| --- | --- | --- |
| `RETRY` | 일부 항목 재촬영 필요 | 대상 위치로 이동 후 재촬영 |
| `MOVE_FRONT` | 가까이 이동 필요 | `/move`에서 FRONT 방향 이동 |
| `MOVE_BACK` | 뒤로 이동 필요 | `/move`에서 BACK 방향 이동 |
| `MOVE_LEFT` | 왼쪽 이동 필요 | `/move`에서 LEFT 방향 이동 |
| `MOVE_RIGHT` | 오른쪽 이동 필요 | `/move`에서 RIGHT 방향 이동 |
| `MOVE_UP` | 위쪽 이동 필요 | `/move`에서 UP 방향 이동 |
| `MOVE_DOWN` | 아래쪽 이동 필요 | `/move`에서 DOWN 방향 이동 |
| `NEXT_AREA` | 다음 촬영 구역으로 이동 필요 | 응답값 기준 이동 후 재촬영 |
| `SECTION_FINISH` | 현재 section scan 완료 | scan 결과 집계 및 DB 반영 |

참고:

```
NEXT_AREA는 현재 촬영 영역 이후의 다음 영역을 촬영해야 한다는 추상 action입니다.
초기에는 MOVE_RIGHT / MOVE_UP 등 구체 action으로 대체될 수 있습니다.
```

---

# 13. 재고량 관리 기준

재고량은 분석 서버가 아니라 SSAFY 측 DB에서 관리하는 것을 권장합니다.

분석 서버는 현재 이미지 기준 결과를 반환하고,

SSAFY 측은 이를 누적하여 section 전체 개수와 SKU별 재고량을 계산합니다.

| 값 | 의미 | 관리 주체 |
| --- | --- | --- |
| `detected_item_count` | 현재 이미지에서 감지된 항목 수 | 분석 서버 |
| `read_success_count` | 현재 이미지에서 SKU 식별 성공한 수 | 분석 서버 |
| `read_fail_count` | 현재 이미지에서 SKU 식별 실패한 수 | 분석 서버 |
| `section_total_quantity` | scan 완료 후 section 안의 전체 감지 item 개수 | SSAFY DB |
| `sku_quantity` | scan 완료 후 SKU별 재고량 | SSAFY DB |
| `unknown_quantity` | 감지는 됐지만 SKU 식별 실패한 수 | SSAFY DB |

검산 기준:

```
section_total_quantity = identified_quantity + unknown_quantity
```

또는:

```
section_total_quantity = SKU-A quantity + SKU-B quantity + SKU-C quantity + UNKNOWN quantity
```

---

# 14. DB 구성 권장안

아래 DB 구조는 SSAFY 측 백엔드 구현을 위한 권장안입니다.

기업 측 분석 서버에 이미 존재하는 DB 구조가 아니며, SSAFY 측 서비스 요구사항에 맞게 단순화하거나 수정 가능합니다.

초기 MVP 기준 권장 테이블:

```
1. sections
2. scan_sessions
3. scan_items
4. inventory_snapshots
```

---

## 14-1. `sections`

section 설정값을 저장합니다.

| 컬럼 | 설명 |
| --- | --- |
| `id` | PK |
| `section_id` | section 고유 ID |
| `section_no` | section 번호 |
| `section_name` | section 이름 |
| `x_mm` | section 시작 X 좌표 |
| `y_mm` | section 시작 Y 좌표 |
| `z_mm` | section 시작 Z 좌표 |
| `image_roi_x1` | 드래그 ROI x1 |
| `image_roi_y1` | 드래그 ROI y1 |
| `image_roi_x2` | 드래그 ROI x2 |
| `image_roi_y2` | 드래그 ROI y2 |
| `camera_id` | 카메라 ID |
| `created_at` | 생성 시각 |
| `updated_at` | 수정 시각 |

---

## 14-2. `scan_sessions`

스캔 1회 단위 기록입니다.

| 컬럼 | 설명 |
| --- | --- |
| `id` | PK |
| `scan_id` | scan 고유 ID |
| `section_id` | 어떤 section을 스캔했는지 |
| `status` | RUNNING / FINISHED / FAILED |
| `started_at` | scan 시작 시각 |
| `finished_at` | scan 종료 시각 |
| `section_total_quantity` | 해당 section에서 감지된 전체 item 개수 |
| `identified_quantity` | SKU 식별 성공 수 |
| `unknown_quantity` | SKU 식별 실패 수 |
| `success_count` | 판독 성공 수 |
| `fail_count` | 판독 실패 수 |
| `created_at` | 생성 시각 |

---

## 14-3. `scan_items`

scan 중 발견된 상품/라벨 단위 결과입니다.

| 컬럼 | 설명 |
| --- | --- |
| `id` | PK |
| `scan_id` | 어떤 scan 결과인지 |
| `section_id` | 어떤 section인지 |
| `item_id` 또는 `slot_id` | 분석 서버가 반환한 감지 항목 ID |
| `sku` | SKU, 실패 시 null |
| `barcode` | barcode 값, 실패 시 null |
| `ocr_text` | OCR 원문, 필요 시 저장 |
| `expiry_date` | 유통기한, 실패 시 null |
| `read_success` | SKU 식별 성공 여부 |
| `read_method` | barcode / ocr 등 |
| `reason` | 성공 또는 실패 사유 |
| `quantity` | 기본 1 |
| `created_at` | 저장 시각 |

---

## 14-4. `inventory_snapshots`

scan 완료 후 SKU별 최종 재고 스냅샷입니다.

| 컬럼 | 설명 |
| --- | --- |
| `id` | PK |
| `scan_id` | 어떤 scan 결과인지 |
| `section_id` | section ID |
| `sku` | SKU |
| `barcode` | barcode |
| `expiry_date` | 유통기한 |
| `quantity` | 해당 SKU / 유통기한 기준 수량 |
| `captured_at` | 스캔 완료 시각 |

UNKNOWN 항목도 함께 저장하는 것을 권장합니다.

```
scan_id 101 / section A-1 / SKU-A / quantity 12
scan_id 101 / section A-1 / SKU-B / quantity 8
scan_id 101 / section A-1 / SKU-C / quantity 14
scan_id 101 / section A-1 / UNKNOWN / quantity 2
```

---

# 15. 재고량 계산 방식

## 15-1. section 전체 상품 개수

초기 기준에서 section 전체 상품 개수는 해당 section에서 감지된 item 수입니다.

```
Section A-1 전체 상품 개수 = 36개
```

## 15-2. SKU별 재고량

SKU별 재고량은 SKU 식별에 성공한 item을 기준으로 집계합니다.

```
SKU-A = 12개
SKU-B = 8개
SKU-C = 14개
UNKNOWN = 2개
```

## 15-3. scan 완료 시 처리

분석 서버에서 `SECTION_FINISH`가 반환되면 SSAFY 측에서는 아래 순서로 처리합니다.

```
1. 현재 scan의 scan_items 조회
2. 전체 item 수를 section_total_quantity로 계산
3. read_success = true인 항목을 SKU 기준으로 집계
4. read_success = false인 항목을 UNKNOWN으로 집계
5. inventory_snapshots 생성
6. scan_sessions.section_total_quantity 저장
7. scan_sessions.identified_quantity 저장
8. scan_sessions.unknown_quantity 저장
9. 대시보드 갱신
```

---

# 16. 이전 scan과 현재 scan 비교

재고 변화량은 이전 scan 결과와 현재 scan 결과를 비교해서 계산합니다.

외부 WMS 또는 실제 입출고 데이터와 연동되지 않은 상태라면, scan 비교만으로는 정확히 입고/출고라고 단정하기 어렵습니다.

초기 대시보드에서는 아래 표현을 권장합니다.

```
증가량
감소량
재고 변화량
```

---

# 17. FRONT / BACK 재촬영 기준

FRONT/BACK close-up retry는 판독 실패 항목의 재촬영을 위한 권장 흐름입니다.

초기 연동 단계에서는 overview 촬영과 기본 분석 응답 연동을 우선 구현하고, close-up retry는 장비 보정값 확인 후 단계적으로 적용할 수 있습니다.

## 17-1. FRONT / BACK이 필요한 이유

```
overview 촬영
→ 상품 감지
→ SKU 식별 실패
→ 대상 상품 중심으로 이동
→ FRONT로 가까이 이동
→ close-up 재촬영
→ retry 분석 요청
→ 성공 결과를 기존 item에 반영
→ BACK 또는 원래 overview 위치로 복귀
```

## 17-2. SSAFY 측에서 관리하면 좋은 값

| 값 | 설명 |
| --- | --- |
| `target_item_id` 또는 `target_slot_id` | 어떤 상품을 다시 찍는지 |
| `overview_position` | 원래 overview 촬영 위치 |
| `retry_position` | close-up 촬영 위치 |
| `retry_count` | 몇 번째 재촬영인지 |
| `front_distance_mm` | 가까이 이동한 거리 |
| `back_distance_mm` | 다시 뒤로 복귀할 거리 |
| `return_position_success` | 원래 위치 복귀 성공 여부 |

---

# 18. SSAFY 측에서 측정해야 하는 장비/카메라 기준값

장비와 카메라가 SSAFY 측에 있으므로, 실제 이동값과 이미지 변화량은 SSAFY 측에서 측정이 필요합니다.

분석 서버가 반환하는 `next_action_mm`을 실제 장비 이동과 맞추려면 아래 기준값이 필요합니다.

| 구분 | 필요 값 | 이유 |
| --- | --- | --- |
| 카메라 해상도 | width, height | 이미지 좌표 기준 |
| 카메라 시야 크기 | 화면이 실제 몇 mm를 보는지 | pixel ↔ mm 변환 |
| X/Y 이동 방향 정의 | 이동 명령과 이미지 변화 방향 | 장비 방향 매핑 |
| 1mm 이동 시 이미지 변화량 | px/mm 또는 mm/px | 이동량 계산 |
| section 시작 좌표 | section별 x/y/z 좌표 | set-position 기준 |
| FRONT/BACK 기준값 | 가까이 촬영 및 복귀 거리 | 재촬영 안정화 |
| FRONT 거리별 시야 크기 | 가까이 갈수록 보이는 실제 범위 변화 | close-up 대상 유지 |
| FRONT 거리별 초점 상태 | 최소 초점 거리 확인 | OCR/barcode 품질 확보 |
| FRONT 거리별 label 크기 | barcode/OCR 가능 크기 확인 | 재촬영 거리 선정 |
| 이동 후 안정화 시간 | 이동 후 촬영 대기 시간 | 흔들림 방지 |
| 원위치 복귀 오차 | BACK 또는 set-position 복귀 정확도 | scan 누적 안정성 |

---

## 18-1. 측정 예시: 10mm 이동 테스트

```
1. 기준 위치에서 이미지 촬영
2. 특정 label 중심 좌표 기록
3. RIGHT 10mm 이동
4. 다시 촬영
5. 같은 label 중심 좌표 기록
6. 몇 px 이동했는지 계산
```

전달 예시:

```
RIGHT 10mm 이동 시 label center_x가 46px 이동
즉, 1mm당 약 4.6px 변화
```

---

# 19. FRONT / BACK 측정 항목 상세

## 19-1. FRONT 거리별 촬영 테스트

```
기준 overview 위치
FRONT 10mm
FRONT 20mm
FRONT 30mm
FRONT 40mm
FRONT 50mm
```

각 거리에서 확인할 값:

| 항목 | 설명 |
| --- | --- |
| 대상 상품이 화면 안에 있는지 | 화면 밖으로 잘리면 사용 어려움 |
| barcode/label이 화면 안에 있는지 | barcode가 잘리면 판독 불가 |
| 초점이 맞는지 | 흐리면 OCR/barcode 품질 저하 |
| label 크기 | 너무 작거나 너무 크지 않은지 |
| 반사/그림자 | 가까이 갔을 때 조명 문제가 생기는지 |
| OCR/barcode 성공률 | 어느 거리에서 가장 잘 읽히는지 |

---

## 19-2. BACK 복귀 테스트

```
1. overview 촬영
2. target item 위치 기록
3. FRONT 30mm 이동
4. close-up 촬영
5. BACK 30mm 이동
6. 다시 overview 촬영
7. 처음 overview와 위치 차이 확인
```

확인값:

```
- 같은 상품이 거의 같은 위치에 보이는지
- center_x / center_y 차이가 몇 px인지
- 누적 이동 시 오차가 커지는지
- BACK보다 set-position 복귀가 더 안정적인지
```

---

# 20. Calibration 정보 공유 양식

아래 JSON은 실제 API 응답 형식이 아니라, 장비/카메라 보정값을 공유하기 위한 예시 양식입니다.

초기에는 엑셀, 노션 표, JSON 파일 중 편한 방식으로 공유해도 됩니다.

```
{
  "calibration_id":"CALIB_2026_05_04_A",
  "camera": {
    "camera_id":"CAM_01",
    "image_width":1920,
    "image_height":1080,
    "format":"jpeg"
  },
  "field_of_view": {
    "overview_view_width_mm":420,
    "overview_view_height_mm":260
  },
  "pixel_mm_ratio": {
    "x_mm_per_pixel":0.21875,
    "y_mm_per_pixel":0.2407,
    "x_pixel_per_mm":4.57,
    "y_pixel_per_mm":4.15
  },
  "movement_mapping": {
    "MOVE_RIGHT": {
      "object_moves_in_image":"LEFT",
      "pixel_per_mm":4.57
    },
    "MOVE_LEFT": {
      "object_moves_in_image":"RIGHT",
      "pixel_per_mm":4.57
    },
    "MOVE_UP": {
      "object_moves_in_image":"DOWN",
      "pixel_per_mm":4.15
    },
    "MOVE_DOWN": {
      "object_moves_in_image":"UP",
      "pixel_per_mm":4.15
    }
  },
  "closeup_front_back": {
    "recommended_front_distance_mm":30,
    "max_front_distance_mm":50,
    "min_focus_distance_mm":120,
    "recommended_return_method":"set-position"
  },
  "section_step": {
    "right_step_mm":300,
    "up_step_mm":200,
    "overlap_mm":50
  },
  "capture": {
    "stabilization_delay_ms":300,
    "jpeg_quality":95
  }
}
```

---

# 21. Scan 전체 흐름

## 21-1. section 등록 단계

```
1. 장비를 원하는 선반 위치로 이동
2. shot-image 호출
3. 현재 카메라 이미지 표시
4. 사용자가 section 영역 드래그
5. get-position 호출
6. 현재 장비 x/y/z 좌표 획득
7. section_id, section_name, image_roi, x/y/z 저장
```

## 21-2. section scan 시작

```
1. 사용자가 scan할 section 선택
2. SSAFY 백엔드에서 section 좌표 조회
3. set-position으로 해당 section 시작 위치 이동
4. shot-image 촬영
5. 촬영 이미지를 분석 서버로 업로드
6. 분석 서버가 분석 결과와 next_action 반환
```

## 21-3. 분석 결과별 처리

### Case A. RETRY

```
1. 재촬영 대상 ID 확인
2. 현재 overview 위치 저장
3. 대상 위치로 이동
4. 필요 시 FRONT 이동
5. shot-image 재촬영
6. retry 분석 요청
7. 성공/실패 결과를 해당 item에 갱신
8. BACK 또는 set-position으로 overview 위치 복귀
```

### Case B. MOVE 계열

```
1. next_action_mm 기준으로 move 호출
2. shot-image 재촬영
3. overview 분석 재요청
4. 결과 DB 누적
```

### Case C. SECTION_FINISH

```
1. 현재 section scan 종료
2. scan_items 집계
3. section_total_quantity 계산
4. SKU별 quantity 계산
5. UNKNOWN quantity 계산
6. inventory_snapshots 생성
7. scan_sessions 요약값 저장
8. 이전 scan과 비교
9. 대시보드 갱신
```

---

# 22. 대시보드 권장 표시값

## 22-1. section 요약

```
Section A-1

전체 감지 item 개수: 36개
SKU 식별 성공: 34개
SKU 식별 실패: 2개
이전 scan 대비 전체 변화량: -3개
마지막 scan 시각: 2026-05-04 10:30
```

## 22-2. SKU별 재고

| SKU | Barcode | 유통기한 | 수량 |
| --- | --- | --- | --- |
| SKU-A | 8801234567890 | 2026-08-30 | 12 |
| SKU-B | 8809876543210 | 2026-09-10 | 8 |
| SKU-C | 8805555555555 | 2026-10-01 | 14 |
| UNKNOWN | - | - | 2 |

---

# 23. SSAFY 측 구현 우선순위

## 1순위: SKU 기준 재고량

```
1. 분석 결과 저장
2. SKU별 quantity 집계
3. UNKNOWN 수량 관리
4. SKU별 현재 재고량 표시
```

## 2순위: section 전체 감지 item 개수

```
1. section_total_quantity 계산
2. identified_quantity 계산
3. unknown_quantity 계산
4. 전체 개수와 SKU별 합계 검산
```

## 3순위: section 설정 및 좌표 관리

```
1. section 드래그 UI
2. section별 x/y/z 저장
3. set-position 연동
4. section별 scan 시작
```

## 4순위: 이전 scan 대비 변화량

```
1. 이전 snapshot 조회
2. 현재 snapshot 비교
3. SKU별 증가/감소량 계산
4. 대시보드 표시
```

## 5순위: 실패 항목 및 retry 관리

```
1. read 실패 항목 저장
2. retry 대상 관리
3. retry 결과 기존 item에 반영
4. 계속 실패 시 UNKNOWN으로 집계
```

---

# 24. 기업 내부 로직 관련 공유 범위

## 공유 필요

```
1. 어떤 API를 호출해야 하는지
2. 어떤 값을 요청에 담아야 하는지
3. 분석 서버 응답의 next_action을 어떻게 처리해야 하는지
4. 분석 결과를 DB에 어떻게 저장하면 되는지
5. SKU별 재고량을 어떻게 계산하면 되는지
6. section 전체 감지 item 개수를 어떻게 계산하면 되는지
7. 장비/카메라 보정값을 어떤 형식으로 전달해야 하는지
8. FRONT/BACK 재촬영 시 target ID와 위치값을 어떻게 관리해야 하는지
```

## 공유 불필요

```
1. 이미지 분석 내부 코드 구조
2. 객체 검출 모델 세부 구현
3. OCR / barcode 판독 내부 로직
4. 내부 controller 코드
5. bbox 기반 세부 판단 조건
6. retry 우선순위 산정 세부 알고리즘
7. 내부 상태 관리 방식
8. success / failure 판정의 세부 threshold
```

SSAFY 측은 분석 서버가 반환하는 공식 JSON 응답만 기준으로 처리하면 됩니다.

---

# 25. 최종 결론

```
1. 최종 재고 기준은 SKU별 재고량입니다.
2. section_total_quantity는 section 안의 전체 감지 item 개수입니다.
3. SKU별 quantity와 UNKNOWN quantity의 합이 section_total_quantity와 맞아야 합니다.
4. 장비 FastAPI는 SSAFY 측에서 구현하고 실행만 담당합니다.
5. 분석 서버는 기업 측에서 제공하며, 이미지 분석 결과와 next_action을 반환합니다.
6. section 설정은 SSAFY 측에서 드래그 UI로 구현합니다.
7. section 좌표는 SSAFY 측 DB에 저장합니다.
8. 재고량은 SSAFY 측 DB에서 관리합니다.
9. retry / close-up 촬영 시 target ID를 함께 관리해야 합니다.
10. FRONT/BACK 이동 거리, 초점, 복귀 오차 등은 SSAFY 측에서 측정해 공유합니다.
11. scan 완료 시 inventory_snapshots를 생성합니다.
12. 이전 scan과 비교하여 SKU별 변화량을 계산합니다.
13. 대시보드는 SKU별 재고량, section 전체 감지 item 개수, UNKNOWN 수량, 변화량, 실패 항목을 표시합니다.
```








---







# 5/12 SSAFY FASTAPI 변경점

날짜: 2026년 5월 12일
분류: 멘토자료

## SSAFY 연동 문서 추가 안내: 응답 저장 기준 보완

이번 분석 서버 수정은 SSAFY 측 구현 범위를 크게 변경하는 내용은 아닙니다.

기존처럼 SSAFY 측은 장비 제어, 이미지 촬영, 분석 서버 API 호출, 분석 결과 DB 저장, SKU 매핑, 재고 집계를 담당하면 됩니다.

다만 분석 서버 응답에서 **DB에 바로 확정 저장 가능한 항목**과 **재촬영/보류가 필요한 항목**을 더 명확히 구분하기 위해 아래 응답 그룹이 추가됩니다.

```
confirmed_items
pending_items
retry_items
skipped_items
```

### 처리 기준

```
confirmed_items
→ DB 확정 저장 가능
→ SKU 매핑 및 재고 집계 대상

pending_items
→ 화면 끝에 걸린 열에 속한 항목
→ 아직 확정 저장하지 않고 보류
→ 이후 overview 재촬영 결과로 확정

retry_items
→ 화면 안쪽에 있지만 barcode/OCR 판독이 실패한 항목
→ close-up 또는 위치 보정 후 /analyze/retry 대상

skipped_items
→ 이미 지나온 영역으로 판단한 항목
→ 기본 retry 대상에서 제외
```

즉 SSAFY 측에서는 기존처럼 `items` 전체를 참고할 수 있지만, **재고 DB 확정 저장 및 SKU 집계는 `confirmed_items` 기준으로 처리하는 것을 권장합니다.**

---

## overview 응답 예시 보완

기존 overview 응답 예시에 아래 필드가 추가될 수 있습니다.

```
{
  "scan_id":101,
  "mode":"overview",
  "section_id":"A-1",
  "frame_id":0,
  "next_action":"MOVE_LEFT",
  "next_action_mm":80,
  "reason":"retry_column_1_slots_[13, 7, 1]",

  "target_item_id":13,
  "target_slot_id":13,
  "retry_target_ids": [13,7,1],
  "retry_target_column":1,

  "detected_item_count":28,
  "read_success_count":17,
  "read_fail_count":11,

  "confirmed_count":17,
  "pending_count":6,
  "retry_count":5,
  "skipped_count":0,

  "confirmed_items": [],
  "pending_items": [],
  "retry_items": [],
  "skipped_items": [],

  "items": []
}
```

`items`는 전체 분석 결과 확인, 화면 표시, 로그 저장 용도로 사용할 수 있습니다.

다만 최종 재고 집계는 `confirmed_items` 또는 `save_status="CONFIRMED"`인 항목을 기준으로 처리합니다.

---

## item 상태 필드

각 item에는 아래 상태값이 포함될 수 있습니다.

```
{
  "item_id":3,
  "slot_id":3,
  "barcode":"8801234567890",
  "ocr_text":null,
  "expiry_date":"2026-08-30",
  "read_success":true,
  "read_method":"barcode",

  "column_status":"CLIPPED_COLUMN",
  "save_status":"PENDING",
  "save_reason":"read_success_but_column_clipped_pending_rescan"
}
```

상태 의미는 아래와 같습니다.

| 필드 | 값 | 의미 |
| --- | --- | --- |
| `column_status` | `SAFE_COLUMN` | 정상적으로 화면 안에 들어온 열 |
| `column_status` | `RETRY_COLUMN` | 화면 안쪽 열이지만 일부 항목 판독 실패 |
| `column_status` | `CLIPPED_COLUMN` | 오른쪽/위쪽 경계에 걸려 다시 봐야 하는 열 |
| `column_status` | `PAST_CLIPPED_COLUMN` | 왼쪽/아래쪽 등 이미 지나온 영역으로 판단한 열 |
| `save_status` | `CONFIRMED` | DB 확정 저장 및 SKU 집계 가능 |
| `save_status` | `PENDING` | 잘린 열에 속해 재촬영 후 확정 필요 |
| `save_status` | `RETRY_REQUIRED` | retry 촬영 필요 |
| `save_status` | `SKIPPED` | 기본 retry 대상에서 제외 |

중요한 기준은 아래입니다.

```
read_success=true라도 save_status=PENDING이면 아직 확정 저장하지 않습니다.
최종 저장 기준은 read_success 단독이 아니라 save_status입니다.
```

---

## DB 저장 기준 최소 변경

기존 문서의 `11-4. 응답값과 DB 저장 기준` 부분만 아래처럼 바꾸면 됩니다.

```
overview 응답 수신
→ confirmed_items를 scan_items에 확정 저장
→ confirmed_items는 SKU 매핑 및 재고 집계 대상
→ pending_items는 잘린 열에 속한 항목이므로 확정 저장하지 않고 보류
→ retry_items는 retry queue에 등록
→ skipped_items는 기본 retry 대상에서 제외
→ items 전체는 디버깅/화면 표시/원천 로그 용도로만 사용 가능
→ next_action 확인
→ 이동 / 재촬영 / section 종료 처리
```

```
retry 응답 수신
→ target_item_id 또는 target_slot_id 기준으로 기존 scan_items 갱신
→ 성공하면 해당 item의 barcode / OCR / expiry_date 반영
→ SSAFY DB에서 SKU 매핑 후 확정 저장
→ 실패하면 retry_count 증가 또는 UNKNOWN 유지
→ 필요 시 원래 overview 위치로 복귀
```

---

## next_action 보완

기존 `next_action` 기준은 유지하되, 아래 2개 action이 추가될 수 있습니다.

| next_action | 의미 | SSAFY 측 처리 |
| --- | --- | --- |
| `MOVE_UP_SECTION` | 위쪽 잘린 열/영역을 더 보기 위한 section 단위 이동 | 위쪽 이동 후 overview 재촬영 |
| `MOVE_RIGHT_SECTION` | 오른쪽 잘린 열 또는 다음 window 촬영을 위한 section 단위 이동 | 오른쪽 이동 후 overview 재촬영 |

또한 retry 상황에서는 `RETRY`라는 추상 action 대신 아래처럼 구체 이동 action이 반환될 수 있습니다.

```
MOVE_LEFT
MOVE_RIGHT
MOVE_UP
MOVE_DOWN
MOVE_FRONT
```

SSAFY 측은 `next_action`, `next_action_mm`, `target_item_id 또는 target_slot_id`를 기준으로 장비를 이동하고, 이동 후 이미지를 촬영하여 `/analyze/retry`를 호출하면 됩니다.

---

## 구현 부담 관련 안내

이번 변경은 SSAFY 측에서 이미지 분석 내부 로직을 구현하라는 의미가 아닙니다.

SSAFY 측은 아래 내부 판단을 구현하지 않아도 됩니다.

```
bbox 잘림 판단
열별 성공/실패 판단
retry 우선순위 판단
barcode/OCR 판독
next_action 산정
```

이 판단은 분석 서버가 수행하고, SSAFY 측은 응답값만 기준으로 처리하면 됩니다.

MVP 기준으로는 아래 3가지만 반영하면 충분합니다.

```
1. confirmed_items만 DB 확정 저장 및 SKU 집계에 사용
2. retry_items가 있으면 target_item_id 기준으로 retry 촬영 수행
3. pending_items는 확정 저장하지 않고 다음 overview 재촬영 결과로 확정
```

이 정도면 기존 문서 구조를 크게 바꾸지 않고도 현재 분석 서버 응답과 맞출 수 있습니다.