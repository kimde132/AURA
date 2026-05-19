# 전반 BaseModel 응답 전환 — `SuccessResponse[T]` 명시 점진 도입

> 작성일: 2026-05-19
> 상태: 협의 완료 — 도메인별 단계 진행 대기
> 트리거: FE Q-6 Section admin endpoint 구현 시 BaseModel + Generic 첫 도입. 나머지 ~20+ endpoint도 같은 패턴으로 점진 전환

## 1. 배경

### 현 컨벤션 (점검 결과)
- `SuccessResponse(BaseModel)` 단일 wrapper — `data: T | None` (2026-05-19 Generic 도입 완료)
- 사용 횟수: BE 코드 141건
- 그 중 **명시 사용**(`SuccessResponse[Model]`)은 Q-6 신규 추가 5건뿐
- 나머지 ~136건은 `response_model=SuccessResponse` (T 미명시 → Any로 해결)
- service는 대부분 dict 반환. BaseModel 인스턴스 직접 반환은 `internal_service.process_scan_result` 1건뿐
- 모델 자체는 풍부하게 정의됨 (admin 15개, inventory 27개, analytics 15개, …) — *입력 검증·문서화*용으로만 사용 중

### 한계
- OpenAPI/Swagger schema에 `data: any` 노출 → FE 자동 타입 생성 불가능
- 라우터만 보면 응답 형태 알 수 없음 → service까지 들춰봐야
- Pydantic 검증이 응답 단에서 작동 안 함 → schema drift 가능
- IDE 타입 검사 부분만 작동

### 본 plan의 목적
모든 endpoint를 `SuccessResponse[Model]` 명시 + service에서 BaseModel 인스턴스 반환으로 전환해 위 한계 모두 해소.

## 2. 결정 사항 (이미 합의됨)

| # | 결정 |
|---|---|
| 1 | wrapper: `SuccessResponse(BaseModel, Generic[T])` 사용 (2026-05-19 변경 완료) |
| 2 | endpoint별로 `response_model=SuccessResponse[ModelXxx]` 명시 |
| 3 | service는 BaseModel 인스턴스 반환 (dict 변환 layer는 router에 두지 않음) |
| 4 | 기존 모델 우선 재사용 — 누락된 응답 모델은 신설 |
| 5 | request 모델은 이미 BaseModel — 변경 없음 |
| 6 | 단계별 PR로 진행 — 본 plan은 단계 분류·우선순위만 명세 |

## 3. 도메인별 단계 (~136건 endpoint)

### 1차 — admin 도메인 (~10건)
이미 일부 모델 정의됨 (admin.py 15개 BaseModel). Section은 본 PR에서 완료. 나머지:

| endpoint | response_model 명시 | 비고 |
|---|---|---|
| `GET /admin/users` | `SuccessResponse[AdminUsersResponse]` | AdminUsersResponse 이미 존재 |
| `POST /admin/users` | `SuccessResponse[CreateUserResponse]` | CreateUserResponse 이미 존재 |
| `PATCH /admin/users/{id}` | `SuccessResponse` (data=None) | |
| `POST /admin/users/{id}/reset-password` | `SuccessResponse[ResetPasswordResponse]` | 모델 신설 |
| `GET /admin/users/{id}/permissions` | `SuccessResponse[UserPermissionsResponse]` | 모델 신설 |
| `POST /admin/users/{id}/permissions` | `SuccessResponse` (data=None) | |
| `DELETE /admin/users/{id}/permissions/{zone_id}` | `SuccessResponse` | |
| `GET /admin/skus` | `SuccessResponse[SkusResponse]` | SkusResponse 이미 존재 |
| `POST /admin/skus` | `SuccessResponse[CreateSkuResponse]` | 이미 존재 |
| `GET /admin/capacity-settings` | `SuccessResponse[CapacitySettingsResponse]` | 이미 존재 |
| `PATCH /admin/capacity-settings` | `SuccessResponse` | |
| `GET /admin/users/password-reset-requests` | `SuccessResponse[ResetRequestsResponse]` | 모델 신설 |
| `PATCH /admin/users/password-reset-requests/{id}` | `SuccessResponse[ResetRequestResponse]` | 모델 신설 |

### 2차 — inventory 도메인 (~10건)
inventory.py 27개 BaseModel 정의. 응답 형태별 매핑.

| endpoint | response_model |
|---|---|
| `GET /inventory/stock` | `SuccessResponse[StockListResponse]` (StockListResponse 이미 존재) |
| `GET /inventory/stock/{sku_id}` | `SuccessResponse[StockDetailResponse]` |
| `GET /inventory/stock/{sku_id}/trend` | `SuccessResponse[StockTrendResponse]` |
| `GET /inventory/zones/{zone_id}/sections` | `SuccessResponse[ZoneSectionsResponse]` |
| `GET /inventory/zones/{zone_id}/sections/{id}` | `SuccessResponse[SectionDetailResponse]` |
| `GET /inventory/batches` | `SuccessResponse[BatchesResponse]` |
| `GET /inventory/events` | `SuccessResponse[InventoryEventsResponse]` |
| `POST /inventory/manual` | `SuccessResponse[ManualAdjustResponse]` |
| `POST /inventory/inbound` | `SuccessResponse[InboundResponse]` |
| `POST /inventory/refill-requests` | `SuccessResponse[RefillRequestsCreateResponse]` |
| `GET /inventory/refill-requests` | `SuccessResponse[RefillRequestsListResponse]` |

### 3차 — dashboard 도메인 (~6건)
대시보드 KPI·집계 응답. 응답 구조 단순.

| endpoint | response_model |
|---|---|
| `GET /dashboard/inbound` | `SuccessResponse[InboundKpiResponse]` |
| `GET /dashboard/outbound` | `SuccessResponse[OutboundKpiResponse]` |
| `GET /dashboard/validity` | `SuccessResponse[ValidityKpiResponse]` |
| `GET /dashboard/capacity` | `SuccessResponse[CapacityKpiResponse]` (이미 존재) |
| `GET /dashboard/top-items` | `SuccessResponse[TopItemsResponse]` (이미 존재) |
| `GET /dashboard/validity-list` | `SuccessResponse[ValidityListResponse]` (이미 존재) |

### 4차 — 나머지 (analytics / alerts / monitoring / expiry / events / auth / internal / scope)

| 도메인 | endpoint 수 (추정) | 비고 |
|---|---|---|
| analytics | ~6 | analytics.py 모델 15개 활용 |
| alerts | ~4 | alerts.py 모델 6개 활용 |
| monitoring | ~6 | monitoring.py 모델 13개 활용 |
| expiry | ~5 | expiry.py 모델 11개 활용 |
| events | ~2 | events.py 모델 2개. 일부 이미 `ZoneAccessEventResponse` 사용 |
| auth | ~5 | auth.py 모델 3개 |
| internal | ~6 | internal.py 모델 4개 + sections/scan 응답 |
| scope | ~1 | `GET /scope/zones` |

## 4. 작업 패턴

각 endpoint 전환 시:

1. **응답 모델 점검·신설**
   - 기존 모델 있으면 재사용
   - 없으면 `models/{domain}.py`에 신설 (`{Name}Response` 또는 `{Name}Item` + `{Name}ListResponse`)
2. **service 변환**
   - dict 반환 → BaseModel 인스턴스 반환
   - 변환 헬퍼 `_to_xxx_item(row)` 같은 메서드 신설 (admin_service의 `_to_section_item` 패턴)
3. **router 변경**
   - `response_model=SuccessResponse` → `SuccessResponse[Model]`
   - `return SuccessResponse(data=data)` 그대로 (data가 BaseModel 인스턴스이므로 자동 직렬화)
4. **검증**
   - syntax + dev 부팅
   - 응답 JSON 직렬화 1회 확인 (인스턴스 → JSON)

## 5. 진행 순서·시점

| 차수 | 영역 | 시점 | 분량 |
|---|---|---|---|
| 0차 | `common.py` Generic 변경 + Q-6 Section admin | ✅ 완료 (2026-05-19) | 5 endpoint |
| 1차 | admin 나머지 (users·zone_permissions·skus·capacity·password_reset_requests) | ✅ 완료 (2026-05-20) | 9 endpoint |
| 2차 | inventory (stock·zones·batches·events·snapshots·manual·inbound·refill-requests) | ✅ 완료 (2026-05-20) | 12 endpoint |
| 3차 | dashboard (inbound·outbound·validity·capacity·top-items·validity-list) | ✅ 완료 (2026-05-20) | 6 endpoint |
| 4차 | analytics/alerts/monitoring/expiry/auth/internal/scope (+events/scans) | ✅ 완료 (2026-05-20) | 41 endpoint |

### 4차 PR 분할 진행 상황

| PR | 영역 | 시점 | 분량 |
|---|---|---|---|
| 4-1 | **scope + auth + scans** | ✅ 완료 (2026-05-20) | 7 endpoint |
| 4-2 | **alerts + analytics** | ✅ 완료 (2026-05-20) | 8 endpoint |
| 4-3 | **monitoring** | ✅ 완료 (2026-05-20) | 6 endpoint |
| 4-4 | **expiry** | ✅ 완료 (2026-05-20) | 5 endpoint |
| 4-5 | **internal (DCA 외부 호환 신중)** | ✅ 완료 (2026-05-20) | 12 endpoint |

**events 별도 처리** — `POST /events/access`는 외부 디바이스(고정 카메라 등) 직접 호출용으로 응답 형태가 `SuccessResponse[T]` 래핑이 아닌 `{success, message}` 단순 BaseModel(`ZoneAccessEventResponse`)이다. 이미 BaseModel 응답이라 schema 노출 목적 달성. **컨벤션 통일을 위한 래핑은 외부 디바이스 호환을 깨므로 의도적으로 제외**.

각 차수는 **1 PR**로 묶어 진행 (4차만 분할). 한 차수 = 한 도메인. 도메인 안에서 endpoint별 commit 분리 가능.

## 6. 위험·완화

| 위험 | 완화 |
|---|---|
| 응답 형태 변경으로 FE 호환 깨짐 | service가 BaseModel 인스턴스 반환 시 FastAPI 자동 JSON 직렬화 — dict 응답과 *키·값 동일*. 호환 보장 |
| Pydantic 검증으로 인한 런타임 에러 | service의 dict → model 변환 헬퍼에서 nullable·optional·type cast 모두 명시. 단위 테스트 권장 |
| 모델 신설 과다 | 기존 모델 우선 재사용. 비슷한 응답은 한 모델 공유 |
| OpenAPI schema 변경으로 FE 자동 타입 생성기가 다른 schema 산출 | FE가 자동 타입 생성기 사용 안 한다면 영향 0. 사용 시 점진 적용으로 확인 가능 |

## 7. 검증

- 각 차수 PR마다:
  - syntax check
  - dev EC2 부팅 1회 (`backend` 컨테이너 정상 기동)
  - 변경된 endpoint 응답 JSON 1회 호출 (postman/curl) — 응답 형태 변화 없음 확인
  - OpenAPI `/api/v1/openapi.json` schema에 `data: {model}` 명시되는지 확인

## 8. 비고

- 본 plan은 *MVP 안정화 직후*가 적기. 데이터 모델·API 흔들리는 중에는 모델·service 동시 변경이 비효율
- 0차(common.py Generic + Section admin)는 *시작 단계*로 본 PR에 포함. 나머지는 별도 PR
- 각 차수 완료 시점에 본 plan에 ✅ 표시. 모두 완료되면 plan 폐기 → 컨벤션이 코드에 흡수됨
