# Password Reset API Request

> **작성**: Frontend (Track1)
> **작성일**: 2026-05-12
> **대상 페이지**: 00-2 Password Reset Request / 09 Account Profile / 10 User Management
> **관련 문서**:
> - [page_layout_outline.md](../../page_layout_outline.md)
> - [pending_design_decisions.md](../../pending_design_decisions.md)
> - [backend_account_request.md](backend_account_request.md)
> - [backend_users_request.md](backend_users_request.md)

비밀번호 관련 기능은 3개 흐름으로 분리한다.

---

## 1. Self password change

로그인한 사용자가 본인 비밀번호를 알고 있을 때 직접 변경하는 흐름.

### Existing API

```http
PATCH /auth/password
```

Request:

```json
{
  "current_password": "old-password",
  "new_password": "new-password"
}
```

사용 위치:

- 09 Account Profile

사용하지 않는 곳:

- 00-2 Password Reset Request
- 10 User Management admin reset/reissue

이 API는 `current_password`가 필요하므로, 사용자가 비밀번호를 잊은 상황에는 사용할 수 없다.

---

## 2. Password reset request from Login

비로그인 사용자가 로그인 화면에서 비밀번호 재설정을 요청하는 흐름.

### Required / Confirm API

```http
POST /auth/password-reset-requests
```

Request:

```json
{
  "username_or_email": "hana.lee"
}
```

Response:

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

Security rule:

- 응답은 계정 존재 여부를 드러내지 않는다.
- 존재하지 않는 사용자여도 동일한 성공형 메시지를 반환하는 것이 안전하다.

Frontend UX:

- Login 화면에서 `Request password reset` 클릭
- username/email 입력
- 요청 완료 화면 표시
- "관리자에게 요청이 전달되었습니다" 정도만 표시
- 요청 시각은 User Management MVP 화면에는 표시하지 않는다.

Backend 확인 필요:

- 해당 endpoint가 이미 구현되어 있는지 확인
- 없다면 Track2 요청 대상
- reset request 저장 위치와 status 정책 확인 필요

---

## 3. Admin reset / temporary password reissue

운영자가 사용자의 요청을 확인한 뒤 임시 비밀번호를 재발급하는 흐름.

### Required / Confirm API

```http
POST /admin/users/{user_id}/reset-password
```

Request:

```json
{}
```

Response:

```json
{
  "success": true,
  "data": {
    "user_id": "user-001",
    "username": "hana.lee",
    "temporary_password": "x7Bq9Pa2"
  },
  "message": null
}
```

Frontend UX:

- User Management의 기본 우측 detail 패널에는 Reset Password 버튼을 상시 노출하지 않는다.
- Password reset request가 있는 사용자에게만 pending indicator 또는 처리 action을 보여주는 방향이 적절하다.
- MVP에서는 requested time을 노출하지 않는다.
- 임시 비밀번호는 한 번만 보여주고 `Copy` 버튼을 제공한다.

Backend 구현 참고:

- `POST /admin/users`의 temporary password 생성 패턴을 재사용 가능
- `temporary_password` 평문은 응답에서 1회만 반환
- DB에는 hash만 저장
- 가능하면 `is_first_login=true`로 설정

---

## 4. Do not mix these APIs

```text
PATCH /auth/password
```

는 self password change 전용이다.

아래 두 흐름을 이 API로 대체하지 않는다.

- 비로그인 사용자의 password reset request
- 운영자의 temporary password reissue

---

## 5. MVP decision

- 09 Account Profile: `PATCH /auth/password` 사용
- 00-2 Password Reset Request: `POST /auth/password-reset-requests` 확인/요청
- 10 User Management: 기본 액션에서 Reset Password 제거
- Reset request 처리 UI/API는 Track2 확인 후 연결
