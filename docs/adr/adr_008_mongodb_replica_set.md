# ADR-008: MongoDB Replica Set 구성

- **상태**: 확정
- **날짜**: 2026-05-06

## 배경

MongoDB를 단일 노드로 운영하면 Change Stream을 사용할 수 없다.

## 문제

```
Change Stream 요구사항
  → 재고 변동 시 대시보드 실시간 Push
  → alerts 발생 시 알림 센터 실시간 Push
  → MongoDB Change Stream은 Replica Set 필수
```

## 결정

**EC2 단일 노드 Replica Set 구성 (rs0)**

```yaml
command: mongod --replSet rs0 --bind_ip_all --keyFile /etc/mongodb/keyfile
```

- 인증 활성화 상태에서 keyFile 필수
- 단일 노드지만 Replica Set으로 Change Stream 활성화

## 결과

- rs.status() → PRIMARY 확인
- Change Stream 활성화
- Socket.io 실시간 Push 구현 가능