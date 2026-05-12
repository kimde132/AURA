# User Management 도메인 — Backend API 요청서 (통합)

> **작성**: Frontend (BK)
> **요청일**: 2026-05-12 — 통합 정리
> **Swagger**: https://k14s302.p.ssafy.io/api/v1/docs
> **커버 페이지**: 00-2 Password Reset Request / 09 Account Profile / 10 User Management (10-1 List / 10-2 Invite Modal / 10-3 Detail / 10-4 Permission Assignment)
> **참고 문서**:
> - [page_layout_outline.md §5, §15](../../page_layout_outline.md)
> - [page_data_requirements.md §10](../../page_data_requirements.md)
> - [pending_design_decisions.md](../../pending_design_decisions.md) Track1 note - User Management create account scope
> - [backend_account_request.md](backend_account_request.md) (display_name 정책 / `/auth/me`)
> - [backend/app/api/v1/admin.py](../../../../backend/app/api/v1/admin.py), [auth.py](../../../../backend/app/api/v1/auth.py)
>
> **통합 대상 (선행 문서 — deprecation 예정)**:
> - [backend_users_request.md](backend_users_request.md) — 10 기본 (2026-05-11 작성)
> - [backend_user_permissions_request.md](backend_user_permissions_request.md) — 10 권한 (2026-05-12 작성)
> - [backend_password_reset_request.md](backend_password_reset_request.md) — 비밀번호 흐름 (2026-05-12 작성)

본 문서는 User Management 도메인에 필요한 backend API 정합을 한 곳에 통합 정리. 기존 분산 3 파일은 deprecation 예정이며, 본 문서가 단일 진실 소스.

> 🔵 **11 Company Management는 Post-MVP 이연** ([`pending §2.29`](../../pending_design_decisions.md)). 본 요청서는 다루지 않음.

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
| **`/admin/users/{user_id}/reset-password`** | POST | 10-3 운영자 reset / temp 재발급 | ⏳ **신설 요청** |
| **`/auth/password-reset-requests`** | POST | 00-2 비로그인 사용자 reset 요청 (큐 등록) | ⏳ **확인 / 신설** |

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

## 5. 합의 결과 (backend 회신 후 갱신)

| 항목 | 요청 | 결과 |
|---|---|---|
| 3.1 `POST /admin/users/{id}/reset-password` 신설 | — | ⏳ |
| 3.2 `POST /auth/password-reset-requests` 확인/신설 | — | ⏳ |
| 3.3 `display_name` 정책 — account_request §3.4에서 결정 | — | ⏳ (account에서 처리) |
| 3.4 흐름 A UI 흡수 (Post-MVP, §3.2 흐름 A 진입 시 함께) | — | ⏳ Post-MVP 대기 |

---

## 6. 우선순위

| 우선순위 | 항목 | 차단 영향 |
|---|---|---|
| 🔴 즉시 | §3.1 `reset-password` endpoint 신설 | 10-3 User Detail 운영자 reset 흐름 |
| 🟡 1차 | §3.3 `display_name` — account_request §3.4 결정 따름 | 10-1 User List 표시 가독성 (username으로 대체 가능) |
| 🔵 Post-MVP | §3.2 `password-reset-requests` — 자동화 정책 미정 / Track2 흐름 | 00-2 self-service reset 흐름 (MVP는 frontend mock 또는 운영자 reset 흐름 권장) |
| 🔵 Post-MVP | §3.4 흐름 A UI 흡수 (§3.2 흐름 A 후속) | Post-MVP 흐름 A 진입 시 backend 추가 요청 3건 발송 + UI 작업 |

🔴 §3.1만 합의되어도 10 User Management mock + 컴포넌트 작업 + 운영자 reset 흐름 진행 가능.

---

## 7. 변경 이력

| 일자 | 내용 | 작성자 |
|---|---|---|
| 2026-05-11 | `backend_users_request.md` 초안 — 10 기본 4건 정리 | Frontend (BK) |
| 2026-05-12 | `backend_user_permissions_request.md` 작성 — Zone Access UI 정책 정리 (table column 제거, detail lazy load) | Frontend (BK) |
| 2026-05-12 | `backend_password_reset_request.md` 작성 — 3 흐름 분리 (self / reset request / admin reset) | Frontend (BK) |
| **2026-05-12** | **통합 문서 작성** — 3 파일을 본 문서로 흡수. 기존 3 파일은 deprecation 헤더 추가 예정. backend 회신 받기 전에 backend 담당자에게 본 문서 단일 검토 요청 | Frontend (BK) |
| 2026-05-12 | §3.4 흐름 A UI 흡수 (Post-MVP) 추가 — 기존 `_memo_pending_backend_reply.md` 임시 메모 흡수. 진행 트리거 / 시점 관리 표 명시 | Frontend (BK) |
