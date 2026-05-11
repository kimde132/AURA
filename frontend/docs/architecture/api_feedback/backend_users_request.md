# Users 도메인 — Backend API 요청서

> **작성**: Frontend (BK)
> **요청일**: 2026-05-11
> **Swagger**: https://k14s302.p.ssafy.io/api/v1/docs
> **커버 페이지**: 10 User Management (10-1 List / 10-2 Invite Modal / 10-3 Detail / 10-4 Permission Assignment)
> **참고 문서**:
> - [page_layout_outline.md §15](../../page_layout_outline.md) (UI 블록)
> - [page_data_requirements.md §10](../../page_data_requirements.md) (필요 데이터)
> - [99_api_design_decisions.md §4, §9](../../../../docs/99_api_design_decisions.md) (denormalize / 코드값)

본 요청서는 10 User Management 페이지 작업 진입을 위한 backend API 정합 항목 정리. 합의된 내용은 §5에 결과 갱신.

각 요청 항목은 **왜 필요한가 / 현재 갭 / 대안 비교 / 장단점** 구조로 정리.

> 🔵 **11 Company Management는 Post-MVP 이연** ([`pending §2.29`](../../pending_design_decisions.md)). 본 요청서는 10 User Management만 다룸.

---

## 1. 현재 보유 endpoint ([backend/app/api/v1/admin.py](../../../../backend/app/api/v1/admin.py))

| Endpoint | Method | body / query | 응답 | 용도 |
|---|---|---|---|---|
| `/admin/users` | GET | — | items[] | 10-1 List |
| `/admin/users` | POST | `{username, email, role, site_id}` | `{user_id, username, temporary_password}` | 10-2 Invite (create) |
| `/admin/users/{user_id}` | PATCH | partial fields | null | 10-3 update (Disable 포함) |
| `/admin/users/{user_id}/permissions` | GET | — | `{user_id, zone_permissions[]}` | 10-3 / 10-4 권한 조회 |
| `/admin/users/{user_id}/permissions` | POST | `{zone_ids: [...]}` | null | 10-4 권한 부여 |
| `/admin/users/{user_id}/permissions/{zone_id}` | DELETE | — | null | 10-4 권한 회수 |

### 1.1 `/admin/users` 응답 row schema ([admin_repo.py:22~33](../../../../backend/app/repositories/admin_repo.py#L22))

```sql
SELECT user_id, username, email, role, is_active, last_login_at, created_at
FROM users WHERE site_id = ... ORDER BY created_at DESC
```

→ 응답 필드: `user_id`, `username`, `email`, `role`, `is_active`(boolean), `last_login_at`, `created_at`

### 1.2 Layout과의 차이

| Layout 요구 | Backend 응답 | 갭 |
|---|---|---|
| `userId`, `email`, `role`, `lastLogin` | ✅ (snake → camel 변환만) | 없음 |
| `name` (실명 표시용) | `username` (로그인 ID 컬럼) | name 별도 컬럼 신설 vs username 활용 (§3.1) |
| `status` (active/disabled) | `is_active` (boolean) | boolean → state 매핑 (frontend 자체 처리) |
| `accessScope label` (Zone A, Zone B 등) | ❌ 없음 (별도 `/permissions` 호출 필요) | 응답 확장 vs 별도 호출 결정 (§3.2) |
| 권한 변경 이력 | ❌ 없음 (audit log 테이블 없음) | layout에서 제거 (`page_layout_outline §15-3` 갱신 완료) |

---

## 2. 글로벌 합의 (Dashboard / Inventory / Alerts 선례)

- envelope: `{ success, data, message }`
- snake_case + frontend `core/normalize.js` toCamel
- denormalize (relevant lookup data 같이 보내기) — 99_api §4
- enum 코드값 + 다국어 i18n 분리 — 99_api §9

---

## 3. 요청 항목

### 3.1 `display_name` (실명) 컬럼 정책 — [`backend_account_request §3.4`](backend_account_request.md) 참조

본 항목은 user 식별 정보 전반의 결정 사항이라 account 도메인 요청서에서 정리. `/admin/users` 응답에도 동일하게 적용됨 (옵션 A 채택 시 `display_name` 필드 포함, 옵션 B 채택 시 `username` 활용).

→ 결정 기다림. 어느 옵션이든 frontend는 진행 가능.

### 3.2 `/admin/users` 응답에 accessScope label 포함 — 🔴 즉시

#### 왜 필요한가

10-1 User List 화면에서 각 row에 그 사용자가 접근 가능한 zone label 표시 (예: "Zone A, Zone B"). 운영자가 한눈에 누가 어느 zone 담당인지 확인.

#### 현재 갭

`/admin/users` 응답엔 zone 정보 없음. 각 user의 권한은 별도 `/admin/users/{id}/permissions` 호출 필요.

#### 대안 비교

| 옵션 | 장점 | 단점 |
|---|---|---|
| ❌ frontend가 user 목록 받은 후 각 user의 permissions 병렬 호출 | backend 변경 X | N+1 호출 (사용자 N명 × 1회) / 페이지네이션 시 더 비효율 |
| ✅ **A**: `/admin/users` 응답에 `zone_permissions[]` 또는 `access_scope_label` 같이 받기 | 1회 호출 / N+1 방지 | backend가 user-zone JOIN 또는 sub-query 추가 |
| **B**: 별도 endpoint `GET /admin/users/permissions` (모든 user의 권한 한 번에) | 명시적 분리 | endpoint 신설 |

#### Frontend 권장

**옵션 A** — `/admin/users` 응답 확장. Dashboard 합의서 §1의 ID + 이름 denormalize 패턴과 일관.

#### 제안 schema

```json
{
  "items": [{
    "user_id": "user-001",
    "username": "kim123",
    "email": "...",
    "role": "ops_manager",
    "is_active": true,
    "last_login_at": "...",
    "created_at": "...",
    "zone_permissions": [
      { "zone_id": "zone-A", "zone_name": "Zone A" },
      { "zone_id": "zone-B", "zone_name": "Zone B" }
    ]
  }]
}
```

`zone_permissions` 배열만 있으면 frontend가 label 산출 ("Zone A, Zone B" 또는 "Zone A 외 2개").

### 3.3 `is_active` boolean 처리 정책 — 🟢 변경 요청 없음

#### 현재 상태

backend는 `is_active: boolean`로 active / disabled 표현. layout의 `status` 컬럼은 이걸 매핑해서 표시.

#### Frontend 처리

| `is_active` | 화면 표시 |
|---|---|
| `true` | `Active` (녹색 뱃지) |
| `false` | `Disabled` (회색 뱃지) |

→ **backend 변경 요청 X**. frontend i18n + CSS 매핑으로 처리.

> 향후 `pending_invite` / `suspended` 같은 상태 추가 시 enum 도입 검토 (Post-MVP).

### 3.4 임시 비밀번호 응답 정책 명시 — 🟢 confirmation only

#### 현재 상태

`POST /admin/users` 응답에 `temporary_password` 평문 1회 반환 ([admin_service.py:35~53](../../../../backend/app/services/admin_service.py#L35)). bcrypt 해시만 DB 저장이라 이후 조회 불가.

#### Frontend 처리

- Modal Submitted state에서 한 번만 큰 글씨로 표시
- 복사 버튼 + (선택) print view
- "운영자가 사용자에게 직접 전달" 안내
- Close 전 confirmation ("복사 / 전달 완료하셨나요?")

자세한 흐름: [`page_layout_outline §15-2 Invite Modal`](../../page_layout_outline.md).

→ **backend 변경 요청 X**. 정책 명시만.

### 3.5 Disable User 흐름 — 🟢 변경 요청 없음

`PATCH /admin/users/{id}` body에 `is_active: false` 보내면 끝. 별도 disable endpoint 신설 X.

→ **backend 변경 요청 X**.

---

## 4. Frontend 자체 처리 (backend 변경 X)

| 항목 | 처리 |
|---|---|
| `temporary_password` 1회 표시 / 복사 / print | Modal Submitted state UI |
| `is_active` → status 뱃지 | i18n + CSS 매핑 |
| accessScope label 생성 | `zone_permissions[].zone_name` → "Zone A, Zone B" 또는 "Zone A 외 2개" |
| **Role-based scope picker** (10-4 Permission Assignment) | 대상 role 따라 zone / warehouse 다른 picker. warehouse 선택 시 zone_ids[]로 frontend expand 후 `POST /admin/users/{id}/permissions` 호출. backend zone 단위 단일 모델 유지 |
| `super_admin` 대상 처리 | scope picker 자체 숨김 (default 전체 권한) |
| `ai_monitor` 대상 처리 | AI Console 접근권 단일 토글 |

---

## 5. 합의 결과 (backend 회신 후 갱신)

| 항목 | 요청 | 결과 |
|---|---|---|
| 3.1 `display_name` 정책 — account_request §3.4에서 결정 | — | ⏳ (account에서 처리) |
| 3.2 `/admin/users` 응답에 `zone_permissions[]` 포함 | — | ⏳ |
| 3.3 `is_active` boolean — frontend 매핑 | — | ✅ 변경 X |
| 3.4 임시 비밀번호 응답 — 정책 명시 | — | ✅ 변경 X |
| 3.5 Disable — PATCH 통합 | — | ✅ 변경 X |

---

## 6. 우선순위

| 우선순위 | 항목 | 차단 영향 |
|---|---|---|
| 🔴 즉시 | §3.2 accessScope label 응답 확장 | 10-1 User List N+1 호출 차단 |
| 🟡 1차 | §3.1 `display_name` — account_request §3.4 결정 따름 | 10-1 User List 표시 가독성 (username 대체 가능) |
| 🟢 후순위 | §3.3 status enum, §3.4 임시 비번, §3.5 Disable | 모두 frontend 자체 처리 / 정책 명시만 |
| 🔵 Post-MVP | audit log (권한 변경 이력) | 운영 감사 추적 — MVP는 layout에서 제거 |

🔴 §3.2만 합의되어도 10 User Management mock + 컴포넌트 작업 진행 가능.

---

## 변경 이력

| 일자 | 내용 | 작성자 |
|---|---|---|
| 2026-05-11 | 초안 작성 — 10 User Management 4건 정리 (3 즉시/1차, 3 confirmation only). 11 Company Mgmt는 Post-MVP 이연 (pending §2.29) | Frontend (BK) |
