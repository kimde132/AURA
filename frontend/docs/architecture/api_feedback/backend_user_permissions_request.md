# User Permissions API Usage / Frontend Request

> **작성**: Frontend (Track1)
> **작성일**: 2026-05-12
> **대상 페이지**: 10 User Management
> **관련 문서**:
> - [page_layout_outline.md](../../page_layout_outline.md)
> - [pending_design_decisions.md](../../pending_design_decisions.md)
> - [backend_users_request.md](backend_users_request.md)
> - [backend/app/api/v1/admin.py](../../../../backend/app/api/v1/admin.py)

본 문서는 `10 User Management`에서 사용자별 Zone 권한을 조회하는 API 사용 기준을 정리한다.

결론부터 말하면, MVP에서는 User List 표에서 Zone Access를 전부 보여주지 않고, **사용자 row를 클릭한 뒤 우측 User Detail 패널에서만 Zone Access를 보여준다.**

따라서 `GET /admin/users/{user_id}/permissions`는 목록 전체에 대해 선호출하지 않고, **선택된 사용자 1명에 대해서만 lazy load**한다.

---

## 1. 확정 UI 정책

### 1.1 User List table

MVP table column:

- User
- Role
- Account Status
- Actions

표에서는 `Email`, `Last Login`, `Created At`, `Updated At`, `Zone Access`를 기본 컬럼으로 노출하지 않는다.

이유:

- `GET /admin/users`는 Zone 권한 요약을 반환하지 않는다.
- 모든 row에 Zone Access를 보여주려면 사용자 수만큼 `/permissions`를 추가 호출해야 한다.
- User Management의 주 흐름은 "사용자 선택 후 우측 패널에서 권한 확인/수정"이므로, Zone Access는 detail 영역에 두는 것이 API 비용과 UI 밀도 측면에서 맞다.

### 1.2 Selected User Detail panel

사용자 row 클릭 시:

1. `GET /admin/users`로 받은 row 데이터를 우측 패널에 먼저 표시한다.
2. 선택된 `user_id`에 대해서만 `GET /admin/users/{user_id}/permissions`를 호출한다.
3. 응답의 `zone_permissions[]`를 우측 패널의 Zone Access chip으로 표시한다.

---

## 2. 현재 사용 가능한 API

### 2.1 User list

```http
GET /admin/users
```

현재 응답 필드:

```json
{
  "success": true,
  "data": {
    "items": [
      {
        "user_id": "user-001",
        "username": "hana.lee",
        "email": "hana.lee@aura.logistics",
        "role": "field_manager",
        "is_active": true,
        "last_login_at": "2026-05-12T09:45:00Z",
        "created_at": "2026-03-05T00:00:00Z"
      }
    ]
  },
  "message": null
}
```

Frontend 사용:

- KPI count 산출
- table row 표시
- 우측 detail 기본 정보 표시

### 2.2 Selected user permissions

```http
GET /admin/users/{user_id}/permissions
```

현재 응답 필드:

```json
{
  "success": true,
  "data": {
    "user_id": "user-001",
    "zone_permissions": [
      {
        "zone_id": "zone-A",
        "zone_name": "Zone A"
      }
    ]
  },
  "message": null
}
```

Frontend 사용:

- 우측 User Detail 패널의 `Zone Permissions` chip 표시
- `Edit Zone Access` 모달/drawer 초기 상태 구성

---

## 3. 호출 흐름

### 3.1 최초 페이지 진입

```text
GET /admin/users
```

이때 `/permissions`는 호출하지 않는다.

### 3.2 사용자 row 클릭

```text
selectedUser = user row
GET /admin/users/{selectedUser.user_id}/permissions
```

응답 후:

```text
rightPanel.zonePermissions = response.data.zone_permissions
```

### 3.3 다른 사용자 row 클릭

새로 선택된 사용자에 대해서만 다시 호출한다.

```text
GET /admin/users/{nextUser.user_id}/permissions
```

선택 사용자 캐시는 frontend에서 선택적으로 유지할 수 있다.

---

## 4. API 보강 요청 여부

### 4.1 MVP 기준

추가 보강 요청 없음.

`GET /admin/users/{user_id}/permissions`가 이미 존재하므로, MVP는 다음 구조로 충분하다.

```text
List: GET /admin/users
Detail on row click: GET /admin/users/{user_id}/permissions
```

### 4.2 Scope picker note

Create Account / Edit Zone Access UI는 Company > Warehouse > Zone 계층 선택을 사용한다.

현재 backend permission 저장 모델은 `zone_permissions(user_id, zone_id)` 기준이므로, frontend는 상위 scope 선택을 최종 `zone_ids[]`로 확장해서 전송한다.

예시:

- Company = DHL / All Warehouses / All Zones 선택
  - frontend가 현재 site 내 모든 zone_id를 `zone_ids[]`로 확장
- Warehouse 1 / All Zones 선택
  - frontend가 Warehouse 1 아래 모든 zone_id를 `zone_ids[]`로 확장
- Zone A 선택
  - `["zone-A"]`

이 방식으로 진행하려면 frontend가 scope selector용 Company/Warehouse/Zone 목록을 가져올 수 있어야 한다. 이미 TopBar scope selector에서 같은 데이터가 있다면 재사용한다. 없다면 Track2에서 별도 scope list endpoint를 확인한다.

### 4.3 단, table에 Zone Access를 다시 넣을 경우

만약 User List table에서 모든 사용자 row에 Zone Access를 반드시 보여줘야 한다면, 아래 중 하나를 Track2에 요청해야 한다.

#### Option A. `/admin/users` 응답 보강

```json
{
  "user_id": "user-001",
  "username": "hana.lee",
  "role": "field_manager",
  "is_active": true,
  "access_scope_label": "Zone A",
  "zone_permissions": [
    {
      "zone_id": "zone-A",
      "zone_name": "Zone A"
    }
  ]
}
```

#### Option B. Bulk permissions endpoint

```http
GET /admin/users/permissions
```

```json
{
  "items": [
    {
      "user_id": "user-001",
      "zone_permissions": [
        {
          "zone_id": "zone-A",
          "zone_name": "Zone A"
        }
      ]
    }
  ]
}
```

하지만 MVP에서는 table의 Zone Access 컬럼을 제거하므로 위 보강은 필수 요청이 아니다.

---

## 5. Frontend implementation note

```ts
async function loadUsers() {
  const users = await adminApi.getUsers();
  renderUserTable(users.items);
}

async function selectUser(user) {
  renderUserDetailBase(user);

  const permissions = await adminApi.getUserPermissions(user.user_id);
  renderUserZonePermissions(permissions.zone_permissions);
}
```

권장 UX:

- row 클릭 직후 우측 패널에는 기본 정보 즉시 표시
- Zone Permissions 영역은 skeleton 또는 "Loading access..." 상태 표시
- 권한 조회 실패 시 우측 패널의 Zone Permissions 영역에만 오류 표시

---

## 6. 최종 합의

- MVP에서는 User List table에 Zone Access 컬럼을 두지 않는다.
- Zone Access는 선택된 사용자 우측 Detail 패널에서만 표시한다.
- 따라서 `/permissions`는 선택된 사용자 1명에 대해서만 호출한다.
- Access Scope table column을 되살릴 경우에만 `/admin/users` 응답 보강 또는 bulk permissions endpoint를 Track2 요청 대상으로 전환한다.
- Desktop User Management에서는 row kebab action을 두지 않는다. Row click은 우측 detail 패널 갱신이고, 수정/권한/비활성화 액션은 우측 패널 버튼에서 처리한다.
- Company > Warehouse > Zone scope picker는 UI 계층이다. 현재 backend 저장 모델은 zone permission이므로 frontend가 최종 `zone_ids[]`로 변환해서 전송한다.
