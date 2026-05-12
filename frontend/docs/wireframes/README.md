# Wireframe Image Index

이 폴더는 최신 설계 중 상태별 화면, 모달, 에러 상태처럼 한 페이지의 여러 변형을 PNG로 보관합니다.

주요 11개 화면의 기준 이미지는 상위의 `screens_wireframe/`을 먼저 확인합니다.

## Naming Rule

```text
{page-number}_{page-name}_{state}.png
```

예시:

```text
00-1_login_default.png
00-1_login_error.png
00-2_password_reset_request.png
00-2_password_reset_submitted.png
10-1_user_list_default.png
10-2_add_user_modal_submitted.png
```

## Images

| 파일 | 화면 | 상태 |
|---|---|---|
| [00-1_login_default.png](./00-1_login_default.png) | Login | 기본 |
| [00-1_login_error.png](./00-1_login_error.png) | Login | 로그인 실패 에러 |
| [00-2_password_reset_request.png](./00-2_password_reset_request.png) | Password Reset Request | 요청 입력 |
| [00-2_password_reset_submitted.png](./00-2_password_reset_submitted.png) | Password Reset Request | 요청 완료 |
| [01_dashboard.png](./01_dashboard.png) | Dashboard | 최신 보정안 |
| [10-1_user_list_default.png](./10-1_user_list_default.png) | User Management | 사용자 목록 기본 |
| [10-1_user_list_with_reset_request.png](./10-1_user_list_with_reset_request.png) | User Management | 비밀번호 초기화 요청 표시 |
| [10-2_add_user_modal_default.png](./10-2_add_user_modal_default.png) | Add User Modal | 기본 |
| [10-2_add_user_modal_submitted.png](./10-2_add_user_modal_submitted.png) | Add User Modal | 제출 완료 |

## Usage

- 페이지 대표 화면은 `screens_wireframe/`에 둡니다.
- 같은 페이지의 에러, 제출 완료, 모달, 권한별 차이 등 상태 변형은 이 폴더에 둡니다.
- 새 이미지를 추가하면 이 README의 `Images` 표도 함께 갱신합니다.
