# Account / Auth 도메인 — Backend API Agreements

> **작성**: Frontend (BK)
> **최초 요청일**: 2026-05-10
> **Swagger**: https://k14s302.p.ssafy.io/api/v1/docs
> **커버 페이지**: 00-1 Login + 00-2 Password Reset Modal + 09 Account Profile (+ 사이드바 Logout 액션)
> **참고 문서**:
> - [page_layout_outline.md §5, §14](../../../specs/page_layout_outline.md) (00 Auth, 09 Account Profile UI)
> - [page_data_requirements.md §10](../../../specs/page_data_requirements.md) (계정 정보)
> - [99_api_design_decisions.md §3](../../../../../docs/99_api_design_decisions.md) (Accept-Language i18n)

본 문서는 00 Auth + 09 Account Profile 페이지 작업 진입을 위한 backend API 보강 요청서. 합의된 내용은 §5에 결과 갱신 → 단일 진실 소스.

---

## 1. 현재 보유 endpoint ([backend/app/api/v1/auth.py](../../../../../backend/app/api/v1/auth.py))

| Endpoint | Method | body / query | 응답 | 용도 |
|---|---|---|---|---|
| `/auth/login` | POST | `{username, password}` | `{access_token, token_type, expires_in, is_first_login}` | 00-1 Login |
| `/auth/logout` | POST | (Bearer 토큰만) | `null` | 사이드바 Logout |
| `/auth/password` | PATCH | `{current_password, new_password}` | `null` | 09 Account Profile 비밀번호 변경 |

### 1.1 발견 사항 (layout과의 차이)

| 항목 | 현재 backend | Layout 요구 | 갭 |
|---|---|---|---|
| Login 응답에 user 정보 | 없음 (token만) | role-based 첫 화면 redirect 위해 필요 | JWT payload 추출 또는 별도 endpoint |
| `/auth/password-reset-requests` | 없음 | 00-2 Password Reset Modal에서 호출 | 신설 필요 (또는 frontend mock) |
| `/auth/me` 또는 `/admin/me` (계정 정보 조회) | 없음(?) — 확인 필요 | 09 Account Profile에서 name/email/role 표시 | 신설 또는 기존 endpoint 확인 |

---

## 2. 글로벌 합의 (Dashboard / Inventory / Alerts 선례 동일)

| 항목 | 정책 |
|---|---|
| envelope | `{ success, data, message }` |
| 응답 case | snake_case + frontend `core/normalize.js` |
| 토큰 | JWT, Authorization Bearer |
| 만료 시 | 401 응답, frontend가 자동 logout 또는 refresh (Phase 7) |
| Accept-Language | 99_api §3 패턴 |

---

## 3. 요청 항목

### 3.1 Login 응답에 user / accessScope 정보 포함 또는 별도 endpoint — 🔴 즉시

**현황**: `/auth/login` 응답이 `{access_token, expires_in, is_first_login}`만. user의 name / email / role / site_id / accessScope (관리 가능한 zone/warehouse 등) 정보가 없음.

**Frontend 사용처**:
- 사이드바 user profile 영역 (이름 / role 표시)
- 라우터 RBAC 가드 (role 기반 첫 화면 redirect)
- TopBar Scope breadcrumb (accessScope 기반 zone/warehouse 드롭다운)

**옵션**:

**(A) `/auth/login` 응답 확장** (권장)
```json
{
  "access_token": "JWT...",
  "token_type": "bearer",
  "expires_in": 3600,
  "is_first_login": true,
  "user": {
    "user_id": "user-001",
    "name": "홍길동",
    "email": "admin@aura.com",
    "role": "field_manager"
  },
  "access_scope": {
    "site_id": "site-001",
    "customer_ids": ["C-1"],
    "region_ids": ["R-1"],
    "warehouse_ids": ["W-1"],
    "zone_ids": ["Z-1", "Z-2"]
  }
}
```

**(B) `/auth/me` 별도 endpoint 신설** + frontend가 login 직후 호출
```
GET /auth/me  (Bearer 토큰)
응답: 위 user + access_scope
```

장점:
- A: 한 번의 호출로 끝, 단순
- B: `/auth/me` endpoint가 토큰 갱신 후 재조회 등 여러 use case에서 재사용 가능

**Frontend 권장**: (B) — `/auth/me` 별도 endpoint. login 외에도 토큰 만료 후 재로그인 시점, profile 페이지 진입 시 재사용 가능.

### 3.2 `POST /auth/password-reset-requests` 신설 — 🔵 Post-MVP

> **두 가지 reset 흐름 구분**:
> - **A. 사용자 self-service (본 §3.2)**: 00-2 Modal에서 사용자가 이메일 제출 → backend 기록 → 운영자 처리. 자동화 없으면 운영 가치 ↓ → Post-MVP 이연.
> - **B. 운영자 직접 reset ([`backend_user_management_agreements §3.1·§5.1`](backend_user_management_agreements.md))**: 운영자가 User Mgmt에서 사용자 행 선택 → "Reset Password" 버튼 → 새 임시 비번 발급. **MVP 필수 흐름** (✅ 합의 완료, `POST /admin/users/{id}/reset-password`).

본 §3.2는 흐름 A에 해당. MVP 운영은 흐름 B로 충분하므로 본 endpoint는 Post-MVP에 이메일 자동 발송 도입과 함께 검토.

**현황**: 00-2 Password Reset Modal에서 호출할 endpoint 없음. layout outline §5는 "관리자 재설정 요청" 흐름으로 이메일 입력 → 운영자가 manual 처리.

**제안**:

**Request**:
```json
POST /auth/password-reset-requests
{ "email": "user@aura.com" }
```

**Response**:
```json
{
  "success": true,
  "data": {
    "request_id": "req-001",
    "submitted_at": "2026-05-10T14:23:00Z"
  },
  "message": null
}
```

**Backend 책임**:
- 이메일이 존재하는 사용자인지 검증 (보안상 응답엔 노출 X — submitted 통일)
- `password_reset_requests` 컬렉션 / 테이블에 기록 (관리자가 처리할 큐)
- 운영자 알림 (선택 — 알림 시스템 또는 이메일)

**Frontend 동작**:
- Modal 제출 → endpoint 호출 → submitted state UI (관리자에게 전달됨 메시지)
- 실 비밀번호 발급은 운영자가 manual 처리 (admin tool에서)

> 임시 비밀번호 발급 / 전달 정책(이메일 자동 발송 vs 운영자 수동 처리)이 미정 상태이므로 본 endpoint는 **Post-MVP 후순위**로 둡니다. MVP는 frontend mock으로 대체 (Modal UI만 보여주고 실 호출 X) 또는 endpoint만 신설하고 단순 기록 처리.

### 3.3 09 Account Profile — `/auth/me` 또는 `/admin/me` 확인 (🔴 §3.1과 같이)

09 Account Profile 페이지에서 표시할 정보:

```
사용자 기본 정보
  ├─ name
  ├─ email
  ├─ role
  └─ access_scope (읽기 전용)
```

→ §3.1의 `/auth/me` endpoint로 해결 가능. 별도 요청 X.

### 3.4 `display_name` (실명) 컬럼 추가 정책 — 🟡 1차 합의

#### 왜 필요한가

사용자 식별 정보 — UI 가독성에 직결되는 항목입니다. 표시되는 영역:
- 09 Account Profile (본인 이름 표시)
- 10 User Management List (운영자가 사용자 식별)
- 좌측 하단 사이드바 user profile entry
- TopBar / 알림 등 사용자 이름이 들어가는 모든 영역

#### 현재 갭

backend `users` 테이블에 `username` 컬럼 1개만 있고, **실명 표시용 별도 컬럼 없음**. 현재 상태:

- `username` = 로그인 ID 역할 (예: `admin`, `kim123`)
- 실명(예: `홍길동`, `김보경`)은 별도 저장 X

#### 대안 비교

| 옵션 | 장점 | 단점 |
|---|---|---|
| **A**: backend `users` 테이블에 `display_name` (또는 `full_name`) 컬럼 추가 | 로그인 ID와 실명 분리 (전통적 회사 시스템 패턴) / UI 가독성 ↑ (`홍길동` 또는 `홍길동 (kim123)` 표시) / 동명이인 username 구별 가능 / 다국어 표시 가능 (`Accept-Language`로 한글/영문 분기, 99_api §3) | DDL 변경 + `POST /admin/users` body에 `display_name` 필드 추가 + 운영자가 사용자 생성 시 실명 입력 |
| **B**: `username`을 그대로 name으로 활용 | backend 변경 X / 단순 / MVP 빠름 | username이 `admin` / `kim123` 같이 기계적이면 UI 어색 / 동명이인 username 구별 어려움 / 실명 추적 불가 |

#### Frontend 의견

**옵션 A 권장**. 운영자 / 사용자 모두 UI에서 인식 가능한 표시명이 필요합니다 (영업/운영 환경에선 username으로 누가 누군지 즉시 인식 어려움).

다만 backend 부담 / MVP 일정 고려해서 backend dev 의견 따름. 옵션 B로 가더라도 frontend는 `username`을 화면 표시명으로 그대로 사용해서 진행 가능.

#### 옵션 A 채택 시 제안 schema

```json
{
  "user_id": "user-001",
  "username": "kim123",          // 로그인 ID (변경 불가)
  "display_name": "김보경",        // 표시명 (Accept-Language로 한글/영문 분기 가능)
  "email": "...",
  "role": "ops_manager",
  ...
}
```

영향 받는 endpoint:
- `GET /auth/me` (§3.1) — 사용자 본인 표시명
- `GET /admin/users` (users_request §3.2) — 운영자가 보는 user list
- `POST /admin/users` (요청 body에 `display_name` 추가)
- `PATCH /admin/users/{id}` (수정 가능 여부 결정)

---

### 3.5 Logout 동작 확인 — 추가 요청 없음

`POST /auth/logout`이 토큰을 Redis blacklist 처리 ([deps.py](../../../../../backend/app/core/deps.py) 확인). frontend는 호출 후 localStorage 토큰 제거 + `/login` redirect.

→ 별도 요청 X.

---

## 4. Frontend 자체 처리 (backend 변경 X)

| 항목 | 처리 방법 |
|---|---|
| 토큰 저장 | `localStorage.aura.auth.token` (이미 구현) |
| 자동 토큰 송신 | `core/http.js`가 모든 요청에 `Authorization: Bearer ...` 자동 (이미 구현) |
| 401 응답 시 logout | http.js error 핸들러에서 `/login` redirect (Phase 4 보강) |
| `is_first_login=true` 처리 | MVP는 무시 (layout §5.184 명시 — 강제 비번 변경 안 함) |

---

## 5. 합의 결과 (backend 회신 후 갱신)

> **갱신 2026-05-15 (audit)**: 변경 이력에 2026-05-11에 backend가 §3.1·§3.2를 ✅·🔵로 확정한 기록이 있는데 본 표는 ⏳로 남아있어 정합 정정. 또한 §3.4도 backend 코드 cross-check 결과 옵션 A (display_name 컬럼) 채택 확인.

| 항목 | 요청 | 결과 |
|---|---|---|
| 3.1 `/auth/me` 신설 (또는 login 응답 확장) | — | ✅ `backend/app/api/v1/auth.py:90` (B안 채택 — 별도 endpoint 신설, 2026-05-11) |
| 3.2 `POST /auth/password-reset-requests` 신설 | — | ✅ `backend/app/api/v1/auth.py:79` (구현 완료. 단 임시 비밀번호 자동 발송 정책은 🔵 Post-MVP — 별도 결정) |
| 3.4 `display_name` 컬럼 추가 (옵션 A) vs `username` 활용 (옵션 B) | — | ✅ 옵션 A 채택 — `users.display_name` 컬럼 추가 확인 (`backend/app/services/auth_service.py:88-89` fallback 로직 — `display_name` 우선, 없으면 `username`) |

---

## 6. 우선순위

| 우선순위 | 항목 | 차단 영향 |
|---|---|---|
| 🔴 즉시 | §3.1 user/accessScope 응답 (`/auth/me` 또는 login 응답 확장) | 00 Login + 09 Account Profile 작업 차단 |
| 🟡 1차 | §3.4 `display_name` 컬럼 정책 결정 | 09 Account / 10 User Mgmt UI 표시 정책 (옵션 B로 가도 frontend는 진행 가능) |
| 🔵 Post-MVP | §3.2 password-reset-requests | 임시 비밀번호 발급 정책(자동 vs 수동) 미정. MVP는 frontend mock으로 대체 가능 |

---

## 변경 이력

| 일자 | 내용 | 작성자 |
|---|---|---|
| 2026-05-10 | 초안 작성 — Login 응답 user 정보 추가 요청 + password-reset-requests 신설 검토 정리 | Frontend (BK) |
| 2026-05-11 | §5 합의 결과 갱신 — §3.1 `/auth/me` 신설 ✅ 확정 (B안 채택, ADR 없이 직접 구현), §3.2 password-reset-requests 🔵 Post-MVP 확정 | Backend |
