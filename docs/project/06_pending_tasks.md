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
✅ 비밀번호 리셋 요청 API 신설 (password_reset_requests)
   → DDL: password_reset_requests 테이블 추가 (01_ddl.sql)
   → POST /auth/password-reset-requests (인증 없음, email enumeration 방어)
     - 계정 존재 여부 무관 동일 응답, pending 중복 방지
   → GET /admin/users/password-reset-requests (status/page/limit 필터, display_name join)
   → PATCH /admin/users/password-reset-requests/{request_id} (completed 처리, 409 중복 방지)
   → 3계층 구조: interface → repo → service → api 순으로 확장
✅ POST /events/access 신설 + Device Control API relay 추가 (camera_id 기반 매핑)
   → DDL: camera_roi_mappings 테이블 추가 (17번, FK: site/zone/section)
   → 02_data.sql: fixed-camera-01 / roi-01 → zone-A 기본 매핑 시드
   → ZoneAccessEventRequest: event_type, camera_id, roi_id, timestamp
     (zone_id 제거 — camera_roi_mappings에서 서버 측 조회)
   → EventsRepository.find_camera_roi_mapping: camera_id+roi_id → zone_id/section_id/site_id
   → EventsService: 매핑 None → ValueError("camera_roi_mapping not found")
   → API 400 반환 시 {"success": false, "message": "camera_roi_mapping not found"}
   → Socket.io emit "zone_access": zone_id/section_id/roi_id/timestamp
   → device_control_api config DEVICE_ID → CAMERA_ID
   → relay payload: camera_id 전송, zone_id 제거
     exit → ZONE_EXIT, motion → ROI_ENTER (roi_id=section_id), enter → 생략
✅ 온프레미스 아키텍처 확정 및 통신 구조 설계 (ADR-026)
   → AI 서버 단일 창구 원칙: Device Control API만 통신
   → Device Control API 게이트웨이 역할 확정
     (ZONE_EXIT/ROI_ENTER relay → 클라우드 POST /events/access)
   → camera_id + roi_id → zone_id 매핑 구조 확정 (ADR-026)
   → camera_roi_mappings 테이블 신설 (01_ddl.sql)
   → POST /events/access 클라우드 백엔드 신설
   → /motion/event relay 로직 추가 (Device Control API)
✅ Jenkins 완전 복구 (볼륨 날아간 후 재설정)
   → GitLab credentials, Mattermost webhook 재등록
   → docker compose 환경 정상화
   → MySQL DDL 새 구조 반영
   → MYSQL_USER=root 환경변수 제거
✅ MQTT 브로커 인증 구현 완료
   → MQTT_USERNAME=s302, MQTT_PASSWORD=1 환경변수 추가 (config.py)
   → mqtt_publisher_real.py username_pw_set() 적용
✅ JetsonClientInterface stop(), move_z() 구현 완료
   → PlotterService.stop(): stop → home 한 세트 자동 실행
   → POST /stop, POST /move-z 엔드포인트 신설
   → XY 이동 전 move_z(-z) 복귀, 이후 move_z(+z) 재상승 삽입
   → MOVE_FRONT/BACK _ACTION_TO_DIR에서 제거 → move_z 액션으로 분리
✅ mqtt_api_v5.md 기준 Device Control API 코드 정합성 수정 완료
   → T_ID: task-{hex[:8]} → str(uuid.uuid4()) full uuid4 형식으로 수정
   → dist 음수 방지: max(0, int(next_action_mm or 0))
   → plotter/event, plotter/status 미구독 확인 (plotter/res 단일 구독)

✅ MQTT 액션 home → homing / set_home 분리 (임베디드 팀 합의, 2026-05-16)
   → homing: (0,0)으로 XY 물리 이동 / set_home: 현재 위치를 (0,0)으로 소프트 리셋
   → jetson_client_interface.py: set_home() 추상 메서드 추가
   → jetson_client_real.py: home() action "home" → "homing", set_home() 구현
   → jetson_client_mock.py: home() publish action "home" → "homing", set_home() 추가
   → plotter_service.py: "homed" → "homing_success" 필드명 변경

✅ z_home MQTT 액션 구현 (2026-05-16)
   → jetson_client_interface.py: z_home() 추상 메서드 추가
   → jetson_client_real.py: z_home() 구현 (MQTT action="z_home", param={})
   → jetson_client_mock.py: z_home() 구현

✅ stop → z_home → homing 시퀀스 구현 (mqtt_api.md §9-3 동기화, 2026-05-16)
   → plotter_service.py stop(): stop → z_home → homing 순서 보완
   → z_home 실패 시 log.error만 기록, homing은 반드시 실행
   → mock 시퀀스 검증: ['stop', 'z_home', 'homing'] ✅

✅ snap 직후 z_home 자동 호출 구현 (mqtt_api.md §9-9 동기화, 2026-05-16)
   → plotter_service.py shot_image(): snap 후 z_home 자동 호출
   → z_home 실패 시 log.error만 기록, JPEG 반환은 계속 진행
   → mock 시퀀스 검증: ['snap', 'z_home'] ✅

✅ get_position 응답 flat화 (2026-05-16)
   → jetson_client_real.py: data 래퍼 제거, p_x/p_y/bool 직접 접근
   → goto_xy/goto_sec/stop은 이미 직접 접근으로 정상이었음 (변경 없음)

✅ DCA HTTP API 명세서 신규 작성 dca_http_api.md (2026-05-16)
   → 전체 17개 엔드포인트 정의 (호출 주체·Request·Response 포함)
   → /stop 응답 homing_success 반영
   → /set-position MQTT 액션 매핑 표 추가 (HOME→homing, SECTION→goto_sec)
   → /analyze/overview read_success/item retry 전용 필드 명시
   → /event/access relay 실패 시 drop 정책 (fire-and-forget) 명시

✅ MQTT 통신 명세서 재편 mqtt_api.md / mqtt_z_spec.md (2026-05-16)
   → mqtt_api_v5.md + mqtt_z_api.md 두 문서를 역할 기준으로 분리
   → mqtt_api.md: DCA ↔ Jetson 인터페이스 명세 전담
   → mqtt_z_spec.md: Z축 운용 원리 상세 전담 (리미트 스위치, 정합 모델, 동시성, 펌웨어)

✅ goto_sec MQTT param.num 포맷 수정 (2026-05-16)
   → plotter_service.py: f"SECTION:{section_no}" → str(section_no)
   → mqtt_api.md §9-2: num 필드는 숫자 문자열 ("1", "2") — 이전 구현이 "SECTION:1" 전달하던 버그 해소

✅ MQTT 액션별 개별 타임아웃 분리 (2026-05-16, ADR-037)
   → jetson_client_real.py: 단일 _SNAP_MQTT_TIMEOUT(10s) → _ACTION_TIMEOUTS 딕셔너리로 교체
   → goto_sec/goto_xy: 60s (XY 이동 + Z 이동 합산 10s 초과 케이스 해소)
   → homing: 30s / snap: 10s / z_home·move_z: 5s / stop·set_home·get_position: 3s
   → mqtt_api.md §11-2 권장값 기반

✅ Redis decode_responses=True 수정 (2026-05-16)
   → queue_service.py: decode_responses=False → True
   → AI팀 연동 시 Redis에서 bytes(b"1") 반환 → int(b"1") TypeError 선제 방지
   → 수정 후 str("1") 반환 → int("1") = 1 정상 변환

✅ /set-position person_count 큐 게이팅 추가 (2026-05-16, ADR-037)
   → plotter.py post_set_position(): plotter_svc 직접 호출 → queue_svc.enqueue_or_execute() 경유
   → DB 조회(section 좌표)는 큐 밖 유지 (I/O, 물리 동작 없음)
   → plotter 이동(_do 클로저)만 큐 안으로 격리
   → /move와 동일한 패턴. person_count > 0 시 SSS /set-position 요청도 큐 대기 처리
   → 사람이 선반 앞에 있을 때 플로터 즉시 이동하던 안전 문제 해소

✅ /set-position SECTION success 판단 기준 명확화 (2026-05-16)
   → x_mm/y_mm/z_mm=None이어도 success = MQTT bool 단독 기준
   → HW팀 실측 전 null 좌표는 정상 케이스 (이동 자체는 section_no 기준으로 정상 수행)
   → plotter_service.py 주석으로 의도 명시

✅ DCA 내부 동작 설명서 신규 작성 (2026-05-16)
   → device_control_api/docs/queue_and_access_control.md 신규
   → 대상: DCA 신규 기여자 + AI팀 연동 담당자
   → 전체 큐 메커니즘·이벤트 흐름·엣지 케이스·Mock/Real 차이·AI팀 연동 체크리스트 포함
   → SSS HTTP 타임아웃 시 Future orphan 문제 FAQ에 명시 (기술 부채 기록)

✅ dca_http_api.md 업데이트 (2026-05-16)
   → §4-2: 단일 10s → 액션별 타임아웃 표 (goto_sec 60s 등)
   → §6-5 /set-position: 큐 게이팅 동작 명시
   → §7-2: /set-position 큐 포함, /stop·/move-z 미경유 근거 명시
   → §8 변경 이력 추가

✅ sections → zones JOIN 버그 수정 (2026-05-17)
   → scope_repo.py find_section_counts_by_zone(): sections.site_id 없음 → JOIN zones 추가
   → inventory_repo.py find_sections(), find_sections_by_zone(): 동일 수정

✅ analytics 5개 엔드포인트 응답 필드명 프론트 기준으로 정렬 (2026-05-16)
   → analytics_repo.py aggregation $project 단계 필드명 수정

✅ super_admin GET /scope/zones zone_ids 전체 반환 (2026-05-17)
   → super_admin: zone_ids = None 처리 → 전체 zones 반환

✅ python-multipart 누락 수정 (2026-05-17)
   → requirements.txt: python-multipart>=0.0.9 추가
   → UploadFile Form 파싱에 필요

✅ backend/.env.example 신규 작성 (2026-05-17)
   → 실제 값 없이 키 이름+설명만 포함한 템플릿
   → config.py의 모든 환경변수 키 커버

✅ infra/docs/infrastructure_guide.md 신규 작성 (2026-05-17)
   → 실제 EC2 구조 기반 퀵 레퍼런스
   → 호스트 파일 구조, 컨테이너 목록, Jenkins 배포 구조, .env 키 목록
   → MySQL/MongoDB 접속 절차, S3 정보, 주요 주의사항

✅ backend_milestone_response.md 작성 (2026-05-17)
   → frontend/docs/architecture/api_feedback/responses/ 신규
   → §2 fix 확인, §3.3 Scenario A 선택, scan_id 필드 존재 확인 회신

✅ onpremise/analysis/ SSS 로컬 구현 (2026-05-17)
   → GPU EC2 (52.78.20.134, ap-northeast-2, t3.medium) 독립 배포
   → pyzbar + OpenCV 기반 바코드 스캔 서버 구현
   → DCA SSS_BASE_URL=http://52.78.20.134:9000 연동 완료
   → ADR-038 (GPU EC2 독립 배포 결정)

✅ DCA→백엔드 스캔결과 전송 CRITICAL 버그 수정 (2026-05-17)
   → site_id 필드 누락 → payload에 포함
   → items 필드명 ADR-020/025 기준으로 통일
   → read_success 필드 추가

✅ scan-queue 수신 후 DCA 자체 스캔 루프 구현 (2026-05-17)
   → POST /scan-queue 수신 → DCA 내부 분석 루프 실행
   → GPU EC2 SSS (http://52.78.20.134:9000) 연동

✅ MySQL aura 유저 생성 구문 추가 (2026-05-17)
   → infra/mysql/init.sql: aura 유저 CREATE + GRANT 추가 (신규 배포 자동 생성)
   → Jenkinsfile: Setup MySQL User 스테이지 추가 (기존 배포 매 빌드 멱등 실행)
   → ADR-040 (이중 방어 방식 확정)

✅ MYSQL_URL ROOT_PASSWORD → MYSQL_PASSWORD 수정 (2026-05-17)
   → .env MYSQL_URL 연결 문자열 환경변수명 수정

✅ SSS_MODE enterprise/gpu 환경변수 전환 (2026-05-18)
   → config.py SSS_MODE: str = "gpu" 추가
   → real/analysis_server_real.py _SSS_MODE_URLS + resolve_sss_url()
   → core/deps.py resolve_sss_url() 호출로 URL 선택
   → .env.example SSS_MODE=gpu 추가

✅ AnalysisResponse 기업 SSS 응답 구조 반영 (2026-05-18)
   → AnalysisItem: slot_id(무시), visual_row/col_index, column_reason, label_bbox, barcode_bbox 추가
   → AnalysisResponse: 카운트 4개, 시각화 요약 4개 추가
   → section_id int|str 자동 변환 validator

✅ scan_queue/motion_service 버그 3개 수정 (2026-05-18)
   → MOVE_UP_SECTION/MOVE_RIGHT_SECTION _XY_ACTIONS 누락 추가
   → goto_sec/goto_xy 후 sleep 1s → 5s (이동 중 snap 방지)
   → pending/retry_items _store_item 저장 누락 수정
   → scan_queue snap 후 z_home 미호출 수정

✅ 재고 관리 로직 전면 재설계 — 스캔 절대값 기반 전환 (2026-05-18)
   → get_sku_by_barcode 추가 (barcode 컬럼 조회)
   → process_scan_result: SKU별 수량 집계 후 delta로 이벤트 발생
   → _reconcile_section: scan_qty vs before_qty → picking/replenishment
   → 미등록 barcode reason="unregistered_barcode" 구분
   → data.sql: sku_code 내부ID(SKU-001), barcode EAN-13 추가
   → .env.example: MQTT_PLOTTER_ID plotter-001, CAMERA_ID camera-001 정합

✅ 초기 스캔 안전화 + 미등록 바코드 임시 SKU 생성 + GS1-128 파싱 (2026-05-18)
   → sections.last_scanned_at DATETIME NULL 추가 (NULL=초기 스캔)
   → 초기 스캔: batches 초기화만, inventory_events 미생성
   → scan_sessions.is_initial_scan BOOLEAN 추가
   → skus.is_temp BOOLEAN DEFAULT FALSE 추가
   → 미등록 바코드: create_temp_sku (sku_id="tmp-{barcode}", INSERT IGNORE 멱등)
   → _extract_gtin(): GS1-128 AI(01) GTIN 14자리 추출
   → _extract_expiry(): AI(17) YYMMDD → YYYY-MM-DD, DD=00 월말일 변환
   → SSS expiry_date=null 시 바코드에서 자동 추출 (SSS 값 우선)

✅ DCA API 정리 (2026-05-18)
   → /move: direction +z/-z 추가, Z축 분기 (move_z 직접 호출, 큐 우회)
   → /move-z: [DEPRECATED] 표기, /move 사용 권장
   → /debug/action 신설 (HW팀 임베디드 디버깅 전용)
     지원 액션: goto_sec/goto_xy/snap/z_home/homing/stop/get_position/move_z/set_home
     알 수 없는 action → 400 반환
   → Swagger 태그 정리: motion/scan-queue → scan 통합, debug 태그 추가

✅ batch 유통기한별 단위 확정 + MongoDB 풍부 저장 (2026-05-18)
   → batch 단위: (section_id, sku_id, expiry_date) 확정 (ADR-044)
     같은 expiry_date → qty 합산 / 다른 expiry_date → 별도 batch
     입고 시점은 inventory_events로만 추적
     expiry_date=null 허용 (GS1-128 아닌 바코드 대응)
   → scan_qty_map: expiry_date 버킷 기반으로 재설계
   → _reconcile_section: expiry_date별 qty 교체/신규INSERT/qty=0 이력보존
   → delta=0이어도 expiry_date 분포 변화 시 replace_batches 실행
   → scan_items MongoDB 풍부 저장 (_store_item 확장):
     visual_row/col_index, row/col_index, center_x/y_ratio
     label_bbox, barcode_bbox, is_clipped_*, needs_retry
     ocr_text, column_reason, save_reason 추가
   → scan_sessions MongoDB 풍부 저장 (_handle_section_finish 확장):
     confirmed/pending/retry_total/skipped count
     visual_column_summary, visual_row_summary, frame_window 추가

✅ MongoDB → MySQL 동기화 Post-MVP 확정 (2026-05-18)
   → E2E 안정화 이후 붙이는 것으로 확정 (ADR-045)
   → changestream.py 현행 유지
   → MySQL scan_logs 테이블 신규 추가는 Post-MVP

✅ SSS local 모드 레거시 처리 (2026-05-18)
   → feature/sss-local-mode 브랜치 분리 + origin push
   → onpremise/analysis/README.md 레거시 내용 작성
   → SSS_MODE 환경변수 제거, SSS_BASE_URL 단일화 (기업 SSS)
   → scan_queue.py: DCA 자체 루프 제거, goto_sec 후 SSS 역호출 대기로 단순화
   → ADR-038 레거시 표기, ADR-039 enterprise 단일 전략으로 업데이트
✅ 플로우 검증 불일치 수정 (2026-05-18)
   → ScanItem.quantity: int = 1 추가 (BE models/internal.py)
   → DCA config.py ZONE_ID 환경변수 추가 (기본값 zone-A)
   → .env.example ZONE_ID=zone-A 추가
   → motion_service.py: zone_id 빈 문자열 시 settings.ZONE_ID fallback (overview/retry 양쪽)
✅ 시스템 아키텍처 + E2E 시퀀스 다이어그램 (2026-05-18, 2026-05-19 ADR-047 반영 갱신)
   → docs/diagrams/system_architecture.md: 전체 컴포넌트 관계도 (Mermaid flowchart)
     노드: DCA(:8001), Mosquitto-MQTT, Jetson+플로터, 기업SSS(:9000),
           클라우드백엔드(:8000), MongoDB/MySQL/Redis(BE 전용), 프론트대시보드
     ※ ADR-047로 DCA→MySQL/Redis 직접 화살표 제거, DCA→BE /internal/sections 추가
   → docs/diagrams/scan_e2e_sequence.md: DCA 주도 루프 기준 E2E 시퀀스 (Mermaid sequenceDiagram)
     참여자 6개: AI/DCA/Jetson/SSS/BE/FE, `loop next_action ≠ SECTION_FINISH` 블록
   → docs/diagrams/README.md: Mermaid 뷰어 안내
   → docs/plan/README.md: 작업 지시 파일 워크플로우 안내
✅ z_home 후 asyncio.sleep(2.0) 추가 (2026-05-18)
   → plotter_service.py shot_image(): z_home 호출 직후 sleep(2.0) 추가
   → Z축 안정화 대기 (ADR-036: 이동 후 2초 안정화 정책 일관 적용)
```

## 진행 중
```
```

## 미결 사항
```

✅ MotionService 리팩토링 (ADR-029) — 1차
   → motion_service.py: _run_scan 루프, _handle_retry, MAX_ITERATIONS, _wait_then_scan, SectionState 제거
     유지: AnalysisServerInterface, scan_repo, site_config, section_service 의존성
     유지: _process_overview_items, _store_item, _handle_section_finish, _send_scan_result
     신규: handle_event (PLOTTER_ENTER/ZONE_EXIT 인원 캐시 갱신)
     추가: MOVE_RIGHT_SECTION, MOVE_UP_SECTION (_ACTION_TO_DIR, TODO 주석 포함)
   → queue_service.py: 신규. Redis person_count 캐시 + plotter_id별 asyncio.Queue
     enqueue_or_execute(plotter_id, action_fn: Callable) — callable 기반 범용 등록
     drain_queue(plotter_id) — ZONE_EXIT 시 대기 큐 순차 실행
     Mock 모드: in-memory fallback
   → api/v1/motion.py: POST /motion/event → POST /event/access 변경
     AccessEvent 모델 (PLOTTER_ENTER/PLOTTER_EXIT, plotter_id, current_person_count)
     ZONE_EXIT 하위 호환 수용
   → api/v1/plotter.py: /set-position, /stop, /move-z 기존 유지
   → core/deps.py: QueueService 빌드/주입 추가. MotionService 생성자 단순화
   → core/config.py: REDIS_HOST, REDIS_PORT 추가
   → docker-compose.yml: device_control depends_on redis 추가

✅ MotionService 리팩토링 (ADR-029) — 2차 (/shot-image 복구 + /analyze 신설)
   → api/v1/plotter.py: POST /shot-image
     ShotImageRequest 제거, JPEG 반환 복구
     queue_service 경유 + plotter_service.shot_image() 호출로 정리
   → motion_service.py:
     execute_shot 제거
     execute_analyze_overview 신설 — 이미지 + 컨텍스트 → SSS forward → SECTION_FINISH 처리
     execute_analyze_retry 신설 — 이미지 + 컨텍스트 → SSS forward → 아이템 저장 → SECTION_FINISH 처리
   → api/v1/analyze.py (신규):
     POST /analyze/overview — multipart(image + Form 필드) → execute_analyze_overview → SSS 응답 JSON 반환
     POST /analyze/retry — 동일 구조 → execute_analyze_retry → SSS 응답 JSON 반환
   → router.py: analyze.router include 추가

✅ embedded 팀 연동 — goto_sec Real 모드 완료 (임베디드 Phase 3-B, 2026-05-16)
   → Device Control API ↔ Jetson MQTT 실제 연결 테스트 완료
     - MQTT plotter/cmd 발행 → Jetson 수신 확인 완료
     - Jetson plotter/res 응답 → Device Control API 수신 확인 완료
   → goto_sec Real 모드 연동 완료 + 현재 미세 조율 진행 중
   → Real 모드 전환 테스트 (DEVICE_MOCK_MODE=false) 완료

⬜ AI팀 — settings-sync + PLOTTER_ENTER/EXIT 실제 연동 테스트 (외부 블로커)
   → AI 서버 /event/access 연동 테스트 대기 중

⬜ SSS — /analyze/overview 응답 분석 로직 미연동 확인 (외부 블로커, 2026-05-16)
   → detected_item_count: 0, items: [] 반환 중 (API 정상 응답이나 실제 분석 결과 미반환)
   → 멘토님 문의 중

⬜ zone_access_events access_confirmed / dwell_time_sec 필드 불일치 해소
   → analytics_repo.aggregate_zone_access()가 access_confirmed, dwell_time_sec 집계 중
   → EventsService는 두 필드를 저장하지 않아 GET /analytics/zone-access 결과 항상 0/null
   → 해결 방안 (협의 필요):
     A. EventsService에 access_confirmed=False, dwell_time_sec=None 기본값 저장
     B. ZONE_EXIT 이벤트 수신 시 대응 ROI_ENTER 도큐먼트 찾아 dwell_time_sec 계산 후 업데이트
     C. 해당 집계 기능 MVP 범위 제외 처리

✅ camera_roi_mappings 서버 DB 반영 완료 (2026-05-15)
   → MySQL 볼륨 재초기화로 현행 DDL 적용
   → camera_id VARCHAR(50), plotter_id NOT NULL, zone_id NULL, roi_id/roi_coords 제거
   → UNIQUE KEY (camera_id, plotter_id) 확인
   → 시드 데이터: camera-001 / plotter-001 → zone-A (ADR-032 명명 규칙 준수)
   → POST /events/access 200 응답 확인 (MongoDB 저장 + Socket.io emit 정상)
   ⚠️ MySQL 볼륨 재초기화 시 MongoDB Replica Set 깨짐 → rs.initiate() 수동 필요

✅ AI 서버 settings-sync + /event/access 연동 구현 (2026-05-15)
   → api/settings_sync.py: sync(), resolve_plotter_id(ray casting), now_utc_iso()
   → api/event_client.py: post_event_access()
   → main.py: 기동 시 settings_sync() 1회 + watch_calibration() 데몬 스레드
   → pipeline.py: ENTER/EXIT 시 plotter_id 판별 + 이벤트 전송
   → .env 추가: SETTINGS_SYNC_URL, DEVICE_CONTROL_URL, CAMERA_ID, SITE_ID,
     CALIBRATION_PATH, DEFAULT_PLOTTER_ID

⬜ Mosquitto + Device Control API 온프레미스 노트북 이전 (운영 환경)
   → 현재 EC2 임시 배포 상태
   → 노트북 배포 시 .env 변경 필요
     DEVICE_CONTROL_URL=http://localhost:8001
     BACKEND_URL=https://k14s302.p.ssafy.io/api/v1
     MQTT_BROKER_HOST=localhost

✅ snap 이미지 전송 방식 확정 및 구현
   → HTTP multipart POST /internal/snap 방식으로 확정 (ADR-027)
   → JetsonClientReal.shot_image(): MQTT snap 명령 → plotter/res 수신 → HTTP 이미지 수신
   → POST /internal/snap 엔드포인트 신설 (app/api/v1/internal.py)
   → MQTT 응답 타임아웃: 10초, HTTP 이미지 수신 타임아웃: 30초
   → depth 이미지 미사용 확정 (RGB JPEG만 사용)

⬜ Depth Anything V2 Metric Indoor 실측 테스트 (Post-MVP 블로커)
   → 카메라 거리 20~30cm 근거리 환경에서 정확도 검증
   → 허용 오차: SKU depth_mm의 50% 이내
   → 성공 시: depth 기반 수량 계산 도입
     (InternalService: section_total_quantity = 전면 감지 수 × depth_rows)
   → 실패 시: 한 층 진열 정책 영구 확정

❌ skus 테이블 depth_mm 컬럼 추가
   → ADR-025로 폐기.

⬜ 보충 시 OCR expiry 페이로드 합의
   → SlotResult.expiry_date 필드 포함 여부 기업 분석 서버와 협의 필요

✅ S3 이미지/영상 저장 설계 및 구현 (2026-05-17)
   → S3 버킷: aura-s302-media-storage (ap-northeast-2)
   → app/services/s3_service.py 신규: upload_image(), generate_presigned_url()
   → POST /internal/scan/{scan_id}/image — AI 서버 캡처 이미지 수신 → S3 업로드 → image_assets insert
   → GET /inventory/events/{event_id}/snapshots — image_assets 조회 → presigned URL 반환 (1시간)
   → S3 key 형식: scan-images/{scan_id}/{uuid}.{ext}
   → image_assets.s3_url에 key(경로)만 저장, presigned URL은 요청 시 생성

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

✅ common_ground.md + 04_api_endpoints.md 최신화 (2026-05-14)
   → common_ground.md §4: section_code S-1, camera-001, plotter-001, section_name 행 추가
     plotter_id/roi_id/section_id/section_code 주의사항 갱신 (ADR-032/034)
   → common_ground.md §5: /set-position → /scan-queue
   → common_ground.md §6: AI 서버 /scan-queue, 기업 분석 서버 /analyze/overview 추가
   → common_ground.md §7: ai_api_spec /scan-queue 반영
   → 04_api_endpoints.md: PLOTTER_ENTER|PLOTTER_EXIT 확정, DCA 섹션 호출 주체별 재정렬
     settings-sync MongoDB calibrations 저장 명시

✅ 문서 최신화 전체 완료 (2026-05-14)
   → common_ground.md: ADR-029~035 전면 반영
     §4 식별자: section_code S-1, camera-001, plotter-001, section_name 행 추가
     §4 주의사항: ADR-032 명명 규칙, plotter_pixel_mappings→section_mappings
     §5 통신 흐름: /set-position → /scan-queue
     §6 담당 범위: AI 서버 /scan-queue, 기업 analysis server /analyze/overview 추가
   → 04_api_endpoints.md: 전체 엔드포인트 목록 현행화
     PLOTTER_ENTER|PLOTTER_EXIT 명시, ZONE_EXIT DCA 내부 전용 명시
     DCA 섹션: AI 서버 전용 / 기업 analysis server 전용 그룹 재정렬
   → ai_api_spec_final.md: 한자 제거 (분석→analysis server)
   → 08_enterprise_integration_spec.md:
     section_id string→int 전환
     /set-position 기업 analysis server 전용 명시
     NEXT_AREA 미구현 주석 추가

⬜ 프론트 API 요청서 합의 결과 §5 업데이트
   → backend_inventory_request.md
   → backend_alerts_request.md
   → backend_account_request.md

❌ sections 테이블 image_roi 컬럼 추가 — Deprecated
   → image_roi_x1/y1/x2/y2: Section 드래그 UI MVP 제외로 Deprecated
   → x_mm, y_mm, z_mm, camera_id는 P0-2(S14P31S302-558)에서 유지

✅ Section 관리 CRUD API + DDL 구현 완료 (S14P31S302-558)
   → section_id: integer auto increment PK
   → section_no: 임베디드 goto_sec.num 매핑용
   → section_name: 표시용
   → image_roi 컬럼 미포함 (Deprecated)

✅ Section Scan Server(SSS) outbound 페이로드 확정 및 AnalysisServerReal 구현
   → SSS Base URL: http://paymentinapp.iptime.org:9000 (인증 없음)
   → POST /analyze/overview: scan_id, section_id, frame_id, image 필수
   → POST /analyze/retry: scan_id, section_id, target_item_id, retry_count, image 필수
   → AnalysisServerReal 구현 완료 (app/real/analysis_server_real.py)
   → scan_id: MD5 변환 제거, 문자열 그대로 전달
   → ANALYSIS_MOCK_MODE 환경변수로 Mock/Real 분기

⬜ 분석 서버 응답 save_status 분기 구현 (기업 문서 v2 기준)
   → 현재: read_success 기반 단순 저장 (모든 items 저장)
   → 기업 문서: confirmed/pending/retry/skipped 분기
     - confirmed_items: DB 확정 저장
     - pending_items: 저장 보류
     - retry_items: retry queue 등록
     - skipped_items: 무시
   → AnalysisItem 모델에 save_status 필드 추가 필요
   → _store_item()에서 save_status 기반 분기 처리 필요
   → 기업 측 save_status 필드명·값 확정 후 진행 (현재 Mock 기준 운영)

⬜ MOVE_RIGHT_SECTION / MOVE_UP_SECTION next_action 매핑 (SSS 확인 필요)
   → _ACTION_TO_DIR에 TODO 주석으로 플레이스홀더 추가됨
   → SSS 실제 action 명칭·동작 확정 후 매핑

⬜ SECTION_FINISH 집계 기준 (save_status 분기 완료 후)
   → save_status 구현 완료 시 confirmed_items 기준으로 집계 변경 필요

✅ 분석 서버 호출 주체 확정 (ADR-029)
   → 스캔 루프 주체: 기업 분석 서버
   → AI 서버: 고정 카메라로 사람 유무 판단 → current_person_count 지속 공급 (스캔 루프 불개입)
   → SSAFY: analyze_overview()로 이미지 올려주면 기업 서버가 응답만 반환
   → retry 트리거: 기업 분석 서버 자체 주도
   → Device Control API: 기업 요청 큐 보관, 인원 캐시 0 되면 순차 실행
   → MotionService 리팩토링 필요 (Claude Code 작업 대상, 아래 별도 항목)

✅ next_action 전체 처리 로직 구현
   → SECTION_FINISH / RETRY / NEXT_AREA / MOVE_* 명시적 분기
   → MAX_ITERATIONS=20 초과 시 강제 SECTION_FINISH
   → MotionService._run_scan 전면 교체

✅ 분석 서버 응답 페이로드 정합 (Mock 기반)
   → AnalysisServerInterface: analyze_overview / analyze_retry 분리
   → AnalysisResponse / AnalysisItem Pydantic 모델 신규 (app/models/analysis.py)
   → 기업 측 최종 필드명 확정 전: Mock 기준 운영

❌ shot-image 이미지 본문 전송 방식 확정 (snap depth 관련 부분)
   → depth 이미지 전송 불필요. RGB 이미지만 사용.
   → 파일명만 / URL / base64 / S3 중 결정은 RGB 이미지 전달 방식으로 범위 축소 (미결 유지)

✅ goto_sec Real 모드 연동 완료 (임베디드 Phase 3-B, 2026-05-16)
   → 임베디드 구현 완료 + DCA Real 모드 연동 테스트 완료
   → 현재 실제 연동 + 미세 조율 진행 중

✅ SKU 매핑 로직 구현 (Mock 기반)
   → SiteConfigInterface / SiteConfigMock (app/mock/site_config_mock.py)
   → barcode → sku_id 매핑, 실패 시 UNKNOWN (sku_identified=False)
   → read_success / sku_identified 분리 관리
   → skus 테이블 barcode 컬럼 DDL 추가 (01_ddl.sql)
   → Real 모드: SiteConfigReal (HTTP → backend /internal/sku-lookup) 교체 예정

✅ scan_sessions / inventory_snapshots 집계 로직 구현
   → ScanRepositoryMemory (app/repositories/scan_repo_memory.py)
   → SECTION_FINISH 시 identified/unknown 집계 → finish_scan_session
   → inventory_snapshots: SKU별 수량 스냅샷 → save_inventory_snapshots
   → 최종 결과 backend POST /api/v1/internal/scan/result 전송

✅ POST /internal/ai/settings-sync 엔드포인트 구현 (ADR-034)
   → calibration body 수신 → MongoDB calibrations upsert + MySQL camera_roi_mappings upsert
   → 응답: timezone, delay_sec, section_mappings: [{section_code, section_id, section_no}]

✅ common_ground.md 플로터 용어 통일 (2026-05-14)
   → §1 한 줄 요약: "선반 접근" → "플로터 접근"
   → §3 장비 구조: 플로터 결합 Unit 정의로 교체
   → §4 식별자 체계: section_id int + section_code 추가, plotter_id/roi_id 주의사항 갱신
   → §8 용어 통일: 선반(Shelf) 행 삭제, 플로터 행 통합 + UI 표시 전용 경고 추가
   → §5 통신 흐름: "선반 접근 확정" → "플로터 영역 진입 감지"

✅ 데이터 정합성 Phase 1 — DDL 확정 (2026-05-14)
   → 1-1: sections — section_code VARCHAR(20) UNIQUE + is_active BOOLEAN 추가
   → 1-2: camera_roi_mappings — roi_id/roi_coords/pixel 컬럼 제거, plotter_id 추가 (ADR-034 B안)
   → 1-3: 02_data.sql 샘플 데이터 갱신

✅ 데이터 정합성 Phase 2 — section_id str→int 전 레이어 통일 (CRITICAL C1/C5)
   → Pydantic 모델 5개 파일
   → API(alerts.py, inventory.py), Services, Repositories, Interfaces 전 계층
   → MongoDB 필터 int 기준, FastAPI path/query param int 파싱 확인

✅ 데이터 정합성 Phase 3 — DCA scan_id 타입 수정 (CRITICAL C4)
   → motion_service.py _send_scan_result: scan_id → int(scan_id)

✅ 데이터 정합성 Phase 4 — settings-sync 엔드포인트 구현 (ADR-034 B안)
   → calibration body 수신, MongoDB calibrations upsert
   → 응답: section_mappings (plotter_pixel_mappings 제거)

✅ 데이터 정합성 Phase 5 — Events 계층 roi_id → plotter_id 전면 교체
   → repo/service/model/api 전 계층 반영

✅ 데이터 정합성 Phase 6-3 (W7) — uom/warehouse_id/location_label
   → 코드 변경 불필요 확인 (기존 매핑으로 커버)

✅ 데이터 정합성 Phase 6-1 (W10) — refill-requests 필드 수정
   → 프론트 방식으로 통일: sku_ids → items: [{sku_id, requested_qty}]
   → models/inventory.py: RefillRequestCreateItem 신규, 요청 모델 교체
   → api/v1/inventory.py: items 기반으로 전달
   → inventory_service.py: qty_by_sku 딕셔너리로 requested_qty 저장
   → inventory_service_interface.py: 시그니처 동기화
   → DDL: requested_qty INT NOT NULL 이미 존재 확인

✅ 데이터 정합성 Phase 6-2 (W8) — 03_db_schema.md alerts.status 정정
   → status 허용값: pending | in_process | completed | cancelled
   → section_id: "sec-A1" → 1 (INT 타입 정정)
   → severity, title 필드 예시 추가

✅ 데이터 정합성 Phase 7-1 — event_type 확정 (ADR-033)
   → PLOTTER_ENTER | PLOTTER_EXIT 확정
   → ZONE_EXIT: DCA 내부 relay 변환 전용 (폴백 유지)
   → result.md 반영 완료

✅ result.md 최신화 + audit 폴더 정리 (2026-05-15)
   → CRITICAL 5개 전부 해소 상태 전환
   → WARNING 9개 해소, W5(NEXT_AREA) 외부 대기 유지
   → INFO I2(02_backend_structure.md) 미반영 유지
   → docs/audit/result.md → docs/result.md 이동
   → docs/audit/ 폴더 전체 삭제 (step1~step7 중간 산출물 제거)

✅ 02_backend_structure.md 최신화 (2026-05-15)
   → 백엔드: events.py 추가, 서비스 인터페이스 11개, 레포 인터페이스 9개
     Python 파일 약 80개, 엔드포인트 62개, AuthService.logout 구현 완료
   → DCA 전면 재작성:
     motion.py: /motion/event → /event/access + 클라우드 relay 명시
     analyze.py 신규: /analyze/overview, /analyze/retry (SSS forward)
     scan_queue.py 신규: /scan-queue (ADR-031)
     plotter.py: /set-position 스키마 명시 (position_type, section_id:int, section_no:int)
     queue_service.py 신규: Redis person_count 캐시 + asyncio.Queue
     motion_service.py: _run_scan 루프 제거 및 기업 analysis server 스캔 루프 주체 명시
     models/ 폴더 신규, core/config.py Redis 설정 추가
     클라우드 internal 엔드포인트 3개 상세 표 추가

✅ 데이터 정합성 Phase 7-2 (W1) — /set-position 엔드포인트 분리 (ADR-031)
   → /scan-queue 신규 (AI 서버 전용, 기존 /set-position 로직 이관)
   → /set-position 스키마 변경 (SSS 전용, position_type/section_id/section_no)
   → router.py scan_queue 라우터 include 완료

✅ 데이터 정합성 Phase 7-3 (W3/W4) — 누락 파라미터 추가
   → W3: /analyze/retry — overview_z_mm: Optional[float] = Form(None) 추가
   → W4: /analyze/overview + /analyze/retry — calibration_id: Optional[str] = Form(None) 추가
   → motion_service.py execute_analyze_overview/retry 파라미터 전달로 변경
   → HW팀 실측값 공유 전까지 None으로 전달

✅ 기업 문서 반영 — retry 이동 로직 + Z축 정책 문서 수정 (2026-05-15)
   → mqtt_api_v5.md: next_action↔goto_xy 방향 매핑, MOVE_FRONT/BACK Z축 정책,
     retry 흐름 교체 (bbox 동적 이동량, 2초 안정화), MOVE_RIGHT/UP_SECTION MVP 미사용
   → 08_enterprise_integration_spec.md: next_action 표 구체화, target_item_id 통일
   → 07_decisions.md: ADR-036 추가 (retry 이동 로직 + Z축 정책 확정)
   → 03_db_schema.md: target_slot_id 없음 확인 (수정 불필요)

✅ ADR-033~035 코드베이스 기반 추가 + B안 전체 구현 완료 (2026-05-14)
   → ADR-033: event_type 확정 (PLOTTER_EXIT 추가, ZONE_ENTER 제거)
     PLOTTER_EXIT → ZONE_EXIT 변환 relay 명문화
   → ADR-034: calibration 연동 B안 완전 구현
     01_ddl.sql: camera_roi_mappings pixel_x1/y1/x2/y2 컬럼 제거
     02_data.sql: INSERT pixel 값 제거
     internal.py: POST /internal/ai/settings-sync 전면 재작성
       calibration body 수신 → MongoDB calibrations upsert
       응답: timezone, delay_sec, section_mappings
   → ADR-035: refill-requests items 구조 확정 완료
   → W3/W4: analyze.py calibration_id + overview_z_mm 추가 완료
     motion_service.py 서비스 레이어 pass-through 완료

✅ HW팀 실측값 수신 및 ADR-036 반영 (2026-05-15)
   → px/mm: X=4.062, Y=4.026
   → 이동 범위: X 0~425mm, Y 0~610mm
   → 카메라 해상도: 1280x720, 시야: 가로≈315mm, 세로≈179mm
   → 안정화: 2.0초, 복귀 정밀도 평균 0.58mm
   → Z축: overview=30mm, close-up=0mm, 최대 80mm
   → adr_036_retry_motion_z_policy.md 신규 생성
   → 07_decisions.md ADR-036 수치 업데이트

⬜ calibration_id HW팀 실측값 수신 (HW팀 의존)
   → DCA /analyze/overview, /analyze/retry: Optional[str] = None 구현 완료
   → HW팀 실측값 공유 시 환경변수 또는 settings-sync로 주입

✅ retry 흐름 상태 관리 구현
   → _handle_retry: MAX_RETRY=3, target_item_id 기준 scan_items upsert
   → retry 성공 시 즉시 return, 실패 시 UNKNOWN 확정
   → retry 후 set_position(section_id)으로 overview 위치 복귀

⬜ SSS 응답 JSON 구조 확인 및 AnalysisResponse 모델 정합
   → 현재 swagger: 응답이 "string" 타입으로만 표시
   → 실제 응답 JSON 구조 SSS팀에 예시 요청 필요
   → view_row_index / view_col_index 응답 필드 용도 확인
     (깊이 1 기준 행렬 위치로 수량 파악 예상)
   → AnalysisResponse / AnalysisItem 모델 정합 후 save_status 분기 연계

⬜ Jira 티켓 생성 — SSS Real 연동 후 이동 명령 통합
   → AnalysisServerReal + JetsonClientReal 통합 E2E 테스트
   → goto_sec Real 모드 연동 (임베디드 Phase 3-B 완료 후)
   → 전체 스캔 파이프라인 Real 모드 동작 확인

⬜ AI 서버 ↔ Device Control API 파이프라인 연결
   → /motion/event 엔드포인트 event_type 업데이트 필요
     현재: 'enter', 'exit', 'motion_detected'
     목표: 'PLOTTER_ENTER', 'ZONE_EXIT' (ADR-027 기준)
   → AI 팀과 연동 테스트 필요

⬜ 용어 통일 (코드 + 문서)
   → event_type 값 통일 (enter/exit/motion_detected → PLOTTER_ENTER/ZONE_EXIT)
   → Section Scan Server 용어 통일

✅ snap HTTP 선착 race condition 해소 (2026-05-15)
   → _image_buffer 딕셔너리 추가: HTTP가 MQTT보다 먼저 도착 시 임시 보관
   → shot_image(): MQTT 응답 후 버퍼 히트 시 즉시 반환, 미스 시 Future 대기
   → internal.py: unknown image_name 드롭 → _image_buffer 저장으로 변경
   → ADR-022 순서 보장 여부 무관하게 양방향 타이밍 모두 정상 동작

✅ 04_api_endpoints.md 업데이트 (2026-05-14)
   → PLOTTER_ENTER|PLOTTER_EXIT 확정, DCA 섹션 호출 주체별 재정렬
   → settings-sync MongoDB calibrations 저장 명시
   → Section CRUD, /stop, /move-z 추가 반영 완료

⬜ [SSS] 기업 분석 서버 연동 테스트 (외부 블로커)
   → 기업 측 label 양식 수령 후 제품에 부착 필요
   → SSS_BASE_URL=http://paymentinapp.iptime.org:9000 고정 (SSS_MODE 제거됨)
   → detected_item_count > 0 확인 필요


⬜ DDL 변경사항 DB 직접 반영 필요 (2026-05-18)
   → sections.last_scanned_at DATETIME NULL
   → skus.is_temp BOOLEAN DEFAULT FALSE
   → scan_sessions.is_initial_scan BOOLEAN DEFAULT FALSE (MongoDB 스키마 변경)
   → MySQL 직접 ALTER 또는 재배포 필요

⬜ E2E 테스트 — SSS next_action 분기 실제 플로터 이동 검증 (2026-05-18)
   → MOVE_UP_SECTION 140mm 실제 이동 후 재촬영 확인 필요
   → confirmed_items DB 저장 확인
   → batches expiry_date별 집계 확인
   → Socket.io → 프론트 대시보드 갱신 확인

⬜ overview E2E 테스트 (2026-05-19 예정)
   → POST /scan-queue 수동 트리거
   → goto_sec MQTT → SSS /shot-image → SSS /analyze/overview → SECTION_FINISH 흐름 확인
   → MongoDB scan_items, batches expiry_date별 집계 데이터 검증
   → inventory_events INSERT → Change Stream → Socket.io → 프론트 대시보드 갱신 확인
   → 선행 조건: 기업 SSS DCA URL 전달 완료

⬜ retry E2E 테스트 (DCA URL 전달 후)
   → SSS /analyze/retry 역호출 구조 확인
   → MOVE_* 분기 실제 플로터 이동 확인
   → pending_items → retry → confirmed 전환 흐름 확인

⬜ [테스트] 전체 E2E 테스트 (label 부착 후)
   → AI 영상 → DCA → Jetson → SSS → 백엔드 → 프론트 대시보드 갱신
   → 기업 SSS 연동 상태에서 진행 (기업 label 수령 선행 필요)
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
   → z_mm = NULL이면 move_z 스킵 (현재 안전 처리)
   → 실측 후 sections API (PUT /sections/{section_id})로 업데이트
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

## DCA 로직 분석 결과 (2026-05-15)
```
✅ 3번 shot-image race condition 해소
   → _image_buffer 버퍼 히트 방식으로 수정 완료

✅ 1번 stop → home 안전 보장
   → try/finally로 home 실행 보장
   → stop 성공/실패 무관하게 home 항상 실행
   → home 실패 시 MqttTimeoutError 전파 (SSS 500 수신 → 재시도/알림)
   → 시나리오별 응답:
     stop 성공 + z_home + homing 성공 → {"success": true, "stopped": true, "homing_success": true}
     stop 실패 + z_home + homing 성공 → {"success": false, "stopped": false, "homing_success": true}
     homing 실패(어떤 경우든) → MqttTimeoutError 전파
     z_home 실패 → log.error 기록 후 homing 계속 실행

✅ 2-a drain 중 PLOTTER_ENTER 재진입 처리
   → 각 아이템 실행 전 person_count 재확인
   → count > 0 이면 꺼낸 아이템 queue.put으로 복원 후 break
   → 다음 PLOTTER_EXIT 수신 시 자동 재개 (순서 한 칸 밀림 허용)
   → Future 영구 대기 방지, SSS HTTP 호출 최종 응답 보장

✅ 2-d TOCTOU 경쟁 조건 해소
   → put 완료 후 person_count 재확인
   → 재확인 시 0이면 drain_queue() 즉시 호출 → fut resolved → 즉시 반환
   → await drain_queue() 직접 호출 (fire-and-forget 아님, 오류 전파 보장)

✅ 기업 문서 반영 — 이동 로직 + Z축 정책 (2026-05-15)
   → MOVE_FRONT/BACK: _handle_z_action으로 Z축 처리 (clamp Z≥0)
     MOVE_FRONT: dist = min(next_action_mm, z), 방향 -z
     MOVE_BACK: dist = next_action_mm, 방향 +z
   → 이동 후 안정화 2초 대기 (asyncio.sleep(2.0))
   → MOVE_RIGHT_SECTION/UP_SECTION: MVP 미사용 주석으로 변경
   → target_slot_id: 코드 전체 이미 target_item_id로 통일 확인
```

## 배포 이전 예정 (온프레미스)
```
⬜ device_control + mosquitto → 온프레미스 노트북 이전
   → 현재 EC2 임시 배포 상태
   → 이전 시 .env 변경 필요:
     MQTT_BROKER_HOST=localhost
     BACKEND_URL=https://k14s302.p.ssafy.io/api/v1

⬜ ai/ (모션감지 서버) → 온프레미스 이전
   → AI팀 담당 (우리 수정 범위 아님)
   → 이전 시 DEVICE_CONTROL_URL, BACKEND_URL 변경 필요
   → 현재 EC2 임시 배포 상태로 표기만 유지

✅ analysis 서버 → GPU EC2 배포 완료 (2026-05-17)
   → onpremise/analysis/ 독립 배포 완료 (52.78.20.134:9000)
   → DCA SSS_BASE_URL=http://52.78.20.134:9000 연동 완료
   → 운영 시 온프레미스 이전 검토 필요 (ADR-039)
```

## 블로커 현황 (2026-05-17)

### 해소된 블로커
```
✅ AI팀 PLOTTER_ENTER/EXIT 연동 → 실제 동작 확인
✅ MySQL aura 유저 인증 실패 → init SQL + Jenkins 이중 방어로 해결 (ADR-040)
✅ DCA→백엔드 스캔결과 전송 실패 → site_id, items 필드명 수정
```

### 현재 블로커
```
⬜ 기업 SSS에 DCA URL 전달 (2026-05-19 예정)
   → DCA Swagger: http://k14s302.p.ssafy.io:8001/docs
   → 역호출 대상 엔드포인트: /shot-image, /move, /stop, /set-position,
     /analyze/overview, /analyze/retry
   → 전달 후 SSS 역호출 동작 확인 → overview E2E 테스트 진행
```

## 기술 부채
```
✅ ScanRepository: InternalService에서 분리 완료
✅ AnalysisServerReal 구현 완료
   → SSS URL: http://paymentinapp.iptime.org:9000 (인증 없음)
   → ANALYSIS_MOCK_MODE=false 설정으로 Real 전환 가능
✅ AuthService logout Redis blacklist 구현 완료
✅ /internal/* 네트워크 신뢰 가정으로 무인증 유지 (의도적 미구현)

⬜ session.commit()이 service 레이어에 있음
   → Post-MVP: UoW 패턴 검토

⬜ models/inventory.py에 dashboard 모델 포함
   → Post-MVP: models/dashboard.py 분리 권장

⬜ /internal/* 무인증
   → Post-MVP: API key/mTLS 도입 검토

⬜ SSS 응답 JSON 구조 최종 확인 필요
   → 현재 swagger "string" 타입으로만 표시
   → AnalysisResponse 모델 정합 후 save_status 분기 연계

⬜ 큐 대기 중 SSS HTTP 연결 끊김 시 Future orphan 처리 미구현 (2026-05-16 식별)
   → SSS 타임아웃으로 연결 끊기면 Future resolve되지 않은 채 큐에 잔존
   → 이후 drain 시 action_fn은 실행되나 SSS에 응답 전달 불가
   → 현재는 SSS 측 충분한 타임아웃 설정으로 회피 중
   → Post-MVP: drain 전 fut.cancelled() 확인 또는 asyncio.wait_for() 래핑 검토

⬜ MongoDB → MySQL scan_logs 동기화 (Post-MVP)
   → Change Stream → MySQL scan_logs 테이블 동기화
   → changestream.py 핸들러 추가
   → MySQL scan_logs 테이블 신규 설계 필요
   → E2E 안정화 이후 진행
```