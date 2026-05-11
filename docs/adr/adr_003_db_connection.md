# ADR-003: DB 연결 전역 변수 → app.state 방식 전환

- **상태**: 확정
- **날짜**: 2026-05-06

## 배경

초기 DB 연결 코드가 모듈 전역 변수(`_client`, `_engine` 등)로 관리되었다.

## 문제

```
- 전역 변수는 테스트 환경에서 인스턴스 간 격리 불가
- 멀티 프로세스 환경에서 예기치 않은 동작 가능
- 미연결 시 RuntimeError(500) 발생 → 의미 없는 에러 코드
```

## 선택지

| 방식 | 장점 | 단점 |
|---|---|---|
| 전역 변수 | 단순 | 테스트 격리 불가, 500 에러 |
| app.state | 테스트 격리, 명확한 에러 | lifespan 의존 |

## 결정

**FastAPI app.state 방식으로 전환**

```python
# connect 시 app.state에 바인딩
app.state.mongo_client = AsyncIOMotorClient(...)

# deps에서 request.app.state로 접근
def get_mongo_db(request: Request):
    return request.app.state.mongo_client[...]
```

- 미연결 시 HTTPException(503)으로 명확한 에러 반환

## 결과

- 테스트 환경에서 앱 인스턴스별 DB 격리 가능
- 503 에러로 클라이언트가 의미 있는 응답 수신