# Backend API 감사 — 백엔드 반영 확인 (Agreement)

> **작성**: Frontend (BK)
> **최초 공유**: 2026-05-14 (요청 단계) · **반영 확인**: 2026-05-17 (백엔드 코드 전수 확인)
> **Swagger**: https://k14s302.p.ssafy.io/api/v1/docs
> **문서 성격**: 2026-05-14 공유한 실 API 검증 갭 8건에 대해, 2026-05-17 백엔드 코드를 전수 확인한 **반영 결과 합의 문서**입니다 (요청 → agreement 전환).
>
> - ✅ **반영 6건**: §2.1 · §2.3 · §2.4 · §2.6 · §2.7 + §2.5(코드·DDL 레벨)
> - ⏳ **미해결·검증대기 3건**: §2.2 (미반영 → frontend 우회 종결) · §2.5 (prod 런타임 미검증) · §2.8 (합동 검증 1회 남음) — [pending §2.51](../../../progress/pending_design_decisions.md) 에서 추적
> - 각 항목 본문 첫 줄에 반영 상태 배지. 미해결 항목 본문은 추적용 보존. 코드 스니펫/schema 예시는 당시 frontend 가설이라 그대로 두되, 실제 반영은 배지의 코드 위치 기준.

---

## 1. 진척 요약

| 항목 | 우선순위 | 반영 상태 (2026-05-17 확인) | 비고 |
|---|---|---|---|
| §2.1 `/alerts` 500 — 응답 직렬화 | 🔴 즉시 | ✅ **반영** | `alerts_repo.py:34` + `alerts_service.py:50` |
| §2.2 `/alerts` status 콤마 묶음 (선택) | 🟡 1차 | ❌ **미반영 → 우회 종결** | `alerts.py:26` 단일 Literal 유지. frontend 2회 호출 우회. pending §2.51 |
| §2.3 CORS 헤더 — 에러 응답 부착 | 🟡 1차 | ✅ **반영** | `main.py:136` exception_handler + CORSMiddleware |
| §2.4 `/auth/me` accessScope | 🟡 1차 | ✅ **반영** | `auth_service.py:110-115` customer/region/site/zone 노출 |
| §2.5 `password_reset_requests` 500 | 🔴 즉시 | ⚠️ **코드·DDL ✅ / prod 런타임 미검증** | `admin.py:153/165` + `01_ddl.sql:370`. pending §2.51 |
| §2.6 `/analytics/*` schema 갭 | 🟡 1차 | ✅ **반영** | `analytics_service.py` frontend 가정 필드명으로 정합 |
| §2.7 `POST /internal/scan/result` BSON | 🟡 1차 | ✅ **반영** | `scan_repo.py:16-20` date→datetime helper |
| §2.8 socket.io emit 검증 협조 | 🟢 후순위 | ⏳ **합동 검증 대기** | BK 수행 예정. pending §2.51 |

---

## 2. 요청 항목

### 2.1 `/alerts` 500 — 응답 직렬화 추정 — 🔴 즉시

> ✅ **반영 확인 (2026-05-17)** — `backend/app/repositories/alerts_repo.py:34` `find(f, {"_id": 0})` projection + `services/alerts_service.py:50` `{k:v for ... if k != "_id"}` 매핑. 둘 다 적용됨.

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

> ❌ **미반영 (2026-05-17 확인)** — `backend/app/api/v1/alerts.py:26` 여전히 단일 `Literal["pending","in_process","completed","cancelled"] | None`. 백엔드 답장 없음. **frontend 2회 호출 우회로 종결 처리** (기능 영향 0). 추적: [pending §2.51](../../../progress/pending_design_decisions.md).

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

> ✅ **반영 확인 (2026-05-17)** — `backend/app/main.py:136` `@app.exception_handler(Exception)` 주석 "500 에러를 ExceptionMiddleware 안에서 처리 → CORSMiddleware가 헤더를 추가할 수 있도록" + `main.py:129` CORSMiddleware. 에러 응답 CORS 처리됨.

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

### 2.4 `/auth/me` accessScope — Customer/Region/Warehouse 노출 — 🟡 1차

> ✅ **반영 확인 (2026-05-17)** — `backend/app/services/auth_service.py:110-115` `access_scope` 에 `customer_ids / region_ids / site_id / zone_ids` 노출 (옵션 A 형태). warehouse 는 1site=1warehouse 가정(pending §2.49)이라 site_id 기반. frontend TopBar 4단계 복귀 가능.

#### 증상

TopBar의 scope breadcrumb은 `Customer > Region > Warehouse > Zone` 4단계로 그리도록 설계 ([layout outline §1](../../../specs/page_layout_outline.md)). 그러나 backend `/auth/me` 응답의 access_scope는 `site_id` + `zone_ids`만 반환 ([auth_service.py:93-96](../../../../../backend/app/services/auth_service.py#L93)).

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

---

### 2.5 `password_reset_requests` 테이블 관련 500 (GET + POST 동시) — 🔴 즉시

> ⚠️ **코드·DDL 반영 / prod 런타임 미검증 (2026-05-17)** — `backend/app/api/v1/admin.py:153` GET · `:165` PATCH endpoint + `infra/mysql/init/01_ddl.sql:370` 테이블 존재. 단 audit 핵심인 **prod DB 실제 반영은 코드만으론 판정 불가**. 검증 주체: ① 백엔드 prod MySQL `SHOW TABLES`/`DESC users` ② BK 실 API 모드 재현. 추적: [pending §2.51](../../../progress/pending_design_decisions.md).

#### 증상

같은 테이블을 건드리는 **두 endpoint 모두 500 반환**:

| Endpoint | 호출 위치 | 발견일 |
|---|---|---|
| `GET /admin/users/password-reset-requests` | 10 User Mgmt 글로벌 큐 list (추후 §2.38 큐 화면) | 2026-05-13 |
| `POST /auth/password-reset-requests` | 00-2 Password Reset Modal (사용자 셀프 요청, `{username_or_email: "field1@aura.com"}` 호출 시) | 2026-05-14 추가 발견 |

POST 호출 시 응답 `content-length: 10738`로 traceback 본문이 큰 것으로 보이지만 chrome DevTools가 `failed to load response data`로 잡지 못하는 경우가 있어, **서버 로그에서 직접 traceback 확인 부탁드립니다**.

#### Frontend 시점 추정 원인 (참고)

두 endpoint 모두 `password_reset_requests` 테이블에 read/write합니다. 코드 로직과 DDL 정의는 정상으로 보였습니다 — 같은 SQL 패턴이 다른 admin endpoint에서는 잘 동작 중입니다. prod DB schema 반영 단계가 한 가설인데, `infra/mysql/init/01_ddl.sql`이 MySQL 컨테이너 첫 기동 시에만 실행되는 init script라 코드 push 이후 ALTER/CREATE가 별도로 돌지 않으면 prod DB에 반영이 안 되는 구조이기도 합니다. 다른 원인일 수도 있으니 traceback 한 번 봐 주시면 좋을 것 같습니다.

#### 한 번 확인해보실 만한 부분 (참고)

prod MySQL 컨테이너에서:

```sql
SHOW TABLES LIKE 'password_reset_requests';
DESC users;   -- display_name 컬럼 존재 여부
```

둘 다 있으면 추정이 빗나간 거라 서버 로그 traceback 보시는 게 빠를 것 같습니다.

#### Frontend 측 영향

- **00-2 PasswordResetModal**: `authStore.requestPasswordReset()` 위임 완료 ([PasswordResetModal.js](../../../../src/components/auth/PasswordResetModal.js)). mock 모드에서는 정상 동작 / 실 API 모드에서 backend 픽스 전까지 사용자에게 일시적으로 "Failed to submit request" 메시지 노출 (graceful).
- 10 User Management 측 큐 list 화면은 [pending §2.38](../../../progress/pending_design_decisions.md) 결정 후 신설 예정. 그 시점엔 GET이 정상 동작한다고 가정.
- 다음 라운드(통합 큐 화면 신설 시 — [pending §2.38](../../../progress/pending_design_decisions.md))에 본 두 endpoint 정상 동작 가정.

### 2.6 `/analytics/*` 응답 schema 갭 + 시드 데이터 부재 — 🟡 1차

> ✅ **schema 반영 확인 (2026-05-17)** — `backend/app/services/analytics_service.py` 가 `display_name`(:60,88) / `picks`(:89) / `consumed_units`(:63) / `inventory_accuracy`(:158) / `message`(:188) 등 frontend 가정 필드명으로 정합 (옵션 A). ※ (b) 시드 데이터 부재는 운영/scan 흐름 활성화 시 자연 적재 — 별도.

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

### 2.7 `POST /internal/scan/result` `expiry_date` BSON 직렬화 — 🟡 1차 (Backend 자체 발견)

> ✅ **반영 확인 (2026-05-17)** — `backend/app/repositories/scan_repo.py:16-20` `datetime.date → datetime.datetime` 변환 helper 추가 ("BSON은 date 타입 미지원" 주석).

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

### 2.8 Socket.io emit 검증 협조 요청 — 🟢 후순위 (Backend ↔ Frontend 합동)

> ⏳ **합동 검증 대기 (2026-05-17)** — 코드만으로 판정 불가 (항목 자체가 emit 1회 검증만 남았다 명시). **BK 가 나중에 검증** (backend 컨테이너 `db.inventory_events.insertOne(...)` → frontend console emit 수신). 추적: [pending §2.51](../../../progress/pending_design_decisions.md).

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

- backend §2.1 / §2.5 처리 완료 후 시간 30초만 내주시면 됨.
- 검증 통과 시 socket.io 파이프라인 활성화 완료 선언.

---

## 3. 반영 결과 요약 (2026-05-17 전수 확인)

| 반영 상태 | 항목 | 후속 |
|---|---|---|
| ✅ 반영 | §2.1 `/alerts` 500 직렬화 | 종결 — 05 Alert List / 02-2 Related Alerts 정상화 |
| ✅ 반영 | §2.3 CORS 에러 응답 헤더 | 종결 |
| ✅ 반영 | §2.4 `/auth/me` access_scope | 종결 — frontend TopBar 4단계 복귀 가능 |
| ✅ 반영 | §2.6 `/analytics/*` schema | 종결 (시드 데이터는 운영 흐름 시 자연 적재) |
| ✅ 반영 | §2.7 scan/result BSON | 종결 |
| ⚠️ 코드 ✅ / 런타임 미검증 | §2.5 `password_reset_requests` 500 | **pending §2.51** — prod DB 검증 (①백엔드 ②BK 실 API) |
| ❌ 미반영 → 우회 종결 | §2.2 alerts status 콤마 | **pending §2.51** — frontend 2회 호출 우회 영구 가정 |
| ⏳ 합동 검증 대기 | §2.8 socket.io emit | **pending §2.51** — BK 검증 예정 |

→ **8건 중 6건 종결 ✅. 미해결 3건(§2.2/§2.5/§2.8)은 [pending §2.51](../../../progress/pending_design_decisions.md) 추적.** 본 문서는 `agreements/` 로 이동 예정 (파일 이동은 BK 수행).

---

## 4. 핵심 검증 / 재현 시나리오

| # | 시나리오 | 기대 동작 | 현재 동작 |
|---|---|---|---|
| 1 | 로그인 → `#/alerts` 진입 | 200 + alert list 표시 | **500** (응답 body 비어있음) |
| 2 | 로그인 → `#/inventory/sku-detail?id=sku-001` 진입 | 200 + Related Alerts 카드 표시 | **500** (alerts만 실패, detail은 graceful 표시 ✅) |
| 3 | `/auth/me` 응답 확인 | `access_scope.customer_id / region_id / warehouse_id / zone_ids` 모두 있음 | `site_id` + `zone_ids` 만 있음 |
| 4 | 로그인 후 `GET /admin/users/password-reset-requests` 호출 | 200 + items list | **500** (DDL 미반영 의심) |
| 5 | 로그인 → `#/operational-stats` 진입 | 카드별 실 데이터 표시 | **모두 No data** (200이지만 schema 갭 + 시드 부재) |
| 6 | 로그인 페이지 → "Request password reset" → email 입력 → Submit | 200 + 큐 등록 + "submitted" 화면 | **500** (`POST /auth/password-reset-requests` — §2.5 동일 원인 의심) |

---

## 5. Frontend 측 패치 이력 (2026-05-14 이미 적용)

| 파일 | 변경 |
|---|---|
| [src/api/alertsApi.js](../../../../src/api/alertsApi.js) | `fetchAlertsActive` 함수 추가 — `status === 'active'` 일 때 pending/in_process 두 번 호출 후 합성 |
| [src/components/alerts/AlertListPage.js](../../../../src/components/alerts/AlertListPage.js) | `status='active'` 그대로 backend로 보냄 (api 어댑터가 합성 처리) |
| [src/api/operationalStatsApi.js](../../../../src/api/operationalStatsApi.js) | period(`today/7d/30d/month`) → `start_date/end_date/period:daily` 변환 + Promise.allSettled |
| [src/store/skuDetailStore.js](../../../../src/store/skuDetailStore.js) | Promise.allSettled — alerts 실패해도 detail 표시 |
| [src/components/common/Layout/TopBar.js](../../../../src/components/common/Layout/TopBar.js) | `accessScope.customerIds` 부재 시 site_id 단일 라벨로 단순화 (옵션 B). mock 모드에서는 기존 4단계 유지. §2.4 회신 후 본 분기 제거 |

---

## 변경 이력

| 일자 | 내용 | 작성자 |
|---|---|---|
| 2026-05-14 | 초안 — Phase 4 실 API 검증 후 발견된 갭 정리 | Frontend (BK) |
| 2026-05-14 | §2.5 (password_reset DDL 반영), §2.6 (analytics schema 갭 + 시드 부재), §2.7 (scan/result expiry_date BSON), §2.8 (socket.io emit 합동 검증) 추가. Frontend 측 우회 패치 (alerts 두 호출 합성 / TopBar site 단순화 / skuDetail graceful) 적용 + 이력 추가 | Frontend (BK) |
| 2026-05-14 | §2.5 확장 — `POST /auth/password-reset-requests` 500 추가 발견 (`{username_or_email: "field1@aura.com"}` 호출 시). §1 진척 표 + §3 우선순위 표 + §4 검증 시나리오 정합 | Frontend (BK) |
| 2026-05-17 | 백엔드 코드 전수 확인 → 반영 6건(§2.1/2.3/2.4/2.6/2.7 + §2.5 코드레벨) / 미해결 3건(§2.2 미반영·우회종결 / §2.5 prod 런타임 미검증 / §2.8 합동검증). 요청 → agreement 전환 재작성 (헤더·§1·§3 표·각 항목 배지). 미해결 3건 pending §2.51 추적. 파일 `requests/` → `agreements/` 이동 BK 수행 예정 | Frontend (BK) |
