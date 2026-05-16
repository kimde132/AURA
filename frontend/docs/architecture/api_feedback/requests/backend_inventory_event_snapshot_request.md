# Inventory Event Snapshot — Backend API 협의 제안서

> **작성**: Frontend (BK)
> **공유일**: 2026-05-16 (DRAFT — backend 회신 대기)
> **Swagger**: https://k14s302.p.ssafy.io/api/v1/docs
> **커버 페이지**: 03-3 Section Detail (Recent Section Events Action column)
> **참고 문서**:
> - [page_layout_outline.md §03-3](../../page_layout_outline.md) (Recent Section Events 표)
> - [adr_024_analysis_server_pipeline.md](../../../../../docs/adr/adr_024_analysis_server_pipeline.md) (분석 서버 인터페이스 — image 필드 미정의)
> - [SectionDetailPage.js renderEventRow](../../../../src/components/zone/SectionDetailPage.js) (현재 eye 버튼은 dead button)
> - [internal_service.py:317-332](../../../../../backend/app/services/internal_service.py) (inventory_event document insert 지점)

본 문서는 Section Detail의 **Recent Section Events 행마다 "촬영 snapshot 미리보기"** UI를 제공하기 위한 backend 측 schema/endpoint 제안입니다. **Backend 시점에서 더 적절한 해법 / 다른 schema가 있으시면 그쪽을 우선해주시면 됩니다.** 합의된 내용은 §5에 결과로 정리합니다.

각 항목은 **왜 필요한가 / 현재 갭 / 추천안 (확신도 표시) / 대안** 구조로 정리했습니다.

---

## 1. 진척 요약

| 항목 | 우선순위 | 적용 상태 | 비고 |
|---|---|---|---|
| §3.1 inventory_event ↔ snapshot 연결 hook | 🟡 | ⏳ 미시작 | `scan_id` 이미 존재. endpoint만 신설 |
| §3.2 분석 서버 응답에 image_url 추가 | 🟡 | ⏳ 미시작 | ADR-024 미결 항목과 함께 결정 |
| §3.3 manual inbound event 분기 | 🔵 | ⏳ 결정만 필요 | snapshot 없음으로 응답 통일 |
| §3.4 보존 정책 | 🔵 | ⏳ backend 인프라 결정 사항 | 30일 후보 (가벼운 추정) |

🟡 = MVP 진입 시 frontend가 의존하는 항목 / 🔵 = 정책 합의 필요하지만 frontend 코드 영향은 작음

---

## 2. 배경 — 왜 필요한가

03-3 Section Detail의 Recent Section Events 표 ([wireframe 02-3_section_detail](../../../wireframes/) 정합) Action 컬럼에 eye(visibility) 아이콘 버튼이 있습니다. 현재 frontend는 이 버튼을 dead button으로 렌더링하고 있고 ([SectionDetailPage.js:346-348](../../../../src/components/zone/SectionDetailPage.js)) 클릭 시 동작 없음입니다.

본래 의도는 다음과 같습니다:

- 현장 운영자가 "왜 이 시점에 이 수량 변화가 났지?" 의문이 들 때
- 해당 시점의 카메라 촬영 이미지를 열어 시각적으로 확인
- AI 분석 결과(FEFO 위반, 매핑 실패 등)와 함께 cross-check

이를 위해 backend로부터 **이벤트당 1장 이상의 이미지**를 가져올 수 있어야 합니다.

---

## 3. 제안 항목

### 3.1 inventory_event ↔ snapshot 연결 hook (🟡 핵심)

**왜 필요한가**

frontend는 event row에서 image fetch trigger를 보낼 reference key가 필요합니다.

**현재 갭**

[internal_service.py:317-332, 388-404](../../../../../backend/app/services/internal_service.py) 의 inventory_event document insert 시 다음 필드가 이미 들어갑니다:

```
event_id, site_id, event_type, zone_id, section_id, sku_id,
before_qty, after_qty, delta_qty, fefo_compliant, detected_by,
batches_affected, scan_id, created_at
```

여기 `scan_id`가 이미 있다는 것이 결정적입니다. inventory_event 자체에 image_url을 박을 필요 없이 **`scan_id`를 hook으로 image를 lazy fetch**할 수 있습니다.

**추천안 — 확신도 높음**

신규 endpoint:

```
GET /scan-sessions/{scan_id}/snapshots
  ?section_id={int}    # optional, 동일 scan 내 multi-section 분리 (현재 scan은 1 section 고정이라 미적용 가능)
  ?slot_id={int}       # optional, item 단위 zoom-in (Phase 2)
```

응답 schema:

```json
{
  "success": true,
  "data": {
    "scan_id": 12345,
    "section_id": 42,
    "snapshots": [
      {
        "snapshot_id": "snap_abc123",
        "url": "https://...",
        "captured_at": "2026-05-16T14:20:01Z",
        "kind": "section_overview",       // section_overview | slot_zoom | retry
        "slot_id": null,                  // slot_zoom일 때만
        "expires_at": "2026-06-15T..."    // optional, 보존 정책에 따라
      }
    ]
  }
}
```

Frontend는 inventory_event 응답의 `scan_id`를 가지고 이 endpoint를 lazy 호출합니다. event list 응답에는 URL을 inline하지 않습니다 (N+1 문제와 URL pre-signing 비용 절감).

**대안**

- (B) inventory_event document에 `image_urls: [str]` 인라인 — 단순하지만 event list 응답 payload가 커지고, signed URL 만료 시 list 응답 caching 정책 충돌
- (C) `GET /inventory/events/{event_id}/snapshots` — scan_id 노출 안 하고 event_id로만 라우팅. inventory_event를 통하지 않는 다른 snapshot 소비처(예: 알림 상세)가 생기면 중복 endpoint 필요해짐

**확신 근거**: scan_id를 hook으로 쓰면 (1) inventory_event document 변경 0, (2) manual inbound event는 자연스럽게 snapshot 없음 (scan_id null), (3) scan_logs도 같은 endpoint로 접근 가능. 확장성 측면에서 우월.

### 3.2 분석 서버 응답에 image_url 추가 (🟡 핵심)

**왜 필요한가**

§3.1 endpoint가 반환할 URL이 어디서 오는지, 분석 서버 → device_control_api → backend로 전파되는 흐름에서 정의가 필요합니다.

**현재 갭**

- [ADR-024](../../../../../docs/adr/adr_024_analysis_server_pipeline.md) 에 image 관련 필드 정의 0건
- [internal_service.py:91-118](../../../../../backend/app/services/internal_service.py) 의 `slot_results` entry에서 backend가 받는 필드는 `confidence, item_id, barcode, ocr_text, expiry_date, read_success, read_method, section_id` 정도이고 **image URL 없음**
- [monitoring.py:20](../../../../../backend/app/models/monitoring.py) 의 `failure_image_url`은 응답 모델에 reserve만 되어 있고 [internal_service.py:_log_failure](../../../../../backend/app/services/internal_service.py) 가 실제로는 박지 않음

**추천안 — 확신도 중간 (분석 서버/임베디드 측 사정 미상)**

분석 서버 응답 payload에 `image_url` 또는 `frame_image_url` 필드 추가를 분석 서버 담당팀과 협의:

```
slot_results: [
  {
    section_id, item_id, confidence,
    barcode, ocr_text, expiry_date, read_success, read_method,
    + "frame_image_url": "https://..."    // 신규
  }
]

slot_depth: [
  {
    section_id, depth_mm,
    + "section_overview_image_url": "https://..."   // 신규 (section 단위 1장)
  }
]
```

이미지 호스팅 책임은 **분석 서버 측**으로 가는 게 자연스럽습니다 (분석 서버가 카메라 raw frame을 받아 처리하므로 원본을 들고 있음). backend는 URL만 reference하고 직접 저장하지 않습니다.

**대안**

- (B) backend가 분석 서버 응답을 받을 때 image binary도 함께 받아서 backend 측 객체 스토리지(MinIO 등)에 재저장. 백엔드/인프라 부담 ↑, 분석 서버 image retention 정책에 무관해짐
- (C) 임베디드 측이 직접 객체 스토리지에 업로드 후 URL만 분석 서버 → backend로 전달. 임베디드 부담 ↑, 인증 분배 복잡

**확신 근거가 약한 부분**: 분석 서버 실제 인프라(URL 호스팅 가능 여부, 저장 기간, 인증)를 frontend가 모릅니다. **이 항목은 분석 서버 담당팀 회신이 필요합니다.**

### 3.3 manual inbound event 분기 (🔵 정책)

**왜 필요한가**

`POST /inventory/inbound` ([inventory_service.py:539-587](../../../../../backend/app/services/inventory_service.py)) 로 들어오는 manual 입고는 scan 흐름과 무관하므로 **영구히 snapshot이 없습니다.** Frontend가 이를 알아야 eye 버튼을 분기 처리할 수 있습니다.

**현재 갭**

현재 inventory_event 응답에는 `detected_by` 필드가 있지만 ([internal_service.py:328](../../../../../backend/app/services/internal_service.py) 의 `"detected_by": "system"`), manual inbound 등록 시에는 inventory_event 자체가 생성되지 않는 것으로 보입니다 (register_inbound 흐름에서 inventory_event insert 코드 없음). **이게 의도된 동작인지 확인 필요**.

**추천안 — 확신도 중간 (backend 결정 필요)**

옵션 A: manual inbound도 inventory_event를 적재한다 (`detected_by="manual"`, `scan_id=null`). 일관된 audit trail 확보.
옵션 B: manual inbound는 events에 적재하지 않는다. UI에서 Recent Events 표시 자체가 안 됨.

Frontend 입장에서는 **옵션 A가 선호**됩니다. Recent Events에서 manual 입고도 보여야 audit log로서 의미가 있고, eye 버튼은 `scan_id == null || detected_by === 'manual'` 일 때 hide/disable로 분기합니다.

**확신 근거가 약한 부분**: backend가 manual inbound event를 어떻게 처리할지가 비즈니스 도메인 결정입니다. backend 담당팀 회신 필요.

### 3.4 snapshot 보존 정책 (🔵 정책)

**왜 필요한가**

frontend가 expired URL을 받았을 때 graceful fallback (예: "이 이벤트의 snapshot은 N일 정책에 따라 만료되었습니다") 처리를 해야 합니다.

**현재 갭**

분석 서버/임베디드 측 image 저장 기간이 정의되어 있지 않습니다.

**추천안 — 확신도 낮음 (순수 추정)**

- 보존 기간: **30일** (감사 / 트레이싱 목적, 단순 운영 image이므로 길게 갈 필요 없음)
- 단, **FEFO 위반 등 alert 트리거 이벤트는 90일** (감사 증빙 가치 ↑)
- frontend는 응답에 `expires_at` 필드가 있으면 만료 전 안내, 만료 후 fallback UI

**확신 근거가 약한 부분**: 스토리지 비용, 감사/규정 요구사항, 분석 서버 자체 보존 정책에 따라야 합니다. backend/인프라 담당팀 회신 필요.

---

## 4. 핵심 결정 사항 요약 (Backend 회신 요청)

회신해주시면 frontend 진행 가능한 형태로 정리:

| # | 결정 항목 | Frontend 추천 | Backend 회신 필요 |
|---|---|---|---|
| 1 | `GET /scan-sessions/{scan_id}/snapshots` endpoint 신설 가부 | ✅ 신설 권장 | 가능한 ETA, 응답 schema |
| 2 | 분석 서버 응답에 image_url 필드 추가 가부 | ✅ 분석 서버 측 호스팅 권장 | 분석 서버 담당팀 회신 |
| 3 | manual inbound도 inventory_event 적재할지 | ✅ 적재 권장 (`detected_by="manual"`, `scan_id=null`) | backend 판단 |
| 4 | snapshot 보존 기간 | 30일 (alert 트리거 시 90일) | backend/인프라 정책 |
| 5 | 이미지 URL 인증 방식 (signed URL? backend proxy?) | (frontend 의견 없음) | backend/인프라 정책 |

---

## 5. 합의 결과 (Backend 회신 후 채울 영역)

> 본 섹션은 backend 회신 이후 채워집니다. 회신이 오면 §3 각 항목의 추천안과 비교하여 합의된 schema를 정리합니다.

(빈 상태 — 회신 대기)

---

## 6. Frontend 측 작업 분리 (참고)

backend 합의 전후로 frontend가 할 수 있는 작업을 분리:

**합의 전 (가능)**
- Recent Events row의 `scan_id` / `detected_by` 필드 노출 (현재 mock에 이미 있음)
- eye 버튼을 `scan_id == null` 일 때 disabled로 분기 (manual 케이스 미리 대비)

**합의 후 (필요)**
- `GET /scan-sessions/{scan_id}/snapshots` API client 추가
- Snapshot 미리보기 모달 컴포넌트 신규
- eye 버튼 click → modal open + lazy fetch
- 만료 URL fallback UI

---

## 7. 작성자 주

본 제안서의 §3.1 (`scan_id` hook + lazy endpoint) 은 확신도 높음이지만, §3.2 (분석 서버 응답 확장)와 §3.4 (보존 정책)는 frontend가 분석 서버/인프라 사정을 모르는 상태에서의 추정입니다. **합의 과정에서 뒤집힐 가능성이 큰 항목**이니 적극 피드백 부탁드립니다.

특히 다음을 frontend가 확인하지 못했습니다:
- 분석 서버 측이 image URL을 응답에 포함할 수 있는 인프라 (호스팅 / 인증 / retention)
- backend가 직접 image storage 책임을 질지 (대안 §3.2-B)
- manual inbound가 inventory_event를 만들지 않는 것이 의도된 동작인지 (§3.3)
- 임베디드(ESP32 등)가 raw frame을 어디로 보내는지

이 부분은 backend / 분석 서버 / 임베디드 담당팀이 frontend보다 훨씬 잘 아시므로 본 제안서를 출발점으로만 활용해주시고, 실제 합의 schema는 backend 시점이 우선입니다.
