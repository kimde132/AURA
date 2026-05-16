# Alerts 도메인 — Backend API Agreements

> **작성**: Frontend (BK)
> **최초 요청일**: 2026-05-10
> **Swagger**: https://k14s302.p.ssafy.io/api/v1/docs
> **커버 페이지**: 05 Alert List + 06 Alert Settings + 02-2 SKU Detail의 "관련 알림" 영역 + TopBar NotificationBell (Phase 5+ 도입)
> **참고 문서**:
> - [page_data_requirements.md §7~9](../../../specs/page_data_requirements.md) (Alert List / Alert Settings 데이터)
> - [page_layout_outline.md §10~11](../../../specs/page_layout_outline.md) (UI 블록)
> - [backend_dashboard_agreements.md](backend_dashboard_agreements.md) (선례 패턴)
> - [99_api_design_decisions.md](../../../../../docs/99_api_design_decisions.md) (backend ADR)
> - [docs/adr/adr_012_alert_scheduler_policy.md](../../../../../docs/adr/adr_012_alert_scheduler_policy.md) (알림 스케줄러)

본 문서는 Alerts 도메인 페이지 작업 진입을 위해 backend에 요청하는 API 보강 사항을 정리합니다. 합의된 내용은 §5에 결과로 갱신 → 단일 진실 소스.

**구조**: §1~§2 도메인 공통, §3 페이지군별 요청.
- §3.1~3.2: 02-2 SKU Detail의 "관련 알림" 영역 (즉시 필요)
- §3.3~3.4: 05 Alert List (Phase 5)
- §3.5~3.6: 06 Alert Settings + TopBar NotificationBell

---

## 1. 현재 보유 endpoint (확인 완료, 2026-05-10)

[backend/app/api/v1/alerts.py](../../../../../backend/app/api/v1/alerts.py) 기준:

| Endpoint | Method | 현재 query / body | 용도 |
|---|---|---|---|
| `/alerts` | GET | `status`, `alert_type`, `severity`, `page`, `limit` | 알림 목록 |
| `/alerts/{alert_id}` | PATCH | body: status | 알림 상태 변경 |
| `/alerts/settings` | GET | — | 알림 설정 조회 |
| `/alerts/settings/{alert_type}` | PATCH | body: threshold_value, is_active | alert_type별 설정 변경 |

추가로 [adr_012_alert_scheduler_policy](../../../../../docs/adr/adr_012_alert_scheduler_policy.md) 기반:
- 알림은 backend 스케줄러가 자동 생성 → alerts 컬렉션 insert → Socket.io emit (`'alert'` 이벤트)
- alert_type: `expiry_warning` / `expiry_critical` / `stock_low` / `stock_shortage` / `stock_empty` / `fefo_violation`

### 1.1 `/alerts` 현재 응답 shape ([alerts.py 모델](../../../../../backend/app/models/alerts.py) 분석 결과)

```json
{
  "success": true,
  "data": {
    "unread_count": 5,
    "items": [
      {
        "alert_id": "alert-001",
        "alert_type": "stock_shortage",
        "severity": "critical",
        "title": "재고 부족",
        "message": "Aspirin 500mg 재고가 안전 재고 미만입니다",
        "target": { "sku_id": "sku-001", "zone_id": "zone-A" },
        "status": "unread",
        "created_at": "2026-05-09T14:23:00Z"
      }
    ],
    "total_count": 12
  },
  "message": null
}
```

### 1.2 Layout outline §10과의 차이 (reconcile 필요)

| 항목 | Backend (실제) | Layout outline §10 | 비고 |
|---|---|---|---|
| `status` enum | `unread` / `read` / `dismissed` (3단계) | `pending` / `in_process` / `completed` / `cancelled` (4단계) | **이름·개수 차이** — 통일 필요 |
| `severity` / `priority` | `severity` 3단계 (`info`/`warning`/`critical`) | `priority` 4단계 (`low`/`medium`/`high`/`critical`) | **`priority`는 frontend가 layout에 임의 박은 개념**. backend는 `severity`만 사용 — `priority` 제거하고 `severity`로 통일 권장 |
| `description` | 없음. 대신 `title` + `message` 두 필드 자유 텍스트 | `description` 단일 | 자유 텍스트라 다국어 분기 어려움 |
| 위치 | `target: dict[str, Any]` (sku_id, zone_id 들어가지만 raw) | `zoneId/Name`, `sectionId/Name` denormalize | 99_api §4 정합 적용 |
| `unread_count` | ✅ 응답에 자동 포함 | layout엔 별도 표기 없지만 TopBar Bell에 사용 가능 | 🎉 별도 endpoint 불필요 |
| `alert_type` | free string (enum 강제 X) | 4종 (stock_shortage / validity_risk / device_issue / abnormal_access) | backend는 자유롭게 추가 가능. frontend는 알려진 type만 i18n 매핑 |

---

## 2. 글로벌 합의 (Dashboard / Inventory 선례와 동일)

| 항목 | 정책 |
|---|---|
| envelope | `{ success, data, message }` |
| 응답 case | snake_case + frontend `core/normalize.js` camelCase 변환 |
| Accept-Language | 다국어 지원 (`display_name` 패턴, 99_api §3) |
| 시각 필드 | ISO 8601 |
| denormalize | `sku_name` / `zone_name` / `section_name` 응답 포함 (99_api §4) |
| 라벨 | enum 코드 그대로 (`alert_type`, `severity`, `status`), 다국어 라벨은 frontend i18n (99_api §9) |

---

## 3. 요청 항목

### 3.1 `GET /alerts`에 `sku_id` / `section_id` / `zone_id` query 파라미터 추가 — 🔴 즉시 필요

**용도**: 페이지별 관련 알림 필터링.
- `sku_id`: 02-2 SKU Detail의 "관련 알림" 영역 — 해당 SKU 알림만
- `section_id`: 03-3 Section Detail의 Related Alerts 영역 — 해당 Section 알림만 (기본 화면 3개, "View All" 클릭 시 Alert List로 `section_id` 필터 인계)
- `zone_id`: 03-2 Zone Detail의 Zone 단위 알림 (선택)

**현재 한계**: query에 `sku_id` / `section_id` / `zone_id` 모두 없음. frontend가 전체 알림 목록 받아서 client-side에서 매칭 → 비효율 + 페이지네이션 너머 알림 누락 위험.

**제안**:
```
GET /alerts?sku_id=sku-001&status=pending&limit=10
GET /alerts?section_id=sec-A1&limit=3      ← Section Detail 기본 화면
GET /alerts?zone_id=zone-A&limit=10
```

> 03-3 Section Detail의 Related Alerts는 기본 3개만 표시하고 "View All" 클릭 시 Alert List로 이동하면서 section_id 필터를 그대로 쿼리로 사용하는 흐름. 이렇게 backend 페이지네이션을 활용하면 누락 없이 안전.


### 3.2 `/alerts` 응답 row schema 보강 — §1.2 차이 reconcile

§1.2의 backend 실제 schema와 layout outline §10의 차이를 다음 방향으로 정리 요청:

#### A. `status` 3단계 → 4단계로 확장

backend 현재 `unread / read / dismissed` (3단계)는 "본 적 있나 / 없나 / 무시" 흐름이라 운영자의 조치 진척(`처리 중` / `처리 완료` 분리)을 표현하기 어렵습니다. 운영자 actionable 흐름을 위해 4단계로 확장 요청:

| 단계 | 의미 | 운영자 액션 |
|---|---|---|
| `pending` | 미확인 (= 기존 `unread`) | 알림 도착, 아직 안 봄 |
| `in_process` | 확인 후 처리 중 | 운영자가 상세 진입 + 조치 시작 (재고 보충 발주 / 장비 점검 등) |
| `completed` | 조치 완료 | 보충 도착 / 점검 완료 / 유효성 회복 등 |
| `cancelled` | 취소 (= 기존 `dismissed` 유사) | 오탐지 또는 운영자 판단으로 처리 안 함 |

운영 추적: 알림이 발생 → 운영자가 인지(pending → in_process) → 조치 → 완료(completed) 흐름이 가장 자연스러움. 처리 진척이 list에서 보여야 후속 알림 우선순위 판단 가능.

#### B. `severity` 통일 + `priority` 개념 제거

`priority`는 frontend가 layout 시점에 임의로 박은 개념. backend는 `severity` 3단계로 충분. **layout outline §10 `priority` 표기를 `severity`로 변경**하고 frontend / backend 모두 `severity` 단일 enum 사용.

#### C. `target` dict denormalize — alert_type별 schema 가이드

**denormalize란?**: 정규화된 DB(별도 테이블)에서 join으로 얻을 수 있는 보조 정보를 응답 시 미리 풀어서 같이 보내는 패턴. 예: `target.sku_id`만 보내면 frontend는 SKU 이름 따로 조회해야 하지만, `target.display_name`까지 같이 보내주면 frontend 호출 1회로 끝남.

99_api §4 정합 — `target` dict 안에 ID + 이름 같이.

**alert_type별 target schema 가이드** (backend 사전 정의 권장):

| alert_type | target 필드 |
|---|---|
| `stock_shortage` / `stock_low` / `stock_empty` | `sku_id`, `display_name`, `zone_id`, `zone_name`, `section_id`, `section_name`, `current_qty`, `safety_stock`, `before_qty`, `after_qty` |
| `expiry_warning` / `expiry_critical` | `sku_id`, `display_name`, `lot_id`, `batch_id`, `expiry_date`, `days_remaining`, `zone_id`, `zone_name`, `section_id`, `section_name` |
| `fefo_violation` | `sku_id`, `display_name`, `lot_id`, `expected_lot_id` (FEFO 위반 시 어느 lot이 먼저 나갔어야 하는지), `zone_id`, `zone_name` |
| `device_issue` | `device_id`, `device_name`, `device_type` (`camera` / `plotter`), `zone_id`, `zone_name`, `issue_code` (`stream_timeout` / `heartbeat_lost` 등) |
| `abnormal_access` 🔵 | `zone_id`, `zone_name`, `section_id`, `section_name`, `snapshot_url`, `event_id`, `detected_at` |

> 🔵 **`abnormal_access` 알림은 Post-MVP** ([기능명세서 F-022](../../../../../docs/03_기능_명세.md) 명시). 본 alert 응답 schema 결정은 미리 해두되, 활성화는 Post-MVP에서. `detected_action` (picking / placing / abnormal) / `confidence` 같은 행동 분석 정보는 alert layer가 아니라 **03 Zone/Section Detail의 행동 이벤트 row** ([page_data_requirements §8](../../../specs/page_data_requirements.md))에 들어감. 03 Zone 작업 진입 시점에 별도 정리.

`Any` dict 유지하되 alert_type별 어떤 필드가 들어가는지 backend 코드/문서로 사전 정의. frontend는 alert_type 보고 type-safe하게 target 매핑.

> 모든 alert_type에 공통적으로 `zone_id` / `zone_name`은 거의 다 들어감 (위치 표시용). `sku_id` / `display_name`은 SKU 관련 알림에만.

#### D. `title` + `message` → `alert_type` 코드 + `params` 구조로 변경 — params 가이드

99_api §9 정합 — backend는 코드값 + params만, frontend i18n으로 다국어 매핑. 알림 유형 정해진 패턴이라 사전 등록 가능.

**현재**:
```json
{
  "title": "재고 부족",
  "message": "Aspirin 500mg 재고가 안전 재고 미만입니다"
}
```

**제안 — `params`는 §3.2.C target과 일부 중복되니 통합 또는 같은 정보 활용**:

두 가지 옵션 검토 결과 — **Frontend는 옵션 2 권장**합니다. backend 측 의견에 따라 결정.

**옵션 1: `params` 별도 필드 + `target`은 식별자 전용**
```json
{
  "alert_type": "stock_shortage",
  "params": {
    "display_name": "Aspirin 500mg",
    "current_qty": 2,
    "safety_stock": 5
  },
  "target": { "sku_id": "sku-001", "zone_id": "zone-A" }
}
```

| 장점 | 단점 |
|---|---|
| 역할 분리 명확 (식별자 / 메시지 변수) | display_name 같은 정보 중복 (params + target 양쪽에 들어감) |
| | backend가 두 dict 각각 채워야 해서 작업 ↑ |

**옵션 2: `target` 하나로 통합 (DRY) — Frontend 권장 ⭐**
```json
{
  "alert_type": "stock_shortage",
  "target": {
    "sku_id": "sku-001",
    "display_name": "Aspirin 500mg",
    "current_qty": 2,
    "safety_stock": 5,
    "zone_name": "Zone A"
  }
}
// frontend는 t(`alertMessage.${alert_type}`, target)으로 i18n 템플릿에 target 필드 직접 삽입
```

| 장점 | 단점 |
|---|---|
| DRY — 정보 한 곳에 / backend는 한 dict만 채움 | target dict가 비대해질 수 있음 |
| frontend는 target 그대로 i18n 템플릿에 활용 | alert_type별 target schema 명확히 정의 필요 (§3.2.C 표가 그 가이드) |

→ Frontend는 옵션 2로 mock 작성 진행. backend 측에서 옵션 1이 합리적이라 판단되면 frontend가 어댑터 추가 (5-10줄)로 흡수 가능.

**Frontend i18n 사전 (예시)**:

```js
// core/i18n/ko.js
alertMessage: {
  stock_shortage:    "{display_name} 재고 부족 (현재 {current_qty}, 안전선 {safety_stock})",
  stock_empty:       "{display_name} 재고 0",
  expiry_warning:    "{display_name} 유통기한 {days_remaining}일 남음 (Lot {lot_id})",
  expiry_critical:   "{display_name} 유통기한 임박! ({days_remaining}일 남음)",
  fefo_violation:    "{display_name} FEFO 위반 — Lot {lot_id} 먼저 출고됐어야 합니다",
  device_issue:      "{device_name} 장비 이상 감지 ({issue_code})",
  abnormal_access:   "{zone_name} 비정상 출입 감지 ({detected_at})",
}

// core/i18n/en.js
alertMessage: {
  stock_shortage:    "{display_name} stock shortage (current {current_qty}, safety {safety_stock})",
  ...
}
```

**Frontend 사용**:
```js
import { tWithParams } from '../core/i18n/index.js';
const message = tWithParams(`alertMessage.${alert.alert_type}`, alert.target);
// → "Aspirin 500mg 재고 부족 (현재 2, 안전선 5)"
```

> 이 변경이 부담이면 차선책: backend가 `Accept-Language` 따라 `title`/`message` 자체를 다국어 분기 (99_api §3 패턴, sku_name → display_name과 동일).

### 3.3 `/alerts` 추가 query — Alert List 페이지 진입 시점 (Phase 5)

운영자가 알림 list 페이지에서 마주하는 기본 흐름은 **"미확인(pending) 알림에 조치"** 입니다. 완료된 알림은 default로 안 보여주고, 필요할 때만 "전체보기" 토글로 불러오는 패턴이 자연스러움.

#### 권장 UX 흐름 + 그에 맞는 query

```
Default View (운영 actionable):
  ?status=pending  (또는 unread, §3.2 reconcile 결과 따라)
  sort = severity desc → created_at desc
  필터: alert_type / sku_id

"전체보기" 토글:
  status filter 해제 (모든 상태 표시)
```

#### 즉시 필요 query (Phase 5)

| query | 사용 |
|---|---|
| `status` | default `pending` 자동 적용. 토글 시 해제 |
| `alert_type` | 재고/유통기한/장비/이상행동 카테고리 필터 |
| `sku_id` | 특정 SKU 관련 알림 (이미 §3.1) |
| `sort_by=severity&order=desc` (default) | 긴급 알림 상단 |

#### Post-MVP (운영 데이터 누적 후 재검토)

| query | 사유 |
|---|---|
| `priority` filter | severity 통일하면 별도 priority 필터 불필요 (§3.2.B) |
| `search` | 알림 100건+ 누적되면 의미 있음. 초기엔 우선순위 낮음 |
| `start_date` / `end_date` | "지난 주 알림" 같은 retrospective 분석용. 운영 안정화 후 |
| `sort_by` 다양한 옵션 | default severity desc로 충분, 옵션은 사용자 피드백 후 |

→ Phase 5 즉시 합의: `status`, `alert_type`, `sku_id`, default sort. 나머지는 운영 데이터 누적 후 재검토.

### 3.4 `/alerts` 응답에 카운트 필드 2개 추가 — Summary chips + TopBar Bell

Layout outline §10 상단에 **Summary chips** 표시 — 운영자가 알림 진행 상황을 한눈에 보고 우선순위 판단. TopBar NotificationBell도 미확인 카운트 표시 필요.

**기존 응답**:
```json
{
  "unread_count": 5,    // ← 유지 (Pending chip + Bell 뱃지)
  "total_count": 12,    // ← 유지 (전체 알림 — 검색/필터된 후 카운트)
  "items": [...]
}
```

**추가 요청 (2개)**:
```json
{
  "unread_count": 5,
  "in_process_count": 2,     // ⭐ 신규 — 운영자 조치 중인 건수
  "critical_count": 1,       // ⭐ 신규 — severity=critical (cross-status, 긴급 강조용)
  "total_count": 12,
  "items": [...]
}
```

**사유**: 운영자는 "현재 처리해야 할 게 몇 개 / 이미 손대고 있는 게 몇 개 / 그 중 긴급한 게 몇 개"를 한 줄로 봐야 우선순위 판단 가능. 매번 list 호출해서 frontend에서 카운트 세는 건 페이지네이션 너머 항목을 못 잡고, 별도 summary endpoint를 만들면 호출 수만 늘어남. **기존 `/alerts` 응답에 두 필드 추가**가 가장 효율적.

**Summary chips 구성** (Layout §10 — 4 chip → 3 chip 단순화):

| chip | 출처 | 의미 |
|---|---|---|
| `Pending` | `unread_count` | 운영자가 아직 안 본 미확인 알림 |
| `In Process` | `in_process_count` (신규) | 조치 중 |
| `Critical` | `critical_count` (신규) | severity=critical 긴급 (status 무관) |

> `Completed` / `Cancelled`는 chip 미노출 — 운영자 actionable이 아님. "전체보기" 토글 시점에 list에서만 확인.

**TopBar Bell**: `unread_count` 그대로 활용 (별도 endpoint 불필요).

### 3.5 `/alerts/settings` 응답 schema — 06 Alert Settings 페이지 (Phase 5)

[page_layout_outline §11 (Alert Settings)](../../../specs/page_layout_outline.md) 기준 두 영역:

**Stock Thresholds** (SKU별 기준치):
```json
{
  "sku_id": "sku-001",
  "display_name": "Aspirin 500mg",
  "current_qty": 13,
  "standard_qty": 20,
  "safety_stock": 5,
  "alert_when": "below_safety_stock"
}
```

**Alert Rules** (Validity / Device / Abnormal Access):
```json
{
  "rules": [
    {
      "alert_type": "expiry_warning",
      "is_active": true,
      "warning_days": 30,
      "critical_days": 7
    },
    {
      "alert_type": "device_issue",
      "is_active": true,
      "heartbeat_timeout_sec": 60,
      "stream_timeout_sec": 30,
      "collection_delay_min": 5
    },
    {
      "alert_type": "abnormal_access",
      "is_active": false,
      "detection_rule": null,
      "action_required": null
    }
  ]
}
```

> 06 Alert Settings 작업 진입 시점에 세부 schema 확정. 본 §3.5는 placeholder.

### 3.6 Socket.io `alert` 이벤트 payload 확정 (Phase 6)

[adr_010_socketio](../../../../../docs/adr/adr_010_socketio.md) + [adr_012_alert_scheduler_policy](../../../../../docs/adr/adr_012_alert_scheduler_policy.md) 기반 — Phase 6 socket 활성화 시 받는 push 이벤트:

```javascript
socket.on('alert', (payload) => {
  // payload는 §3.2의 alert row schema와 동일한 형태가 이상적
});
```

> Phase 6 진입 시점에 backend와 payload schema 합의. 본 §3.6은 placeholder.

---

## 4. Frontend 자체 처리 (backend 변경 X)

| 항목 | 처리 방법 |
|---|---|
| `receivedAt` | `core/http.js`가 Date.now() 박음 (M1) |
| alert_type별 아이콘 | frontend가 mapping (`expiry_*` → 시계, `stock_*` → 박스, `device_*` → 카메라 등) |
| severity별 색 | CSS 클래스 (`bg-severity-critical` 등) |
| 다국어 라벨 | `core/i18n` (한국어 `재고 부족` / 영어 `Stock shortage` 분기) |
| 미확인 카운트 폴링 (Phase 5) | Phase 6 socket 활성화 전엔 30초 간격 polling 검토 |

---

## 5. 합의 결과 (backend 회신 후 갱신)

### 5.1 02-2 SKU Detail "관련 알림" (§3.1, §3.2)

> **갱신 2026-05-15 (audit)**: backend 코드 cross-check 결과 §3.1/§3.2.A/§3.2.B/§3.2.C는 모두 구현 완료. §3.2.D는 backend가 옵션 1 (title/message 자동 생성) 채택 + target denormalize 병행 → **하이브리드**.

| 항목 | 요청 | 결과 |
|---|---|---|
| 3.1 `GET /alerts`에 `sku_id` / `section_id` / `zone_id` query 추가 | — | ✅ `backend/app/api/v1/alerts.py:29-31` |
| 3.2.A `status` 3단계 → 4단계 (`pending/in_process/completed/cancelled`) | — | ✅ `backend/app/models/alerts.py:11` (AlertStatus Literal) |
| 3.2.B `priority` 개념 제거 + `severity` 단일 enum 통일 | — | ✅ `backend/app/models/alerts.py:10` (AlertSeverity Literal — priority 필드 제거됨) |
| 3.2.C `target` dict denormalize (`display_name`, `zone_name`, `section_name`) + alert_type별 schema 가이드 | — | ✅ `backend/app/core/alert_jobs.py:247-251, 339-343` (alert 생성 시 target dict에 denormalize 채움) |
| 3.2.D **하이브리드 채택** — backend가 `title`/`message` 자동 생성 (옵션 1 유지) + §3.2.C `target` denormalize 병행 (2026-05-15 frontend가 backend 구현에 맞춰 확정) | — | ✅ `backend/app/core/alert_jobs.py:243,256,335,348` (`title_for()` / `message` 자동 생성) + `:247-251, 339-343` (target에 `display_name` / `zone_name` / `section_name` denormalize). Frontend는 `AlertDetailModal` / `AlertListPage`에서 `a.title` / `a.message`를 그대로 표시하고 `a.target`은 위치 정보 표시에 활용 — backend 출력 활용 |

### 5.2 05 Alert List (§3.3, §3.4)

| 항목 | 요청 | 결과 |
|---|---|---|
| 3.3 추가 query 합의 (`status`, `alert_type`, `sku_id`, sort default 등) | — | ✅ `backend/app/api/v1/alerts.py:26-33` (status / alert_type / severity / sku_id / section_id / zone_id / page / limit 모두 구현) |
| 3.4 응답에 `in_process_count` + `critical_count` 추가 (Summary chips용) | — | ✅ `backend/app/models/alerts.py:28-30` (`pending_count`, `in_process_count`, `critical_count` 모두 AlertsListResponse에 포함) |

### 5.3 06 Alert Settings (§3.5) — Phase 5 진입 시 추가

### 5.4 Phase 6 Socket.io payload (§3.6) — Phase 6 진입 시 추가

---

## 6. 우선순위

| 우선순위 | 항목 | 차단 영향 |
|---|---|---|
| 🔴 즉시 | §3.1 `sku_id` query + §3.2.A~D 응답 schema 4건 reconcile | 02-2 SKU Detail "관련 알림" 작업 차단 |
| 🟡 1차 합의 (Phase 5) | §3.3 추가 query + §3.4 카운트 2건 추가 | 05 Alert List 작업 |
| 🟢 후순위 | §3.5 settings schema, §3.6 socket payload | 06 Alert Settings / 실시간 push (Phase 6) |
| 🔵 Post-MVP | `abnormal_access` 알림 활성화 | F-022 이상행동 감지 (기능명세서 명시) |

🔴 항목만 합의되어도 frontend는 SKU Detail의 관련 알림 영역 mock + 컴포넌트 작업 가능.

---

## 변경 이력

| 일자 | 내용 | 작성자 |
|---|---|---|
| 2026-05-10 | 초안 작성 — 02-2 SKU Detail 진입 위해 §3.1/§3.2 우선 정리. Phase 5/6 항목은 placeholder | Frontend (BK) |
| 2026-05-11 | §5 합의 결과 갱신 — §3.1/§3.2.A~D/§3.4 ✅ 확정 (ADR-019, MongoDB 마이그레이션 완료). §3.2.D는 요청(옵션 2) vs 결과(자유 텍스트 유지)로 reverse. §3.6 Socket.io payload ✅ 확정 (alert 도큐먼트 그대로 emit). §3.3/§3.5 🟡 Phase 5 진입 시 확정 | Backend |
