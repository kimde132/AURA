# Architecture Decision Records (ADR)

> 프로젝트 주요 의사결정 기록
> 최신화: 2026-05-15
> 형식: 결정 배경 → 선택지 → 결정 → 결과

| # | 제목 | 상태 | 날짜 |
|---|---|---|---|
| ADR-001 | 백엔드 아키텍처: 헥사고날 → 3계층 전환 | 확정 | 2026-05-06 |
| ADR-002 | Repository/Service 인터페이스 추가 | 확정 | 2026-05-06 |
| ADR-003 | DB 연결 전역 변수 → app.state 방식 전환 | 확정 | 2026-05-06 |
| ADR-004 | JWT 인증 방식: OAuth2PasswordBearer → HTTPBearer | 확정 | 2026-05-06 |
| ADR-005 | 대시보드 API 비동기 분리 (/dashboard/*) | 확정 | 2026-05-06 |
| ADR-006 | API 버전 관리 (/api/v1) 유지 | 확정 | 2026-05-06 |
| ADR-007 | 공통 코드 테이블 미사용 | 확정 | 2026-05-06 |
| ADR-008 | MongoDB Replica Set 구성 | 확정 | 2026-05-06 |
| ADR-009 | Prometheus Pushgateway 도입 | 확정 | 2026-05-06 |
| ADR-010 | Socket.io 도입 | 확정 | 2026-05-06 |
| ADR-011 | API 설계 결정 (meta 거부, is_stock_low 거부, 언어 A안) | 확정 | 2026-05-06 |
| ADR-012 | 알림 스케줄러 정책 | 확정 | 2026-05-06 |
| ADR-013 | FEFO 위반 감지 정책 | 확정 | 2026-05-06 |
| ADR-014 | Device Control API 딜레이 정책 | 확정 | 2026-05-06 |
| ADR-015 | 플로터-Section N:M 매핑 | 확정 | 2026-05-06 |
| ADR-016 | Device Control API 설계 | 확정 | 2026-05-06 |
| ADR-017 | 저신뢰도 슬롯 처리 정책 | 확정 | 2026-05-06 |
| ADR-018 | Inventory API 명명 및 응답 정책 | 확정 | 2026-05-06 |
| ADR-019 | Alerts status 4단계 및 필드 정책 | 확정 | 2026-05-06 |
| ADR-020 | slot 개념 제거 및 section 단위 재고 관리 | 확정 | 2026-05-06 |
| ADR-021 | Section Capacity/Status 집계 정책 | 확정 | 2026-05-06 |
| ADR-022 | MQTT Real 연동 구조 | 확정 | 2026-05-13 |
| ADR-023 | Frontend 빌드 구조 전환 | 확정 | 2026-05-13 |
| ADR-024 | 분석 서버 응답 처리 파이프라인 | 확정 | 2026-05-13 |
| ADR-025 | 선반 진열 정책 및 재고 계산 방식 확정 | 확정 | 2026-05-13 |
| ADR-026 | 온프레미스 통신 아키텍처 확정 | 확정 | 2026-05-13 |
| ADR-027 | AI 서버 ↔ Device Control API 연동 구조 확정 | 확정 | 2026-05-13 |
| ADR-028 | Section ID 정수형 PK + section_name 분리 | 확정 | 2026-05-14 |
| ADR-029 | 스캔 루프 주체 및 역할 확정 | 확정 | 2026-05-14 |
| ADR-030 | Section 식별자 체계 확정 | 확정 | 2026-05-14 |
| ADR-031 | /set-position 엔드포인트 분리 (/scan-queue 신설) | 확정 | 2026-05-14 |
| ADR-032 | 식별자 명명 규칙 확정 | 확정 | 2026-05-14 |
| ADR-033 | event_type 집합 재정의 및 relay 전략 확정 | 확정 | 2026-05-14 |
| ADR-034 | calibration 연동 구조 확정 (B안) | 확정 | 2026-05-14 |
| ADR-035 | refill-requests 복수 SKU 개별 수량 지정 | 확정 | 2026-05-15 |
| ADR-036 | 분석 서버 retry 이동 로직 + Z축 정책 확정 | 확정 | 2026-05-15 |
