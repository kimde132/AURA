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
✅ ADR 문서 (001-016)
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
```

## 진행 중
```
🟡 Device Control API (온프레미스)
   → 설계 확정 (ADR-016)
   → 엔드포인트 5개: /motion/event, /move, /set-position, /get-position, /shot-image
   → 딜레이 정책 ADR-014 기준 내부 비즈니스 로직으로 구현
   → Mock 레이어 (MQTT/Jetson/분석서버 인터페이스 추상화)
   → 운영: 온프레미스, 개발: EC2 임시 배포
```

## 남은 백엔드 작업
```
⬜ Prometheus 메트릭 엔드포인트
   → /metrics 404 상태
   → Pushgateway 연동 미구현

⬜ Grafana 대시보드 초기 설정
   → 데이터 쌓이면 구성
```

## 미결 사항
```
⬜ depth_mm → after_qty 환산식 보정
   → 현재 round(depth_mm / sku.depth_mm) 단순화
   → slots.z_axis_baseline_mm 기반 정확한 계산은 HW 실측 후 보정 필요

⬜ 보충 시 OCR expiry 페이로드 합의
   → SlotResult.expiry_date 필드 포함 여부 분석 서버 측과 협의 필요

⬜ confidence 80% 미만 슬롯 처리 정책 (pendingReview 대체)
   → scan_logs 기록 후 다음 스캔에서 자연스럽게 덮어씌워지는 방식으로 확정
   → ADR 문서화 필요 (현재 결정사항만 구현됨, ADR 미작성)

⬜ S3 이미지/영상 저장 설계
   → 미확정 (ADR-016 결정 6), 추후 추가 가능
   → 위반 증거/AI 학습용 보관 워크플로 명확해진 시점에 도입

⬜ 기업 분석 서버 페이로드 합의
   → SlotResult.expiry_date 포함 여부
   → slot_depth 구조 최종 확인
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
```
