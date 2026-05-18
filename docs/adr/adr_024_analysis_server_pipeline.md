# ADR-024: 분석 서버 응답 처리 파이프라인 설계

## 날짜
2026-05-12

## 상태
확정. ADR-029(스캔 루프 SSS 주도), ADR-039(enterprise SSS URL)로 일부 변경됨.

## 배경
기업 분석 서버와의 연동 파이프라인 구현이 필요했으나
실제 API URL 및 인증 방식이 미확정 상태.
Mock 기반으로 전체 파이프라인 로직을 먼저 완성하고
Real 전환 시 최소한의 교체만 필요하도록 설계.

## 결정

### 인터페이스 설계
- `analyze()` 단일 메서드 → `analyze_overview` / `analyze_retry` 분리
  (overview와 retry는 요청/응답 구조가 달라 단일 메서드로 표현 불가)
- `SiteConfigInterface.lookup_sku_by_barcode`: SKU 매핑 책임 분리

### SKU 매핑
- 기업 문서의 `sku` 필드명 → 우리 시스템 `sku_id`로 통일
- `barcode` → `skus.barcode` 컬럼 조회 우선
- 매핑 실패 또는 `read_success=False` → UNKNOWN 처리
- `read_success`(판독 성공) / `sku_identified`(SKU 매핑 성공) 분리 관리

### next_action 처리 (ADR-029 반영)

> DCA 자체 스캔 루프 제거됨(ADR-029). next_action 분기는 DCA가 아닌 SSS가 주도.
> DCA는 SSS 요청을 수신/처리하고 SECTION_FINISH 시에만 결과를 클라우드로 전송.

- `SECTION_FINISH`: 집계 → `scan/result` 클라우드 전송 (DCA 담당, 유지)
- ~~`RETRY`: `retry_target_ids` 순서대로 처리 → `set_position` 복귀 → 재촬영~~
  (ADR-029: SSS가 /analyze/retry 직접 호출로 주도)
- ~~`MOVE_*`: `next_action_mm` 기준 이동 → 재촬영~~
  (ADR-029: SSS가 /move 직접 호출로 주도. DCA는 요청 수신 후 Jetson 실행만)
- `NEXT_AREA`: `MOVE_RIGHT`와 동일 처리 (`+x` 방향) — SSS 미확인, 대기 중
- 방향 매핑: RIGHT=+x, LEFT=-x, UP=+y, DOWN=-y (ADR-036 확정)
- FRONT/BACK(z축): `+z`/`-z` 매핑, ADR-036으로 확정됨

### 안전장치
- ~~`MAX_ITERATIONS=20`: 무한루프 방지, 초과 시 강제 종료 + 에러 로그~~
  (ADR-029: DCA 스캔 루프 제거로 불필요. SSS 측 루프 안전장치는 SSS 책임)
- ~~`MAX_RETRY=3`: retry 상한, 초과 시 UNKNOWN 확정~~
  (ADR-029: SSS가 retry 횟수 결정. DCA는 retry_count를 파라미터로만 수신)

### 저장소
- `ScanRepositoryMemory`: Mock 단계 in-memory 구현
- Real 전환 시 `ScanRepositoryMongo`로 교체 (interface 동일)

## 이유
- overview/retry 분리: 요청 파라미터(frame_id vs target_item_id/retry_count)가 달라
  단일 메서드로 표현 시 시그니처가 불명확해짐
- Mock 우선: 파이프라인 로직을 Real API 없이 Swagger로 검증 가능
- in-memory 저장소: Real DB 없이 전체 흐름 테스트 가능
- SKU 매핑을 SiteConfig 책임으로 분리:
  기업 서버가 sku를 null로 반환할 수 있고, 매핑 로직이 변경될 때 서비스 코드 수정 불필요

## 미결 / 해소 현황
- ~~`AnalysisServerReal`: 기업 측 API URL/인증 방식 확정 후 구현~~ ✅ ADR-039 구현 완료
- `ScanRepositoryMongo`: 현재 `scan_repo_memory.py`(in-memory) 사용 중. Post-MVP 전환 예정 (ADR-045)
- ~~FRONT/BACK(z축) 이동 지원 여부: 임베디드 측 확인 필요~~ ✅ ADR-036 확정 (MOVE_FRONT/BACK 지원)
- ~~`skus.barcode` 서버 DB 반영~~ ✅ DDL 반영 완료

## 영향 범위
- onpremise/embedded/device_control_api/app/models/analysis.py
- onpremise/embedded/device_control_api/app/services/interfaces/analysis_server_interface.py
- onpremise/embedded/device_control_api/app/services/interfaces/site_config_interface.py
- onpremise/embedded/device_control_api/app/mock/analysis_server_mock.py
- onpremise/embedded/device_control_api/app/mock/site_config_mock.py
- onpremise/embedded/device_control_api/app/repositories/interfaces/scan_repo_interface.py
- onpremise/embedded/device_control_api/app/repositories/scan_repo_memory.py
- onpremise/embedded/device_control_api/app/services/motion_service.py
- infra/mysql/init/01_ddl.sql (skus.barcode 컬럼 추가)
