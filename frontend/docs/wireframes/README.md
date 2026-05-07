# Wireframe Image Index

이 폴더는 v2 Stitch / Figma 산출물 이미지를 페이지 번호와 상태 이름 기준으로 보관합니다.

V1 11장 와이어프레임 원본은 `frontend/docs/V1/screens_v1/`에 유지하고, v2 신규 / 확정 화면은 이 폴더에 저장합니다.

## Naming Rule

```text
{page-number}_{page-name}_{state}.png
```

예:

```text
00-1_login_default.png
00-1_login_error.png
00-2_password_reset_request.png
00-2_password_reset_submitted.png
```

## 00 Auth

| 파일명 | 화면 | 상태 | 문서 기준 |
|---|---|---|---|
| `00-1_login_default.png` | Login | 기본 / 입력 전 | `page_layout_outline.md` §5 |
| `00-1_login_error.png` | Login | 로그인 실패 inline error | `page_layout_outline.md` §5 |
| `00-2_password_reset_request.png` | Password Reset Request Modal | 이메일 입력 요청 | `page_layout_outline.md` §5 |
| `00-2_password_reset_submitted.png` | Password Reset Request Modal | 요청 접수 완료 | `page_layout_outline.md` §5 |

## Export Note

- Stitch / Figma에서 export할 때 위 파일명을 그대로 사용합니다.
- PNG 기준으로 저장합니다.

