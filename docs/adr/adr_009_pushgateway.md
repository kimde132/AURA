# ADR-010: Prometheus Pushgateway 도입

- **상태**: 확정
- **날짜**: 2026-05-06

## 배경

On-Premise 장비(Motion Inference PC, Device Control API)의 메트릭을 AWS EC2의 Prometheus로 수집해야 했다.

## 문제

```
일반적인 Prometheus Pull 방식
  → Prometheus가 타겟 서버에 직접 접근
  → On-Premise → AWS 방향은 방화벽/NAT 문제
  → EC2에서 On-Premise 사설 IP 직접 접근 불가
```

## 결정

**Pushgateway 도입 — On-Premise에서 Push**

```
On-Premise → POST metrics → Pushgateway (EC2 9091)
Prometheus → GET /metrics → Pushgateway (내부 통신)
```

- EC2 보안 그룹에서 9091 포트를 On-Premise IP로만 허용
- Nginx 단일 진입점 원칙 예외 (메트릭 Push는 비즈니스 로직 아님)

## 결과

- On-Premise 포트 노출 없이 메트릭 수집 가능
- Grafana에서 통합 모니터링