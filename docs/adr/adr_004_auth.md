# ADR-004: JWT 인증 방식 — OAuth2PasswordBearer → HTTPBearer

- **상태**: 확정
- **날짜**: 2026-05-06

## 배경

초기 인증 방식으로 OAuth2PasswordBearer를 사용했으나 실제 로그인 API와 충돌이 발생했다.

## 문제

```
- 우리 로그인: POST /auth/login (JSON body)
- OAuth2PasswordBearer: form-data 방식 요구
- Swagger Authorize 창에서 422 Unprocessable Entity 발생
- 두 방식이 호환되지 않음
```

## 선택지 검토

| 방식 | 보안 | 구현 복잡도 | 적합성 |
|---|---|---|---|
| JSON + HTTPBearer | 보통 | 낮음 | ✅ SPA 표준 방식 |
| JSON + HTTPOnly 쿠키 | 높음 (XSS 방어) | 보통 (CSRF 필요) | 고려 가능 |
| BFF 패턴 | 높음 | 높음 | 오버엔지니어링 |
| OIDC + SSO | 매우 높음 | 매우 높음 | DHL 사내 연동 필요 |

## 결정

**JSON 로그인 + HTTPBearer 방식 채택**

```
이유
  → 병원 내부 직원 전용 시스템 (외부 노출 최소)
  → SPA + REST API 표준 패턴
  → DHL 인계 후 그쪽 인증 체계로 교체 용이
  → 구현 단순, 기업 인계 코드 가독성 우선
```

## 결과

- Swagger BearerAuth 섹션 정상 동작
- POST /auth/login → access_token 반환
- 이후 요청 Authorization: Bearer {token} 헤더 사용