# ADR-002: Repository/Service 인터페이스 추가

- **상태**: 확정
- **날짜**: 2026-05-06

## 배경

3계층 전환 후 추상화 계층이 없어 테스트 및 구현체 교체가 어려운 상태였다.

## 문제

```
- Repository/Service를 직접 주입하여 Mock 대체 불가
- 타입 힌트가 구현체에 직접 의존
- 인터페이스 없으면 기업 인계 후 확장이 어려움
```

## 결정

**ABC 인터페이스 추가 (3계층 구조 유지)**

```
repositories/interfaces/   → 7개 ABC (68개 추상 메서드)
services/interfaces/       → 9개 ABC (48개 추상 메서드)
```

- Service 생성자의 repo 파라미터 타입을 구현체 → 인터페이스로 변경
- Private 메서드(underscore prefix)는 인터페이스에서 제외

## 결과

- 인터페이스 ↔ 구현체 메서드 1:1 매칭 검증 완료
- Mock 주입 가능한 구조
- type: ignore 0건