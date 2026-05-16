# User Management 도메인 — Backend API 합의서 (통합)

> **작성**: Frontend (BK) / Backend 합의 결과 정리
> **합의일**: 2026-05-14 (모든 backend 신설 완료)
> **Swagger**: https://k14s302.p.ssafy.io/api/v1/docs
> **상태**: 4 신설 / 3 통합 (선행 분리 요청서 흡수) / Frontend 자체 처리 9 / Frontend 측 정책 결정 1 (→ [pending §2.38](../../../progress/pending_design_decisions.md))
> **커버 페이지**: 00-2 Password Reset Request / 09 Account Profile / 10 User Management (10-1 List / 10-2 Invite Modal / 10-3 Detail / 10-4 Permission Assignment)
> **참고 문서**:
> - [page_layout_outline.md §5, §15](../../../specs/page_layout_outline.md)
> - [page_data_requirements.md §10](../../../specs/page_data_requirements.md)
> - [pending_design_decisions.md §2.38](../../../progress/pending_design_decisions.md) — Reset 큐 처리 흐름 (frontend 측 결정 대기)
> - [backend_account_agreements.md](backend_account_agreements.md) — `display_name` 정책 / `/auth/me` 정합
> - [backend/app/api/v1/admin.py](../../../../../backend/app/api/v1/admin.py), [auth.py](../../../../../backend/app/api/v1/auth.py)
>
> **선행 분리 요청서 (흡수 완료, 삭제됨)**:
> - `backend_users_request.md` — 10 기본 (2026-05-11)
> - `backend_user_permissions_request.md` — 10 권한 (2026-05-12)
> - `backend_password_reset_request.md` — 비밀번호 흐름 (2026-05-12)

본 문서는 User Management 도메인의 backend API 합의 결과 단일 정착본. 모든 backend 측 신설·변경이 완료되어 `agreements/` 폴더로 이동 (2026-05-14, api_connection_plan §7.2 정합).

> 🔵 **11 Company Management는 Post-MVP 이연** ([`pending §2.29`](../../../progress/pending_design_decisions.md)). 본 합의서는 다루지 않음.

---

## 1. 보유 / 활용 endpoint 요약

| Endpoint | Method | 용도 | MVP 사용 |
|---|---|---|---|
| `/admin/users` | GET | 10-1 User List | ✅ |
| `/admin/users` | POST | 10-2 Create + `temporary_password` 평문 1회 응답 | ✅ |
| `/admin/users/{user_id}` | PATCH | 10-3 Update (`email` / `is_active`) | ✅ |
| `/admin/users/{user_id}/permissions` | GET | 10-3 / 10-4 — 선택된 사용자의 Zone 권한 조회 | ✅ |
| `/admin/users/{user_id}/permissions` | POST | 10-4 Zone 권한 부여 | ✅ |
| `/admin/users/{user_id}/permissions/{zone_id}` | DELETE | 10-4 Zone 권한 회수 | ✅ |
| `/auth/password` | PATCH | 09 Self password change (`current_password` 필요) | ✅ |
| **`/admin/users/{user_id}/reset-password`** | POST | 10-3 운영자 reset / temp 재발급 | ✅ 구현 완료 `backend/app/api/v1/admin.py:55` |
| **`/auth/password-reset-requests`** | POST | 00-2 비로그인 사용자 reset 요청 (큐 등록) | ✅ 구현 완료 `backend/app/api/v1/auth.py:79` |

### 1.1 `/admin/users` 응답 row schema ([admin_repo.py:22~33](../../../../backend/app/repositories/admin_repo.py#L22))

```sql
SELECT user_id, username, email, role, is_active, last_login_at, created_at
FROM users WHERE site_id = ... ORDER BY created_at DESC
```

→ 응답 필드: `user_id`, `username`, `email`, `role`, `is_active`, `last_login_at`, `created_at`.
**`zone_permissions[]`는 미포함** (별도 `/permissions` 호출).

### 1.2 Layout vs Backend 응답 갭

| Layout 요구 | Backend 응답 | 갭 / 처리 |
|---|---|---|
| `userId`, `email`, `role`, `lastLogin` | ✅ (snake→camel만) | 처리 완료 |
| `name` (실명 표시) | `username` (로그인 ID) | `display_name` 정책 — account §3.4 결정 따름 (§3.3) |
| `status` (active/disabled) | `is_active` (boolean) | frontend i18n + CSS 매핑 (§4.6) |
| Zone Access label (예: "Zone A, Zone B") | ❌ 없음 (별도 호출) | **MVP에서 컬럼 제거 — detail 패널만** (§4.1, §4.2) |
| 권한 변경 이력 (audit log) | ❌ 없음 | layout에서 제거 완료 (`page_layout_outline §15-3`) |

---

## 2. 글로벌 합의

- envelope: `{ success, data, message }`
- snake_case + frontend `core/normalize.js` toCamel
- denormalize (관련 lookup 데이터 같이 — 99_api §4)
- enum 코드값 + i18n 분리 (99_api §9)

---

## 3. 요청 항목 (backend 신설 또는 확인 필요)

### 3.1 `POST /admin/users/{user_id}/reset-password` 신설 — 🔴 즉시

#### 왜 필요한가

운영자가 10-3 User Detail에서 사용자 비밀번호를 재설정하는 흐름. 사용자 측 self-service request(§3.2)는 Post-MVP이므로 MVP는 운영자 reset이 유일한 reset 경로.

#### 현재 갭

backend `users` 관련 endpoint 중 비밀번호 재설정 전용 없음:
- `PATCH /admin/users/{id}`는 일반 필드 부분 업데이트 (password_hash 직접 변경 보안상 권장 X)
- `POST /admin/users` 생성 시점엔 temp 발급되지만 기존 사용자 재설정 경로 없음

#### 대안 비교

| 옵션 | 장점 | 단점 |
|---|---|---|
| ❌ frontend가 PATCH로 password_hash 직접 전달 | 신설 X | 평문 비번을 frontend에서 해시화 / 보안 위험 |
| ❌ 기존 `POST /admin/users` 재호출 (delete + create) | 신설 X | user_id 변경 (FK 깨짐) / 비현실적 |
| ✅ **`POST /admin/users/{id}/reset-password` 신설** | 책임 분리 / 보안 (해시화 backend 전담) / 생성 시 임시 비번 발급 로직 재활용 가능 | 신규 endpoint 1건 |

#### 제안 schema

**Request**:
```
POST /admin/users/{user_id}/reset-password
(body 없음 — 운영자 권한으로 비번 재발급 트리거)
```

**Response**:
```json
{
  "success": true,
  "data": {
    "user_id": "user-001",
    "username": "hana.lee",
    "temporary_password": "x7B!q9Pa"
  },
  "message": null
}
```

#### Backend 구현 힌트

`admin_service.create_user`의 `temp_password = secrets.token_urlsafe(8)` + `password_hash = hash_password(...)` 패턴을 재사용. 가능하면 `is_first_login = True`로 설정해서 사용자가 다음 로그인 시 09 Account Profile에서 변경 권장 (MVP는 강제 X).

#### Frontend UX

- 10-3 User Detail 우측 액션 패널에 "Reset Password" 버튼
- 클릭 → Confirmation modal → 확인 → backend 호출 → 응답에 임시 비번
- 한 번만 표시 + `Copy` 버튼 + 확인형 close
- 운영자가 사용자에게 직접 전달 (생성 시 흐름과 동일)
- ⚠️ **노출 정책**: 기본 detail 패널에는 Reset Password 버튼을 상시 노출하지 않고, **password reset request가 들어온 사용자에게만 pending indicator + action 노출** 방향이 적절 (Phase 2 정착 후 결정)

### 3.2 `POST /auth/password-reset-requests` 확인 / 신설 — 🔵 Post-MVP

#### 왜 필요한가

00-2 Password Reset Request Modal — 비로그인 사용자가 본인 계정에 대해 reset 요청을 큐에 등록. 운영자가 큐 보고 §3.1 endpoint로 처리.

#### 현재 갭

backend에 해당 endpoint 존재 여부 미확인. 없으면 신설 필요.

#### 제안 schema

**Request**:
```json
POST /auth/password-reset-requests
{
  "username_or_email": "hana.lee"
}
```

**Response**:
```json
{
  "success": true,
  "data": {
    "request_id": "reset-001",
    "submitted_at": "2026-05-12T10:00:00Z"
  },
  "message": null
}
```

#### Security rule

- 응답은 **계정 존재 여부를 드러내지 않음**. 존재하지 않는 사용자여도 동일한 성공형 메시지 반환 (이메일 enumeration 방어).

#### Frontend UX

- Login 화면에서 `Request password reset` 클릭
- username/email 입력 → 요청 완료 화면
- "관리자에게 요청이 전달되었습니다" 메시지만 표시
- 요청 시각 / 큐 상태는 10 User Management MVP 화면에 표시하지 않음 (Track2)

#### Backend 확인 필요

- endpoint 존재 여부
- 없다면 신설 + reset request 저장 위치 / status 정책 정의
- account_request §3.2와 정합 (Post-MVP 이연 결정 그대로)

### 3.3 `display_name` (실명) 컬럼 정책 — ⏳ account_request §3.4 결정 따름

본 항목은 user 식별 정보 전반의 결정 사항이라 **account 도메인 요청서에서 정리**. `/admin/users` 응답에도 동일하게 적용됨 (옵션 A 채택 시 `display_name` 필드 포함, 옵션 B 채택 시 `username` 활용).

→ 결정 대기. 어느 옵션이든 frontend는 진행 가능.

### 3.4 흐름 A (사용자 self-service reset) UI 흡수 — 🔵 Post-MVP

#### 배경

비밀번호 reset 흐름은 두 가지로 분리됨 (§3.1 / §3.2):

- **흐름 A**: 사용자 self-service reset 요청 — 00-2에서 사용자가 username/email 입력 → `POST /auth/password-reset-requests` (§3.2) → 큐에 등록
- **흐름 B**: 운영자 직접 reset — 10-3 User Detail에서 운영자가 `POST /admin/users/{id}/reset-password` (§3.1) 호출

흐름 A가 Post-MVP에 도입되면 큐를 어디서 운영자가 처리할지 결정 필요.

**결정 (2026-05-11)**: 큐 노출 UI를 **별도 inbox 화면이 아니라 10 User Management 동선에 흡수**. 운영자가 User Detail 우측 패널에서 "Pending reset request" 배지를 보고 §3.1 endpoint를 그대로 호출하는 흐름.

#### Post-MVP 단계에서 backend에 추가 요청 예정 (지금 결정 X)

흐름 A 도입 시점이 확정되면 backend에 다음 항목 추가 요청:

| # | 항목 | 비고 |
|---|---|---|
| 1 | `GET /admin/users` 응답에 `has_pending_reset_request: boolean` | User 목록 행에 배지 노출 — 운영자가 목록 단계에서 처리할 사용자 식별 |
| 2 | `GET /admin/users/{id}` 응답에 pending request 메타 (`submitted_at`, `request_id`) | User Detail 우측 패널에서 요청 시각/근거 표시 |
| 3 | 운영자가 §3.1 reset 처리 시 `password_reset_requests.status = 'resolved'` 자동 마킹 | 큐 정합성 — 운영자가 별도 마킹 액션 안 해도 자동 처리 |

#### 추가 검토 후보 (Post-MVP 진입 시점에 결정)

- `password_reset_requests` 테이블 schema (이미 §3.2 응답에 `request_id`, `submitted_at` 명시. `status` 컬럼 정책은 backend 결정 영역)
- 큐가 오래된 경우 자동 만료 정책 (예: 7일 후 `expired`)
- 운영자가 reject 가능 여부 (manual rejection action endpoint)

#### 진행 트리거 / 시점 관리

| 시점 | 액션 |
|---|---|
| **현재 (2026-05-12)** | 본 §3.4 대기 상태. backend 추가 요청 X (아직 §3.2 자체가 Post-MVP) |
| §3.2 backend 회신 + Post-MVP 진입 결정 시 | 본 §3.4 항목들을 backend에 요청 (별도 message 또는 본 문서 재검토) |
| Post-MVP 흐름 A 구현 진입 | §3.4 1~3번 항목 backend 합의 + frontend UI 작업 (10-1 list 배지 / 10-3 detail 메타 / 자동 마킹 검증) |

→ §3.4는 흐름 A 도입 시점까지 **대기 상태**. 본 문서 §5 합의 결과 표에 ⏳ Post-MVP로 표시.

---

## 4. Frontend 자체 처리 (backend 변경 X)

### 4.1 User List table 컬럼 정책

**MVP 컬럼**: `User` / `Role` / `Account Status` / `Actions`

표에서는 `Email`, `Last Login`, `Created At`, `Updated At`, `Zone Access`를 **기본 컬럼으로 노출하지 않음**.

**이유**:
- `GET /admin/users`는 Zone 권한 요약을 반환하지 않음
- 모든 row에 Zone Access를 보여주려면 사용자 수만큼 `/permissions` 추가 호출 (N+1)
- User Management 주 흐름은 "사용자 선택 후 우측 패널에서 권한 확인/수정"이므로 Zone Access는 detail 영역이 적절

### 4.2 Selected User Detail 패널 (lazy load)

사용자 row 클릭 시:

1. `GET /admin/users`로 받은 row 데이터를 우측 패널에 먼저 표시
2. 선택된 `user_id`에 대해서만 `GET /admin/users/{user_id}/permissions` 호출
3. 응답의 `zone_permissions[]`를 Zone Access chip으로 표시

권장 UX:
- row 클릭 직후 우측 패널 기본 정보 즉시 표시
- Zone Permissions 영역은 skeleton 또는 "Loading access..." 상태
- 권한 조회 실패 시 우측 패널의 Zone Permissions 영역에만 오류 표시

### 4.3 Row 클릭 / kebab action 정책

Desktop User Management에서는 **row kebab action을 두지 않음**. Row click은 우측 detail 패널 갱신이고, 수정/권한/비활성화 액션은 우측 패널 버튼에서 처리.

### 4.4 Scope picker (Company > Warehouse > Zone)

Create Account / Edit Zone Access UI는 Company > Warehouse > Zone 계층 선택을 사용. 현재 backend 저장 모델은 `zone_permissions(user_id, zone_id)` 기준이므로 **frontend가 최종 `zone_ids[]`로 확장해서 전송**.

예시:
- Company = DHL / All Warehouses / All Zones 선택 → frontend가 현재 site 내 모든 zone_id를 `zone_ids[]`로 확장
- Warehouse 1 / All Zones 선택 → frontend가 Warehouse 1 아래 모든 zone_id를 `zone_ids[]`로 확장
- Zone A 선택 → `["zone-A"]`

이 방식으로 진행하려면 frontend가 scope selector용 Company/Warehouse/Zone 목록을 가져올 수 있어야 함. TopBar scope selector에서 같은 데이터가 있다면 재사용. 없다면 별도 scope list endpoint 필요 — **Track2 확인 대상**.

### 4.5 Role별 scope picker UI 분기

| 대상 role | scope picker |
|---|---|
| `field_manager` | Company / Warehouse / Zone 계층 선택 |
| `ops_manager` | 동일 (Warehouse 단위 default) |
| `super_admin` | 자체 숨김 (default 전체 권한) |
| `ai_monitor` | AI Console 접근권 단일 토글 (zone 권한 불필요) |

### 4.6 임시 비밀번호 응답 UI 정책

- Modal Submitted state에서 한 번만 큰 글씨로 표시
- `Copy` 버튼 + (선택) print view
- "운영자가 사용자에게 직접 전달" 안내
- Close 전 confirmation ("복사 / 전달 완료하셨나요?")

자세한 흐름: [`page_layout_outline §15-2 Invite Modal`](../../page_layout_outline.md).

### 4.7 `is_active` 매핑

| `is_active` | 화면 표시 |
|---|---|
| `true` | `Active` (녹색 뱃지) |
| `false` | `Disabled` (회색 뱃지) |

향후 `pending_invite` / `suspended` 같은 상태 추가 시 enum 도입 검토 (Post-MVP).

### 4.8 Disable 흐름

`PATCH /admin/users/{id}` body에 `is_active: false` 보내면 끝. 별도 disable endpoint 신설 X.

### 4.9 비밀번호 흐름 — 3 API 분리

세 흐름을 명확히 분리. **상호 대체 불가**.

| 흐름 | API | 위치 |
|---|---|---|
| Self password change | `PATCH /auth/password` (`current_password` 필요) | 09 Account Profile |
| 비로그인 사용자 reset 요청 (큐 등록) | `POST /auth/password-reset-requests` | 00-2 Password Reset Modal |
| 운영자 reset / temp 재발급 | `POST /admin/users/{user_id}/reset-password` | 10-3 User Detail |

---

## 5. 합의 결과 (Backend 적용 완료, 2026-05-14)

> 4 신설 / 1 정책 대안 채택. Frontend 측 워크플로우 결정만 `pending §2.38`에 분리 (10 User Management 구현 진입 시 트리거).

### 5.1 핵심 endpoint 적용 상태

| 항목 | 요청 | 결과 |
|---|---|---|
| 3.1 `POST /admin/users/{id}/reset-password` 신설 | — | ✅ 적용 ([admin.py:55-65](../../../../../backend/app/api/v1/admin.py#L55) + [admin_service.py:67-78](../../../../../backend/app/services/admin_service.py#L67)). 요청 schema 정합 (`{ user_id, username, temporary_password }`). `is_first_login=True`도 설정됨 |
| 3.2 `POST /auth/password-reset-requests` 확인/신설 | — | ✅ 적용 ([auth.py:79-87](../../../../../backend/app/api/v1/auth.py#L79) + `auth_service.create_password_reset_request`). 요청 schema 정합 (`{ username_or_email }` → `{ request_id, submitted_at }`). **MVP 진입 — Post-MVP 이연 결정 폐기** (backend가 MVP 단계에서 적용 완료) |
| 3.3 `display_name` 정책 — account_request §3.4에서 결정 | — | ✅ 적용 ([admin_repo.py:25](../../../../../backend/app/repositories/admin_repo.py#L25) `find_users`에 `display_name` 포함). account agreement §3.4 옵션 A (`users.display_name` 컬럼 추가) 정합 |
| 3.4 흐름 A UI 흡수 (Post-MVP, §3.2 흐름 A 진입 시 함께) | — | 🟡 **부분 적용 — 정책 차이 발생** (§5.2 참조) |

### 5.2 §3.4 흐름 A — Backend는 명시 마킹 방식으로 신설

**Frontend 원안 (요청서 §3.4)**: 운영자가 §3.1 reset-password 호출하면 `password_reset_requests.status = 'resolved'` **자동 마킹** + `GET /admin/users`에 `has_pending_reset_request: boolean` 추가 + `GET /admin/users/{id}`에 pending 메타.

**Backend 실제 적용**: 자동 마킹 대신 **별도 큐 endpoint를 두고 명시 마킹** — 운영자가 큐를 보고 처리한 뒤 직접 마킹 호출.

#### 신설된 큐 endpoint

| Endpoint | Method | 용도 | 위치 |
|---|---|---|---|
| `/admin/users/password-reset-requests` | GET | 큐 list 조회 (status='pending' default, page/limit pagination) | [admin.py:153-162](../../../../../backend/app/api/v1/admin.py#L153) |
| `/admin/users/password-reset-requests/{request_id}` | PATCH | status='completed' 마킹 + `completed_at` / `completed_by` 기록 | [admin.py:165-181](../../../../../backend/app/api/v1/admin.py#L165). 409 already_completed 가드 포함 |

#### 두 방식 비교

| 차원 | Frontend 원안 (자동 마킹 + user list 배지) | Backend 적용 (명시 마킹 + 별도 큐 endpoint) |
|---|---|---|
| 마킹 책임 | reset-password endpoint 내부에서 묵시적 처리 | 운영자가 PATCH 호출 (또는 frontend가 reset 직후 chain 호출) |
| 동시 reset 처리 | 한 사용자에게 여러 pending request 있을 시 모호 | 큐 항목 단위로 명시 처리 — 다중 요청 시 어떤 것을 닫는지 명확 |
| 운영자 시야 | 10-1 user list에서 배지로 확인 | 별도 큐 화면 또는 user detail 진입 시 호출 |
| Transaction 정합성 | reset-password 안에서 두 테이블 update — 한쪽 실패 시 롤백 부담 | 두 endpoint 분리 — 각자 단순 |
| 409 already_completed 가드 | 자동이라 충돌 케이스 처리 모호 | 명시 가드 ([admin.py:179](../../../../../backend/app/api/v1/admin.py#L179)) |

→ Backend 방식이 트랜잭션·정합성 측면에서 더 깔끔. **Frontend 정책을 Backend 방식에 맞춰 정정** (§5.3).

### 5.3 Frontend 워크플로우 정책 변경 (§3.4 정정)

**채택할 흐름** (Backend 적용 정합):

1. **00-2 Password Reset Modal**: 사용자가 username/email 입력 → `POST /auth/password-reset-requests` (§3.2) → 큐에 등록 (status='pending')
2. **10 User Management (또는 별도 큐 화면)**: 운영자가 `GET /admin/users/password-reset-requests?status=pending`으로 큐 조회 → 처리할 사용자 식별
3. **10-3 User Detail**: 운영자가 `POST /admin/users/{user_id}/reset-password` (§3.1) → 임시 비번 응답
4. **마킹 처리**: 운영자가 임시 비번 전달 완료 확인 후 `PATCH /admin/users/password-reset-requests/{request_id}` 호출 → status='completed'

#### Frontend 작업 결정 사항 — `pending §2.38`로 분리

10 User Management 구현 진입 시 다음 두 결정 필요. 자세한 옵션 비교는 [pending §2.38](../../../progress/pending_design_decisions.md):

- **2.38.1** 큐 노출 위치: 별도 큐 화면 / User Detail 통합 / 둘 다
- **2.38.2** 자동 chain 마킹 vs 운영자 수동 마킹

선택 사항 (참고):
- user list 배지: Backend가 `has_pending_reset_request` 컬럼을 추가하지 않았으므로 frontend가 큐 list 응답을 보조적으로 결합해서 user row에 배지 표시 가능 (옵션).

### 5.4 정합성·진척 요약

| 우선순위 | 항목 | 상태 |
|---|---|---|
| 🔴 즉시 | §3.1 reset-password | ✅ 완료 |
| 🔴 즉시 | §3.2 password-reset-requests | ✅ 완료 (Post-MVP 이연 결정 폐기, MVP 진입) |
| 🟡 1차 | §3.3 display_name | ✅ 완료 (account 합의 정합) |
| 🟡 1차 | §3.4 흐름 A | ✅ backend 적용 완료 — frontend 정책은 [pending §2.38](../../../progress/pending_design_decisions.md)로 분리 |

모든 backend 측 작업 완료. 남은 작업은 **frontend 측 워크플로우 정책 결정 (pending §2.38) + UI 구현**.

---

## 6. 핵심 응답 schema (Frontend 참고 — 현재 적용본)

### `POST /admin/users/{user_id}/reset-password`

```json
{
  "success": true,
  "data": {
    "user_id":            "user-001",
    "username":           "hana.lee",
    "temporary_password": "x7B!q9Pa"
  },
  "message": null
}
```

### `POST /auth/password-reset-requests`

Request: `{ "username_or_email": "hana.lee" }`

Response: `{ "success": true, "data": { ... }, "message": null }` (security rule: 계정 존재 여부 노출 X)

### `GET /admin/users/password-reset-requests?status=pending&page=1&limit=20`

```json
{
  "success": true,
  "data": {
    "items": [
      {
        "request_id":  "reset-001",
        "user_id":     "user-001",
        "username":    "hana.lee",
        "display_name": "이하나",
        "email":       "hana@example.com",
        "status":      "pending",
        "requested_at": "2026-05-14T09:00:00Z",
        "completed_at": null
      }
    ],
    "total_count": 1
  }
}
```

### `PATCH /admin/users/password-reset-requests/{request_id}`

Response: `{ "request_id", "status": "completed", "completed_at": "2026-05-14T10:00:00Z" }`

에러 케이스: 404 not_found / 409 already_completed

### `GET /admin/users` row schema (display_name 포함)

```json
{
  "user_id":      "user-001",
  "username":     "hana.lee",
  "display_name": "이하나",
  "email":        "hana@example.com",
  "role":         "field_manager",
  "is_active":    true,
  "last_login_at": "2026-05-14T08:30:00Z",
  "created_at":   "2026-05-01T00:00:00Z"
}
```

---

## 7. 우선순위 (히스토리)

> Backend 적용 완료 후 본 표는 히스토리 참고용. 현재 진척 상태는 §5 참조.

| 우선순위 | 항목 | 차단 영향 |
|---|---|---|
| 🔴 즉시 | §3.1 `reset-password` endpoint 신설 | 10-3 User Detail 운영자 reset 흐름 |
| 🟡 1차 | §3.3 `display_name` — account_request §3.4 결정 따름 | 10-1 User List 표시 가독성 (username으로 대체 가능) |
| 🔵 Post-MVP | §3.2 `password-reset-requests` — 자동화 정책 미정 / Track2 흐름 | 00-2 self-service reset 흐름 (MVP는 frontend mock 또는 운영자 reset 흐름 권장) |
| 🔵 Post-MVP | §3.4 흐름 A UI 흡수 (§3.2 흐름 A 후속) | Post-MVP 흐름 A 진입 시 backend 추가 요청 3건 발송 + UI 작업 |

---

## 8. 변경 이력

| 일자 | 내용 | 작성자 |
|---|---|---|
| 2026-05-11 | `backend_users_request.md` 초안 — 10 기본 4건 정리 | Frontend (BK) |
| 2026-05-12 | `backend_user_permissions_request.md` 작성 — Zone Access UI 정책 정리 (table column 제거, detail lazy load) | Frontend (BK) |
| 2026-05-12 | `backend_password_reset_request.md` 작성 — 3 흐름 분리 (self / reset request / admin reset) | Frontend (BK) |
| **2026-05-12** | **통합 문서 작성** — 3 파일을 본 문서로 흡수. 기존 3 파일은 deprecation 헤더 추가 예정. backend 회신 받기 전에 backend 담당자에게 본 문서 단일 검토 요청 | Frontend (BK) |
| 2026-05-12 | §3.4 흐름 A UI 흡수 (Post-MVP) 추가 — 기존 `_memo_pending_backend_reply.md` 임시 메모 흡수. 진행 트리거 / 시점 관리 표 명시 | Frontend (BK) |
| 2026-05-14 | Backend 회신 + 구현 감사 — §3.1·§3.2·§3.3 적용 / §3.4는 backend가 명시 마킹 + 별도 큐 endpoint로 신설 (자동 마킹 안 아닌 더 깔끔한 패턴). §5 Backend 적용 상태 + §5.2 정책 차이 비교 + §5.3 Frontend 워크플로우 정정 + §6 핵심 응답 schema 추가 | Frontend (BK) |
| 2026-05-14 | 모든 backend 측 작업 완료 — `agreements/backend_user_management_agreements.md`로 이동 (api_connection_plan §7.2 정합). Frontend 측 워크플로우 결정은 [pending §2.38](../../../progress/pending_design_decisions.md)로 분리 | Frontend (BK) |
