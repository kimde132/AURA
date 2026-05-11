# 06. 남은 작업 및 미결 사항

## 완료된 작업
```
✅ 인프라 구성 (MongoDB Replica Set, MySQL, Redis, 모니터링)
✅ Backend API 3계층 구조 (53개 엔드포인트)
✅ Repository/Service 인터페이스 (ABC)
✅ Socket.io + Change Stream 실시간 Push
✅ 알림 스케줄러 (유통기한/재고)
✅ JWT 인증 (HTTPBearer)
✅ 다국어 지원 (Accept-Language, sku_name_en)
✅ Frontend API 피드백 반영 (dashboard 재설계, /scope/zones)
✅ ADR 문서 (001-017)
✅ API 설계 원칙 문서
✅ MongoDB 인덱스 (9개 컬렉션)
✅ FEFO 위반 감지 로직
   → 스캔 완료 시 section 단위 before/after 비교
   → batch_1 depleted + 잔존 감지 시 위반 판정
   → alerts insert → Socket.io emit (Change Stream 경유)
✅ InternalService 완성
   → Depth delta → 배치 수량 갱신 → inventory_events 생성
✅ AuthService logout Redis blacklist
   → JWT jti 기반 블랙리스트, get_current_user에서 매 요청 검증
✅ DTO 계층 보강
   → models/internal.py 신규 (ScanResultRequest, ScanResultResponse, FefoViolation 등)
   → InventoryEvent에 BatchAffected, batches_affected 추가
✅ 저신뢰도 슬롯 처리 정책 ADR 문서화
   → ADR-017: confidence 80% 미만 scan_logs 기록 후 스킵
   → pendingReview 미사용 확정
✅ 납품용 문서 구조 개편 및 최신화
   → docs/ 한글 문서 → 영문명 재편 (00~05)
   → 구버전 문서 22개 삭제, task_log.md 통합
✅ Git/Jira 컨벤션 설정
   → GIT_CONVENTION.md, TEAM_ONBOARDING.md 신규
   → .gitlab/merge_request_templates/Default.md
   → Jira 운영 규칙 추가 (티켓 기준, 상태 관리, 스프린트)
✅ Jira 티켓 상태 최신화
   → 완료 처리: 302, 306, 288, 432, 335 등
   → 진행 중 변경: 314, 318, 322, 328
```

## 진행 중
```
🟡 Device Control API (온프레미스)
   → 설계 확정 (ADR-016)
   → 엔드포인트 5개: /motion/event, /move, /set-position, /get-position, /shot-image
   → 딜레이 정책 ADR-014 기준 내부 비즈니스 로직으로 구현
   → Mock 레이어 (MQTT/Jetson/분석서버 인터페이스 추상화)
   → 운영: 온프레미스, 개발: EC2 임시 배포
   → 골격 구현 완료 (Mock 모드 동작 확인)
   → Real 구현은 HW 연결 시점에 진행 예정

🟡 프론트엔드 API 정합 작업 (FE 요청서 3개 기반)
   → 488 [BE] Auth / Account Profile API 보강
      - 489 GET /auth/me 신설
   → 490 [BE] Inventory SKU 도메인 API 보강
      - 491 GET /inventory/stock 파라미터 추가
      - 492 GET /inventory/stock 응답 schema 보강
      - 493 GET /inventory/stock/{sku_id} 단건 조회 신설
   → 494 [BE] Alerts 도메인 API 보강
      - 495 GET /alerts 파라미터 추가
      - 496 GET /alerts 응답 schema 보강
        + severity/title 필드 누락 버그 수정 포함
```

## 미결 사항
```
⬜ depth_mm → after_qty 환산식 보정
   → 현재 round(depth_mm / sku.depth_mm) 단순화
   → slots.z_axis_baseline_mm 기반 정확한 계산은 HW 실측 후 보정 필요

⬜ 보충 시 OCR expiry 페이로드 합의
   → SlotResult.expiry_date 필드 포함 여부 기업 분석 서버와 협의 필요

⬜ S3 이미지/영상 저장 설계
   → 미확정 (ADR-016 결정 6), 추후 추가 가능
   → 위반 증거/AI 학습용 보관 워크플로 명확해진 시점에 도입

⬜ Prometheus /metrics 엔드포인트
   → /metrics 404 상태, Pushgateway 연동 미구현
   → 보안 아키텍처 결정 후 진행

⬜ Grafana 대시보드 초기 설정
   → 데이터 쌓이면 구성

⬜ GET /inventory/stock/{sku_id}/trend 신설
   → 일자별 잔량 시계열 집계, inventory_events 기반
   → Jira 티켓 미생성 (후순위)

⬜ POST /refill-requests 신설
   → DB 스키마 설계 필요, Phase 4 후반
   → Jira 티켓 미생성 (후순위)

⬜ 프론트 API 요청서 합의 결과 §5 업데이트
   → backend_inventory_request.md
   → backend_alerts_request.md
   → backend_account_request.md
```

## HW팀 의존 미결 사항
```
✅ 스캔 딜레이 정책 — 확정 (ADR-014)
   → Section 단위 타이머, 기본 5초, 재진입 시 HOME 복귀
   → Device Control API 구현 시 적용 예정

✅ 회복 알림 정책 — 현행 유지
   → 발송 없음 (ADR-012 정책 따름)
```

## 프론트엔드 연동 필요 사항
```
⬜ Socket.io 연동 (docs/socket_io_guide.md 참조)
⬜ i18n.js alert_type → 라벨 매핑
   expiry_warning: "유통기한 주의"
   expiry_critical: "유통기한 위험"
   expired: "유통기한 만료"
   stock_watch: "재고 관찰"
   stock_warning: "재고 주의"
   stock_critical: "재고 위험"
   out_of_stock: "재고 소진"
   stock_overstock: "재고 초과"
   fefo_violation: "FEFO 위반"

⬜ 02_data.sql DB 변경사항 MySQL 직접 반영 완료
   (alert_settings 재고 6단계, warning_days/critical_days)
```

## 기술 부채
```
ScanRepository: InternalService에서 분리 완료
session.commit()이 service 레이어에 있음
  → 향후 UoW 패턴 검토
/internal/* 무인증
  → 향후 API key/mTLS 도입 필요
models/inventory.py에 dashboard 모델 포함
  → models/dashboard.py 분리 권장
alerts 컬렉션 severity/title 필드 누락
  → alert_jobs.py + internal_service.py insert 시 미저장
  → 496 작업에서 함께 수정 예정
```
