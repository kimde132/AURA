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
✅ ADR 문서 (001-013)
✅ API 설계 원칙 문서
✅ MongoDB 인덱스 (9개 컬렉션)
```

## 남은 백엔드 작업
```
⬜ FEFO 위반 감지 로직
   → 스캔 완료 시 열 단위 유통기한 순서 검증
   → 위반 감지 → alerts insert → Socket.io emit

⬜ Device Control API (embedded/)
   → HW 팀 담당 (Jetson 제외, API 코드는 BE 담당)
   → 플로터 제어, 촬영/분석 파이프라인 API

⬜ InternalService 완성
   → Depth Map → 수량 delta → batches 갱신
   → inventory_events 자동 생성

⬜ AuthService logout Redis blacklist
   → JWT 무효화 미구현

⬜ Prometheus 메트릭 엔드포인트
   → /metrics 404 상태
   → Pushgateway 연동 미구현

⬜ Grafana 대시보드 초기 설정
   → 데이터 쌓이면 구성
```

## HW팀 의존 미결 사항
```
⬜ 스캔 딜레이 정책
   → 피킹 후 이탈 감지 → 재진입 시 스캔 취소
   → 딜레이 몇 초 후 확정 처리

⬜ 회복 알림 정책
   → 재고 회복 시 알림 여부 미확정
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
