# Pending Design Decisions

## 1. 문서 목적

이 문서는 이미 확정된 설계 기준이 아니라, 아직 팀 또는 업체 확인이 필요한 보류 항목만 남겨두는 문서입니다.

확정된 기준은 아래 문서로 이동했습니다.

- `role_based_ia.md`: 권한, 메뉴, 접근 범위
- `page_feature_outline.md`: 페이지 기능, drill-down 흐름
- `page_layout_outline.md`: 페이지별 1차 레이아웃
- `page_data_requirements.md`: 데이터 필드와 Mock/API 후보
- `page_data_requirements_checklist.md`: 요구사항 반영 위치 추적

## 2. OCR / 분석 서버 판독 결과

업체 공유 응답 기준으로 이미지 업로드 후 아래 값은 받을 수 있습니다.

```json
{
  "scan_id": 101,
  "mode": "overview",
  "next_action": "MOVE_LEFT",
  "next_action_mm": 80,
  "reason": "retry_target_is_on_left_side",
  "target_slot_id": 2,
  "read_success_count": 7,
  "read_fail_count": 1
}
```

확정된 것:

- 스캔 작업 ID
- 분석 단계
- 다음 장비 이동 방향과 거리
- 재확인 대상 slot
- 판독 성공/실패 개수

보류:

- 성공한 slot별 `sku_id`를 받을 수 있는지
- 유통기한 텍스트 또는 OCR 원문 값을 받을 수 있는지
- 수량 판독값을 받을 수 있는지
- 실패 slot의 실패 이유를 받을 수 있는지
- crop 이미지, confidence, requiresReview를 받을 수 있는지
- `target_slot_id`가 실제 Section/Shelf/Slot과 어떻게 매핑되는지

확인하고 싶은 응답 형태:

```json
{
  "scan_id": 101,
  "slot_results": [
    {
      "slot_id": 1,
      "sku_id": "SKU-001",
      "expiry_text": "2026-08-31",
      "qty": 12,
      "read_status": "success",
      "fail_reason": null
    }
  ]
}
```

## 3. 이미지 저장 방식

장비 FastAPI는 `shot-image`에서 JPEG 바이너리를 반환합니다.

보류:

- 촬영 JPEG를 내부 서버에도 저장할지
- 저장한다면 `originalImageUrl`을 어떤 API가 내려줄지
- Alert / Zone Event / Expiry OCR에서 같은 snapshot URL을 공유할지
- before/after 이미지를 언제 저장할지

## 4. Zone Detail 표현 방식

확정된 것:

- Zone 안에 여러 Section을 보여줍니다.
- 최소 클릭 단위는 Section입니다.
- 이전 `60 * 75` 유닛 기준은 사용하지 않습니다.

보류:

- 2D Layout을 실제 좌표 기반으로 그릴지, 고정 그리드 기반으로 먼저 구현할지
- Section 박스 안에 SKU ID만 보여줄지, SKU 개수까지 보여줄지
- Section 상세를 우측 패널로 열지, 별도 화면/모달로 열지

## 5. 재고 이벤트 표시 기준

확정된 것:

- 단순 입고, 출고, 수량 변경, picking, placing은 이벤트 이력으로 조회합니다.
- 조치가 필요한 이벤트만 Alerts로 승격합니다.
- abnormal은 Alerts에 노출합니다.

보류:

- picking/placing 중 어떤 조건에서 Alert로 승격할지
- 재고 이벤트 원본 로그와 운영 이력 테이블을 백엔드에서 분리할지
- Inventory 상세와 Zone Detail 상세에서 이벤트 컬럼을 어디까지 동일하게 둘지

## 6. Alert 처리 세부 정책

확정된 것:

- 현장 재고 관리자와 재고 운영 관리자의 Alert 처리 권한은 동일하게 둡니다.
- 역할별 차이는 처리 권한이 아니라 조회 가능한 Scope와 감독 범위입니다.
- 상태값은 `pending`, `in_process`, `completed`, `cancelled`를 사용합니다.

보류:

- 상태 변경 이력을 별도 Timeline으로 남길지
- `cancelled` 사유 입력을 필수로 둘지
- Alert 상세에서 snapshot을 필수로 보여줄지, 있는 경우에만 보여줄지

## 7. Rule-based 기준값

확정된 것:

- 재고 부족 기준은 SKU별 안전 재고 / 위험 재고 기준을 우선합니다.
- Section 점유율은 부족 Alert의 기본 판정 기준이 아니라 공간 상태 보조 표시입니다.

보류:

- SKU별 안전 재고와 위험 재고 초기값을 어떻게 입력할지
- 유통기한 위험 기준을 D-7, D-30 등 몇 단계로 나눌지
- Top 기준을 Top 3 / Top 5 고정 개수로 둘지, 상위 비율로 둘지

## 8. 발주 / 요청 MVP 범위

확정된 것:

- 발주 API 호출은 MVP에 포함하지 않습니다.
- `발주 신청` 버튼은 API 미연동 placeholder입니다.

보류:

- MVP에서 현장 요청 데이터를 실제 저장할지, 화면 placeholder로만 둘지
- 발주 품목 화면을 Operational Stats 내부 패널로 둘지, 별도 화면으로 둘지

## 9. 화면 표시명

확정된 것:

- `재고 > SKU별`은 Inventory입니다.
- `재고 > ZONE별`은 Zone Detail입니다.
- Inventory 내부 탭 구조가 아니라 사이드바 그룹 구조입니다.

보류:

- 최종 화면 표시명을 한국어로 고정할지, 영어와 병기할지
- `Expiry Tracking / FEFO`, `Alerts`를 화면에서 어떤 한국어 메뉴명으로 표시할지
