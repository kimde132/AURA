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
✅ ADR 문서 (001-020)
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
✅ users display_name 컬럼 추가
   → 01_ddl.sql + 02_data.sql (admin=관리자) + admin_repo SELECT 갱신
✅ GET /auth/me 신설 (S14P31S302-489)
   → user (user_id/name/email/role) + access_scope (site_id/zone_ids)
   → display_name fallback (display_name → username)
✅ GET /inventory/stock 파라미터 추가 (S14P31S302-491)
   → search (sku_id/display_name 부분일치), status (csv)
   → sort_by (capacity_rate/current_qty/display_name), order (asc/desc)
✅ GET /inventory/stock 응답 보강 (S14P31S302-492)
   → sku_name → display_name, capacity → standard_qty (rename)
   → stock_status 6단계, capacity_rate float 추가
   → section_id / section_name / zone_name denormalize
✅ GET /inventory/stock/{sku_id} 단건 조회 신설 (S14P31S302-493)
   → StockItem + category / supplier / uom / warehouse_id / location_label
   → 다중 슬롯 SKU 시 qty 합산, 첫 슬롯 위치 사용
✅ GET /alerts 파라미터 추가 (S14P31S302-495)
   → sku_id / section_id / zone_id (target.* 필드 매칭)
✅ GET /alerts 응답 보강 (S14P31S302-496)
   → status 4단계 (pending/in_process/completed/cancelled)
   → severity / title insert 시점 저장 (alert_jobs / internal_service)
   → target denormalize: display_name / zone_name / section_name
   → pending_count / in_process_count / critical_count 응답에 추가
   → 마이그레이션 스크립트 infra/mongodb/migrate_alerts_status.js
✅ alerts 컬렉션 severity/title 필드 누락 버그 수정
   → 496 작업에서 함께 해소 (모델 정의-실제 도큐먼트 정합)
✅ slot_id 제거 및 section_id 리팩토링 (S14P31S302-522)
   → slots 테이블 제거, section이 재고 관리 최소 단위
   → batches/inventory_events/scan_logs slot_id → section_id
   → capacity_settings.slot_id → section_id
   → Redis stock_status 키 slot_id → section_id
   → item_id 도입 (기업 분석 서버 감지 항목 임시 ID, target_slot_id → target_item_id)
   → ADR-020
✅ Jenkinsfile 프론트엔드 빌드 단계 추가
   → node:20-alpine 컨테이너 빌드, dist/ 결과물만 복사, VITE 환경변수 주입
✅ 재고 적재 정책 확정 (2026-05-11)
   1. 같은 섹션에 최대 3개 SKU
   2. 한 parcel에 label/barcode 1개
   3. 열이 비뚤어지지 않게 적재
✅ Device Control API MQTT Real 연동 구현
   → MqttPublisherReal: plotter/res 구독 + on_message 콜백 구현
   → JetsonClientReal 신규: T_ID 생성, Future 등록, paho 스레드 → asyncio 루프 브리지
   → 확정 액션 6개 MQTT 발행/수신: home, stop, get_position, goto_xy, goto_sec, snap
   → MQTT_PLOTTER_ID, MQTT_RESPONSE_TIMEOUT 환경변수 추가 (config.py, .env.example)
   → TimeoutError → HTTP 504 핸들러 (main.py)
   → Mock 모드 유지 (DEVICE_MOCK_MODE=true)
✅ GET /inventory/zones/{zone_id}/sections 신설
   → Section 카드 그리드용 (section_name, total_qty, standard_qty, capacity_rate, stock_status, sku_count)
✅ GET /inventory/zones/{zone_id}/sections/{section_id} 신설
   → 사이드 패널용 (skus[], open_alert_count from MongoDB alerts)
✅ /scope/zones 응답 보강
   → section_count 실제값 (sections 테이블 GROUP BY zone_id)
   → low_stock_section_count 신규 필드 (section 단위 worst status < normal)
   → below_baseline_count → below_standard_sku_count rename
✅ GET /inventory/events section_id query 추가
   → _build_event_filter, find_inventory_events, count_inventory_events 모두 반영
✅ GET /admin/users 응답에 zone_permissions[] 추가
   → find_zone_permissions_by_user_ids (IN 쿼리, 2회 총 쿼리로 N+1 해소)
   → display_name 필드도 SELECT에 추가
✅ POST /admin/users/{user_id}/reset-password 신설
   → secrets.token_urlsafe(8) 임시 비번 생성, bcrypt hash 후 users.password_hash 업데이트
   → is_first_login = True 재설정, 응답에 평문 1회 반환
```

## 진행 중
```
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

✅ GET /inventory/stock/{sku_id}/trend 신설
   → 일자별 잔량 시계열 집계, inventory_events 기반
   → period=7d|30d, gap fill (carry-forward), qty ≥ 0 보장

✅ POST /refill-requests + GET /refill-requests 신설
   → refill_requests 테이블 추가 (01_ddl.sql), overstock 422 검증
   → sku_ids 배열 → row 분리 저장, status csv 필터, lang display_name

⬜ 프론트 API 요청서 합의 결과 §5 업데이트
   → backend_inventory_request.md
   → backend_alerts_request.md
   → backend_account_request.md

⬜ sections 테이블 좌표 컬럼 추가 (S14P31S302-440 연계)
   → x_mm, y_mm, z_mm (section 시작 좌표)
   → image_roi_x1, y1, x2, y2 (드래그 ROI)
   → camera_id
   → other_api_spec.md §8, §14-1 기준

⬜ Section 관리 API 구현
   → POST /sections
   → GET /sections
   → GET /sections/{section_id}
   → PUT /sections/{section_id}
   → DELETE /sections/{section_id}
   → other_api_spec.md §9 기준 (SSAFY 측 백엔드 구현 대상)

⬜ 기업 분석 서버 outbound 페이로드 정합 및 구현
   → POST /analyze/overview 전달 정보 확정
     (scan_id, section_id, frame_id, image + 좌표/camera_id/calibration_id)
   → POST /analyze/retry 전달 정보 확정
     (scan_id, section_id, target_item_id, retry_count, image)
   → 기업 측 확인 필요: 실제 API URL, 인증 방식 (API Key 등)
   → AnalysisServerReal 구현 (현재 Mock만 존재)
   → other_api_spec.md §10 기준

⬜ next_action 전체 처리 로직 구현
   → 현재: next_action 있으면 move 반복 (단순)
   → 필요: SECTION_FINISH, NEXT_AREA, RETRY,
     MOVE_FRONT/BACK/LEFT/RIGHT/UP/DOWN 명시적 처리
   → other_api_spec.md §12 기준
   → MotionService._run_scan 수정 필요

⬜ 분석 서버 응답 페이로드 정합
   → frame_id, target_item_id, retry_target_ids 등 추가 필드 처리
   → AnalysisServerInterface.analyze() 시그니처 확장 필요
   → other_api_spec.md §11 기준
   → 기업 측 최종 응답 필드명 확정 후 진행
     (item_id vs slot_id 용어 통일 포함)

⬜ shot-image 이미지 본문 전송 방식 확정
   → 현재 snap MQTT 응답에서 파일명 수신 후 b"" 반환 (임시)
   → 파일명만 / URL / base64 / S3 중 결정 필요
   → 확정 후 real/jetson_client_real.py shot_image() 교체 필요

⬜ goto_sec Real 모드 연동 (임베디드 Phase 3-B 구현 대기)
   → 임베디드 측 goto_sec 미구현 상태
   → Real 모드에서 set_position() 호출 시 타임아웃 발생 예상
   → 임베디드 Phase 3-B 완료 후 연동 테스트 필요

⬜ SKU 매핑 로직 구현 (08_enterprise_integration_spec.md §3)
   → 분석 서버 응답의 barcode/ocr_text → skus 테이블 조회 → SKU 확정
   → 매핑 우선순위: barcode 우선, 실패 시 ocr_text 보조 매핑
   → barcode/OCR 판독 성공했으나 마스터 매칭 실패 시 UNKNOWN 처리
   → read_success(판독 성공) / sku_identified(SKU 매핑 성공) 분리 관리
   → InternalService barcode 기반 SKU 조회 로직과 정합 확인 필요

⬜ scan_sessions / inventory_snapshots 집계 로직 구현 (08_enterprise_integration_spec.md §14, §21)
   → SECTION_FINISH 수신 시 scan_items 집계
   → section_total_quantity = identified_quantity + unknown_quantity
   → SKU별 quantity, unknown_quantity 계산 및 검산
   → inventory_snapshots 생성 (scan 완료 시점 스냅샷)
   → 이전 snapshot 대비 SKU별 증가/감소량 계산
   → scan_sessions 요약값 저장 (detected_item_count, read_success_count, read_fail_count)

⬜ calibration_id 관리 방식 결정 및 구현 (08_enterprise_integration_spec.md §20)
   → 장비/카메라 보정값 저장 구조 결정 (DB 테이블 vs 정적 JSON 파일)
   → sections 테이블 camera_id 연계
   → 분석 서버 호출 시 calibration_id 함께 전달
   → HW팀 실측값 공유 후 진행 가능

⬜ retry 흐름 상태 관리 구현 (08_enterprise_integration_spec.md §17)
   → overview_position 저장 (retry 후 복귀 기준점)
   → retry_count 추적 (항목별 재촬영 횟수)
   → FRONT 이동 거리 및 BACK/set-position 복귀 방식 결정
   → retry 결과를 target_item_id 기준으로 기존 scan_items에 반영
   → 계속 실패 시 UNKNOWN으로 확정 처리
   → next_action 처리 로직(MotionService._run_scan)과 함께 구현
```

## HW팀 의존 미결 사항
```
✅ 스캔 딜레이 정책 — 확정 (ADR-014)
   → Section 단위 타이머, 기본 5초, 재진입 시 HOME 복귀
   → Device Control API 구현 시 적용 예정

✅ 회복 알림 정책 — 현행 유지
   → 발송 없음 (ADR-012 정책 따름)

⬜ sections 테이블 장비 좌표 실측
   → x_mm, y_mm, z_mm 실제 값은 HW팀 장비 세팅 후 측정
   → calibration_id 관리 방식 HW팀 협의 필요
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
AnalysisServerMock → Real 전환
  → 현재 next_action=None 더미 반환
  → 기업 분석 서버 URL/인증 확정 후 AnalysisServerReal 구현
```
