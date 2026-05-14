# Phase 4 진입 후속 — Backend 검토 공유 문서

> **작성**: Frontend (BK)
> **공유일**: 2026-05-14
> **Swagger**: https://k14s302.p.ssafy.io/api/v1/docs
> **배경**: Phase 4 mock-first UI 채움이 거의 완료된 시점에서 실 API 모드(`VITE_USE_MOCK=false`)로 로컬 검증해보다 발견된 갭들을 정리한 문서입니다. frontend 측에서 자체 우회 / 처리 가능한 부분은 이미 패치 완료 ([변경 이력](#5-frontend-측-패치-이력) 참조). 본 문서는 frontend 시점에서 본 사항을 공유하는 목적이고, **backend 측 사정 / 일정 / 다른 해법이 더 적절할 수 있다**는 점 미리 말씀드립니다. 코드 스니펫이나 schema 예시는 frontend 시점 가설일 뿐이라 다른 방향이 더 좋으시면 환영합니다.

---

## 1. 진척 요약

| 항목 | 우선순위 | 적용 상태 | 차단 영향 |
|---|---|---|---|
| §2.1 `/alerts` 500 — 응답 직렬화 추정 | 🔴 즉시 | ❌ 발생 | 05 Alert List, 02-2 SKU Detail Related Alerts |
| §2.2 `/alerts` status 콤마 묶음 (선택) | 🟡 1차 | ❌ 미지원 | frontend가 두 번 호출로 우회 ✅ |
| §2.3 CORS 헤더 — 에러 응답에도 부착 | 🟡 1차 | ❌ 누락 | 4xx/5xx 시 브라우저 콘솔에 CORS 에러로 표시 (혼란 유발) |
| §2.4 `/analytics/*` period enum 정합 | 🟡 1차 | ❌ frontend가 변환 ✅ | 별도 차단 없음 (frontend 보강 완료) |
| §2.5 `/auth/me` accessScope — Customer/Region/Warehouse 노출 | 🟡 1차 | ❌ zone_ids만 반환 | TopBar breadcrumb 일부 mock fallback (pending §2.26) |
| §2.6 `/admin/users/{user_id}/reset-password-requests` user별 endpoint | 🟢 후순위 | ❌ 글로벌 큐만 있음 | frontend가 호출 제거로 정리 ✅ |

---

## 2. 요청 항목

### 2.1 `/alerts` 500 — 응답 직렬화 추정 — 🔴 즉시

#### 증상

실 API 모드에서 다음 호출이 500을 반환합니다:
- `GET /alerts?sku_id=sku-001&limit=20` — 02-2 SKU Detail 진입 시
- `GET /alerts?page=1&limit=10&sort_by=created_at&order=desc&status=pending` — 05 Alert List 진입 시

응답 body는 text/plain (stack trace로 추정). 에러 응답에 `Access-Control-Allow-Origin` 헤더가 없어 브라우저 콘솔에 CORS 에러로 표시되는데 실제는 backend 500입니다 (§2.3과 같은 케이스).

#### Frontend 시점 추정 원인 (참고)

[backend/app/api/v1/alerts.py:24-43](../../../../../backend/app/api/v1/alerts.py#L24) → [services/alerts_service.py:21-52](../../../../../backend/app/services/alerts_service.py#L21) → [repositories/alerts_repo.py:19-35](../../../../../backend/app/repositories/alerts_repo.py#L19)

frontend 측 코드 추적 결과 `alerts_repo.find_alerts`가 MongoDB doc을 raw로 반환하는 것으로 보였습니다. MongoDB의 `_id` 필드가 `ObjectId` 타입이라 JSON 직렬화 단계에서 걸리는 패턴이 한 가설인데, 실제 traceback 확인하시면 더 정확할 것 같습니다.

Dashboard / Inventory 등 다른 service는 응답 시 `_id` 제외 / 필드 매핑한 dict로 변환하는 패턴이라 같은 흐름으로 가시면 자연스러울 듯합니다 ([dashboard_service.py](../../../../../backend/app/services/dashboard_service.py) vs [alerts_service.py:46-52](../../../../../backend/app/services/alerts_service.py#L46) 비교 참고).

#### 참고 — 한 방향 예시

다른 방향 / 더 적절한 해법 있으시면 그쪽이 우선입니다. 아래는 단순 참고용:

```python
# 옵션 1 — repo 단에서 projection
async def find_alerts(self, ...) -> list[dict[str, Any]]:
    cursor = self.db.alerts.find(f, projection={"_id": 0}).sort(...)
    return await cursor.to_list(length=limit)

# 옵션 2 — service 단에서 매핑
items = [
    {k: v for k, v in d.items() if k != "_id"}
    for d in await self.alerts_repo.find_alerts(...)
]
```

#### Frontend 측 처리 (이미 적용)

- [src/store/skuDetailStore.js](../../../../src/store/skuDetailStore.js): `Promise.allSettled` 적용 — alerts 실패해도 SKU Detail 본문은 표시되도록 graceful 처리. 빈 alerts로 fallback.

### 2.2 `/alerts` status 콤마 묶음 지원 — 🟡 1차 (선택)

#### 배경

[`alerts.py:26`](../../../../../backend/app/api/v1/alerts.py#L26)의 status가 단일 `Literal["pending","in_process","completed","cancelled"]`로 받음. frontend의 05 Alert List 'Active (Pending + In Process)' 가상 필터는 **frontend가 backend를 두 번 호출 후 합성**으로 우회 ([src/api/alertsApi.js:fetchAlertsActive](../../../../src/api/alertsApi.js)).

#### 참고 — 한 방향 예시 (다른 해법 환영)

`status: str | None`으로 받아 콤마 묶음 파싱하는 흐름이 가능할 것 같습니다 (한 가설):

```python
status: str | None = None,  # 콤마 묶음 가능 (예: "pending,in_process")
...
statuses = [s.strip() for s in status.split(",")] if status else None
# repo 단에서 {"status": {"$in": statuses}} 처리
```

다만 우회로 동작은 하니까 시간 여유 있으실 때 보시면 될 것 같습니다.

### 2.3 CORS 헤더 — 에러 응답에도 부착 — 🟡 1차

#### 증상

200 응답에는 `Access-Control-Allow-Origin` 헤더 정상이지만, **422/500 같은 에러 응답에는 헤더 누락**. 브라우저는 CORS 에러로 표시되어 frontend 디버깅 시 실제 에러 코드(422/500) 식별이 늦어짐.

#### 참고 — 한 방향 예시

FastAPI `CORSMiddleware`가 정상 응답엔 자동 부착하지만 일부 에러 핸들러를 거치는 응답에서 누락되는 경우가 있는 것으로 알려져 있습니다. middleware 순서 / `expose_headers` 설정 또는 custom exception handler에 CORS header를 같이 부착하는 방향이 한 가설입니다 (다른 접근 환영):

```python
from starlette.middleware.cors import CORSMiddleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://k14s302.p.ssafy.io"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# + custom exception handler에서 response.headers["Access-Control-Allow-Origin"] = origin 부착
```

### 2.4 `/analytics/*` period enum — frontend 변환 완료 — 🟡 1차

#### 배경

[`analytics.py`](../../../../../backend/app/api/v1/analytics.py) 6 endpoint 모두 `start_date` + `end_date` (필수, datetime 또는 date) + `period: daily/weekly/monthly` 받음. consumption만 `year` + `month` (선택).

Frontend의 wireframe 정합 표기는 `period: today / 7d / 30d / month` 단일 파라미터 — backend와 모양 다름.

#### Frontend 적용 결과

[src/api/operationalStatsApi.js](../../../../src/api/operationalStatsApi.js)에 `periodToDateRange` / `periodToDateOnlyRange` / `periodToYearMonth` 변환 함수 추가 + Promise.allSettled로 graceful. backend 변경 없이 동작.

#### Backend 측 검토 (선택)

운영 시점에 frontend의 `period: today / 7d / 30d / month` enum을 직접 받는 흐름이 더 자연스러우시면 backend enum 확장도 가능합니다. 현재는 frontend 변환으로 동작하니 우선순위 후순위로 두셔도 됩니다.

### 2.5 `/auth/me` accessScope — Customer/Region/Warehouse 노출 — 🟡 1차

#### 증상

TopBar의 scope breadcrumb은 `Customer > Region > Warehouse > Zone` 4단계로 그리도록 설계 ([layout outline §1](../../../page_layout_outline.md)). 그러나 backend `/auth/me` 응답의 access_scope는 `site_id` + `zone_ids`만 반환 ([auth_service.py:93-96](../../../../../backend/app/services/auth_service.py#L93)).

→ Customer/Region/Warehouse는 frontend가 알 수 없어 mock id fallback 표시 (`DHL > Singapore > Warehouse 1` 같이 보임). 사용자는 mock 데이터를 실 데이터로 오인 / 혼란.

#### 참고 — 세 가지 가능한 방향 (어느 게 편하실지 알려주세요)

**옵션 A**: `/auth/me` access_scope에 모든 단계 ID 노출:
```json
{
  "access_scope": {
    "site_id":       "site-1",
    "customer_id":   "cust-1",
    "region_id":     "region-1",
    "warehouse_id":  "wh-1",
    "zone_ids":      ["zone-A", "zone-B"]
  }
}
```

**옵션 B**: 별도 endpoint `GET /scope/hierarchy` 신설 — site 안 customer/region/warehouse/zone 트리 반환. frontend가 TopBar 마운트 시 1회 호출.

**옵션 C**: 현재 `/scope/zones`를 확장 — zone 응답 안에 warehouse/region/customer 메타 포함.

세 옵션 중 backend 사정에 맞는 방향 알려주시거나 / 다른 더 좋은 안 있으면 그쪽으로 가도 됩니다.

#### Frontend 임시 조치 (적용 완료)

[src/components/common/Layout/TopBar.js](../../../../src/components/common/Layout/TopBar.js)에서 `accessScope.customerIds` 부재 시 site_id 단일 라벨로 단순화. backend 회신 받으면 본 분기 제거하고 정식 4단계로 복귀.

### 2.6 `/admin/users/{user_id}/reset-password-requests` user별 endpoint — 🟢 후순위

#### 배경

[backend/app/api/v1/admin.py:153-181](../../../../../backend/app/api/v1/admin.py#L153) 에 글로벌 큐 endpoint(`GET /admin/users/password-reset-requests`)만 있음. frontend는 잘못 가정해서 user별 endpoint(`/admin/users/{user_id}/reset-password-requests`) 호출 → 404.

#### Frontend 측 처리 (완료)

- [src/store/usersStore.js](../../../../src/store/usersStore.js)에서 user별 lazy 조회 호출 제거 (frontend가 잘못 가정했던 부분).
- 통합 큐 화면 신설(pending §2.38) 시점에 글로벌 큐 endpoint(`GET /admin/users/password-reset-requests`)로 다시 연결 예정.

본 항목은 frontend 측 정정으로 끝납니다 — backend 작업 필요 없습니다.

---

## 3. 우선순위 정리

| 우선순위 | 항목 | 검토 영역 |
|---|---|---|
| 🔴 즉시 | §2.1 `/alerts` 500 직렬화 | repo/service 응답 가공 |
| 🟡 1차 | §2.3 CORS 헤더 에러 응답 | middleware 또는 exception handler |
| 🟡 1차 | §2.5 `/auth/me` access_scope 4단계 | 옵션 A/B/C 중 어느 게 편하실지 |
| 🟢 후순위 | §2.2 alerts status 콤마 묶음 | 시간 여유 있으실 때 (frontend 우회 완료) |
| 🟢 후순위 | §2.4 analytics period enum | 현 enum 유지 가능 (frontend 변환 완료) |
| 🔴 즉시 | §2.7 `GET /admin/users/password-reset-requests` 500 | prod DB schema 반영 여부 확인 |
| 🟡 1차 | §2.8 `/analytics/*` 응답 schema 갭 + 시드 데이터 부재 | 응답 필드 / 시드 데이터 |
| 🟡 1차 | §2.9 `POST /internal/scan/result` `expiry_date` BSON | (Backend 자체 발견 항목) |
| 🟢 후순위 | §2.10 socket.io emit 검증 협조 요청 | Frontend ↔ Backend 합동 검증 |

🔴 §2.1 / §2.7 두 건이 가장 영향이 큽니다. 처리해주시면 05 Alert List / 02-2 SKU Detail / 10 User Management 동작이 같이 정상화됩니다.

---

### 2.7 `GET /admin/users/password-reset-requests` 500 — 🔴 즉시

#### 증상

frontend가 글로벌 큐 endpoint 호출 시 500 반환.

#### Frontend 시점 추정 원인 (참고)

코드 로직과 DDL 정의는 정상으로 보였습니다 — 같은 SQL 패턴이 다른 admin endpoint에서는 잘 동작 중입니다. prod DB schema 반영 단계가 한 가설인데, `infra/mysql/init/01_ddl.sql`이 MySQL 컨테이너 첫 기동 시에만 실행되는 init script라 코드 push 이후 ALTER/CREATE가 별도로 돌지 않으면 prod DB에 반영이 안 되는 구조이기도 합니다. 다른 원인일 수도 있으니 traceback 한 번 봐 주시면 좋을 것 같습니다.

#### 한 번 확인해보실 만한 부분 (참고)

prod MySQL 컨테이너에서:

```sql
SHOW TABLES LIKE 'password_reset_requests';
DESC users;   -- display_name 컬럼 존재 여부
```

둘 다 있으면 추정이 빗나간 거라 서버 로그 traceback 보시는 게 빠를 것 같습니다.

#### Frontend 측 영향

- 10 User Management의 user별 reset request lazy 조회는 **이미 제거됨** ([usersStore §selectUser](../../../../src/store/usersStore.js)). 현재 화면 자체엔 영향 없음.
- 다음 라운드(통합 큐 화면 신설 시 — [pending §2.38](../../../pending_design_decisions.md))에 본 endpoint 정상 동작 가정.

### 2.8 `/analytics/*` 응답 schema 갭 + 시드 데이터 부재 — 🟡 1차

#### 증상

2026-05-14 검증: `/analytics/*` 6 endpoint 모두 **200 응답**이지만 화면은 모두 "No data" / 빈 카드 표시.

#### 원인 식별 결과 — 두 가지 문제 동시 발생

**(a) 응답 schema 갭** — frontend wireframe 정합 가정과 backend 실 응답이 다름:

| Endpoint | Frontend 가정 | Backend 실 응답 (analytics_service.py 확인) |
|---|---|---|
| `/analytics/stats` | `fefo_watch.compliance_rate / violations / latest_issue`, `inventory_accuracy` | `fefo.compliance_rate / violation_count`, `inventory.total_picking / total_replenishment`, `expiry.{}` (latest_issue, inventory_accuracy 필드 부재) |
| `/analytics/outbound-frequency` | `items[].picks` / `display_name` | `items[].picking_count` / `sku_name` |
| `/analytics/consumption` | `items[].consumed_units` / `display_name` / `rank` | `items[].total_qty` / `sku_name` / year+month |
| `/analytics/zone-access` | `items[].{access_count, confirmed_count, avg_dwell_time_sec}` | ✅ 일치 (단 `zone_name`이 `zone_id`로 대체 — [analytics_service.py:102](../../../../../backend/app/services/analytics_service.py#L102)) |
| `/analytics/events` | `items[].message` / `occurred_at` | `items[].description` / `created_at` |

**(b) DB 시드 데이터 부재** — schema 정합한 뒤에도 backend가 빈 응답 반환할 가능성:
- `picking event` / `replenishment event` MongoDB 컬렉션 비어있음 → outbound-frequency / stats `total_picking` 0
- `KPI snapshot latest` 부재 → stats `fefo.compliance_rate` 0, kpi 응답 빈 days
- `zone access log` 부재 → zone-access items 빈 list
- `consumption` snapshot 부재 → consumption items 빈 list

#### 참고 — 두 방향 가능 (어느 게 편하실지)

(a) **응답 schema 정합**: wireframe `07_operational_stats.png` + Track 1 §66 정책 기준 정합 필요.
- 옵션 A: backend가 frontend 가정 필드명으로 가져오기 (`picks`, `display_name`, `inventory_accuracy` 등)
- 옵션 B: frontend가 backend 필드명으로 정합 (`picking_count`, `sku_name` 등)

user-facing label은 Track 1 §66 / wireframe 표기를 따르고 backend 응답은 그 source 역할이라고 보면 옵션 A가 자연스러워 보이지만, backend 일정 / 다른 도메인 정합 사정 따라 옵션 B (frontend가 흡수)도 OK입니다.

(b) **시드 데이터**: prod DB에 picking/replenishment event + KPI snapshot 시드가 비어있는 듯합니다. 화면에 실 데이터가 보이려면 backend 시드가 필요할 것 같은데, 운영 흐름 / scan 처리 흐름이 활성화되면 자연스럽게 쌓일 수도 있으니 backend 사정에 맞춰 결정해 주시면 됩니다.

#### Frontend 측 처리 (이미 graceful)

`Promise.allSettled` + 각 카드에 "No data" fallback 표시 ([OperationalStatsPage.js](../../../../src/components/operationalStats/OperationalStatsPage.js)). 본 항목 처리 전까지는 빈 카드 표시되지만 페이지 자체는 안전.

### 2.9 `POST /internal/scan/result` `expiry_date` BSON 직렬화 — 🟡 1차 (Backend 자체 발견)

> 본 항목은 backend 담당자가 자체 발견하여 정리한 후속 작업. frontend 측 영향 0 — 정보 통합 차원.

#### 증상

```
bson.errors.InvalidDocument: Invalid document: cannot encode object:
datetime.date(2026, 12, 31), of type: <class 'datetime.date'>
```

위치: `app/repositories/scan_repo.py:49` (`upsert_scan_item`의 `db.scan_items.update_one`).

#### 원인

`Pydantic SlotResult.expiry_date: date | None` 로 정의되어 들어온 ISO 문자열이 `datetime.date`로 파싱되는데, **MongoDB BSON은 `date`를 직렬화 못하고 `datetime.datetime`만 지원**.

#### 수정 후보

옵션 A — `scan_repo.upsert_scan_item`에서 dict에 넣기 전 변환:

```python
if isinstance(payload.get("expiry_date"), date) and not isinstance(payload["expiry_date"], datetime):
    payload["expiry_date"] = datetime.combine(payload["expiry_date"], datetime.min.time())
```

옵션 B — `SlotResult.expiry_date` 타입을 `datetime | None`으로 변경.

실 분석 서버가 항상 `expiry_date` 함께 보낼 텐데 그때 일관되게 터질 수 있으니 한 번 봐 주시면 좋겠습니다.

### 2.10 Socket.io emit 검증 협조 요청 — 🟢 후순위 (Backend ↔ Frontend 합동)

> 본 항목은 backend 담당자가 socket.io 파이프라인 활성화 작업 마무리 단계에서 frontend 측에 합동 검증 협조 요청한 항목.

#### 현황

- Frontend handler 정상 등록 ✅
- Socket connect 성공 ✅
- **Backend → Frontend 실 emit 1회 검증만 남음**

`batches` 컬렉션이 비어 있어서 `process_scan_result`가 reconcile에서 빠져나가는 구조라 외부에서 emit 트리거가 어려움.

#### 협조 부탁

backend container 안에서 mongo shell로 한 줄 실행:

```javascript
db.inventory_events.insertOne({
  event_id:   "evt_test_001",
  site_id:    "site-001",
  event_type: "test",
  created_at: new Date()
})
```

Change Stream이 자동 감지해서 frontend로 emit 흘려보내면 검증 끝. Frontend console 로그로 결과 확인.

#### 일정 / 우선순위

- backend §2.1 / §2.7 처리 완료 후 시간 30초만 내주시면 됨.
- 검증 통과 시 socket.io 파이프라인 활성화 완료 선언.

---

## 4. 핵심 검증 / 재현 시나리오

| # | 시나리오 | 기대 동작 | 현재 동작 |
|---|---|---|---|
| 1 | 로그인 → `#/alerts` 진입 | 200 + alert list 표시 | **500** (응답 body 비어있음) |
| 2 | 로그인 → `#/inventory/sku-detail?id=sku-001` 진입 | 200 + Related Alerts 카드 표시 | **500** (alerts만 실패, detail은 graceful 표시 ✅) |
| 3 | `/auth/me` 응답 확인 | `access_scope.customer_id / region_id / warehouse_id / zone_ids` 모두 있음 | `site_id` + `zone_ids` 만 있음 |
| 4 | 잘못된 query로 `/analytics/stats` 호출 → 422 응답 | Network 탭에 422 + body의 detail 메시지 보임 | **CORS 에러로 표시** (실제는 422) |
| 5 | 로그인 후 `GET /admin/users/password-reset-requests` 호출 | 200 + items list | **500** (DDL 미반영 의심) |
| 6 | 로그인 → `#/operational-stats` 진입 | 카드별 실 데이터 표시 | **모두 No data** (200이지만 schema 갭 + 시드 부재) |

---

## 5. Frontend 측 패치 이력 (2026-05-14 이미 적용)

| 파일 | 변경 |
|---|---|
| [src/api/alertsApi.js](../../../../src/api/alertsApi.js) | `fetchAlertsActive` 함수 추가 — `status === 'active'` 일 때 pending/in_process 두 번 호출 후 합성 |
| [src/components/alerts/AlertListPage.js](../../../../src/components/alerts/AlertListPage.js) | `status='active'` 그대로 backend로 보냄 (api 어댑터가 합성 처리) |
| [src/api/operationalStatsApi.js](../../../../src/api/operationalStatsApi.js) | period(`today/7d/30d/month`) → `start_date/end_date/period:daily` 변환 + Promise.allSettled |
| [src/store/skuDetailStore.js](../../../../src/store/skuDetailStore.js) | Promise.allSettled — alerts 실패해도 detail 표시 |
| [src/store/usersStore.js](../../../../src/store/usersStore.js) | `selectUser`에서 user별 `fetchUserResetRequests` 호출 제거 (글로벌 큐 endpoint만 backend 운영, §2.6) |
| [src/api/usersApi.js](../../../../src/api/usersApi.js) | `fetchUserResetRequests` 제거 + `fetchPasswordResetRequestQueue` (글로벌 큐) 신설. 통합 큐 화면 신설(pending §2.38) 시 사용 |
| [src/components/common/Layout/TopBar.js](../../../../src/components/common/Layout/TopBar.js) | `accessScope.customerIds` 부재 시 site_id 단일 라벨로 단순화 (옵션 B). mock 모드에서는 기존 4단계 유지. §2.5 회신 후 본 분기 제거 |

---

## 변경 이력

| 일자 | 내용 | 작성자 |
|---|---|---|
| 2026-05-14 | 초안 — Phase 4 실 API 검증 후 발견된 갭 6건 정리 | Frontend (BK) |
| 2026-05-14 | §2.7 (password_reset DDL 반영), §2.8 (analytics schema 갭 + 시드 부재), §2.9 (scan/result expiry_date BSON), §2.10 (socket.io emit 합동 검증) 추가. Frontend 측 패치 (§2.6 fetchUserResetRequests 제거 / TopBar 옵션 B) 적용 + 이력 추가 | Frontend (BK) |
