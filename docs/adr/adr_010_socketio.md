# ADR-010: 실시간 통신 — WebSocket vs Socket.io

- **상태**: 확정
- **날짜**: 2026-05-07

## 배경

재고 변동, 알림 발생 시 Web Dashboard에 실시간 Push가 필요하다.
MongoDB Change Stream이 이벤트 소스이며, 연결된 클라이언트에게 즉시 전달해야 한다.

## 요구사항

```
- 재고 변동 시 대시보드 실시간 갱신
- 알림 발생 시 알림 센터 실시간 Push
- site_id / zone_id 기준 구독 분리
- 네트워크 불안정 환경에서 자동 재연결
```

## 선택지 비교

| 항목 | WebSocket (순수) | Socket.io |
|---|---|---|
| 표준 | RFC 6455 표준 | Socket.io 프로토콜 (WebSocket 기반) |
| 재연결 | 직접 구현 | 자동 |
| Room/Namespace | 직접 구현 | 기본 제공 |
| 연결 끊김 감지 | 직접 구현 | 자동 |
| Fallback | 없음 | polling으로 자동 전환 |
| 프론트 라이브러리 | 브라우저 기본 지원 | socket.io-client 필수 |
| 백엔드 라이브러리 | websockets | python-socketio |
| 오버헤드 | 없음 | 소량 |
| 구현 복잡도 | 높음 | 낮음 |

## 결정

**Socket.io 채택 (python-socketio + socket.io-client)**

```
이유
  1. Room 기능 필수
     → site_id / zone_id 기준 구독 분리
     → 다른 사이트 이벤트가 섞이면 안 됨
     → WebSocket으로 직접 구현 시 코드 복잡도 급증

  2. 자동 재연결
     → 병원 현장 환경 → 네트워크 불안정 가능
     → 클라이언트 재연결 로직 직접 구현 불필요

  3. 개발 속도
     → WebSocket으로 Room, 재연결, 브로드캐스트 직접 구현 시
     → Socket.io 대비 코드량 3배 이상

  4. 이미 검증된 조합
     → FastAPI + python-socketio + socket.io-client
     → 레퍼런스 풍부
```

## 구현 구조

```
MongoDB Change Stream
  → inventory_events insert → room: site_{site_id} emit
  → batches update          → room: site_{site_id} emit
  → alerts insert           → room: site_{site_id} emit

프론트엔드
  → socket.join(site_{site_id})
  → on("inventory_update") → 대시보드 갱신
  → on("alert")            → 알림 센터 Push
```

## 결과

- `python-socketio[asyncio]==5.11.4` requirements.txt 추가
- `socket.io-client` frontend package.json 추가
- `/socket.io/` nginx 경로 이미 설정되어 있음 (기존 구성)