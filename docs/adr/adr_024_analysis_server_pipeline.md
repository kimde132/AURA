# ADR-024: 분석 서버 응답 처리 파이프라인 설계

## 날짜
2026-05-12

## 상태
확정 (Mock) / Real 전환 대기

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

### next_action 처리
- `SECTION_FINISH`: 집계 → `inventory_snapshots` → `scan/result` 전송
- `RETRY`: `retry_target_ids` 순서대로 처리 → `set_position` 복귀 → 재촬영
- `MOVE_*`: `next_action_mm` 기준 이동 → 재촬영
- `NEXT_AREA`: `MOVE_RIGHT`와 동일 처리 (`+x` 방향)
- 방향 매핑: RIGHT=+x, LEFT=-x, UP=+y, DOWN=-y
- FRONT/BACK(z축): `+z`/`-z` 매핑, 임베디드 지원 여부 확인 전까지 skip 대상

### 안전장치
- `MAX_ITERATIONS=20`: 무한루프 방지, 초과 시 강제 종료 + 에러 로그
- `MAX_RETRY=3`: retry 상한, 초과 시 UNKNOWN 확정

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

## 미결
- `AnalysisServerReal`: 기업 측 API URL/인증 방식 확정 후 구현
- `ScanRepositoryMongo`: Real 전환 시 영속 저장소로 교체
- FRONT/BACK(z축) 이동 지원 여부: 임베디드 측 확인 필요
- `skus.barcode` 서버 DB 반영: `ALTER TABLE skus ADD COLUMN barcode VARCHAR(100) NULL` 수동 실행 필요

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
