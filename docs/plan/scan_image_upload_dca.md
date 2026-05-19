# 스캔 이미지 S3 업로드 흐름 협의안 (DCA 직접 업로드)

> 작성일: 2026-05-19 (최초) · 2026-05-19 (보강: SSS 컨트랙트·식별자 통일·C2 호출 위치)
> 상태: 협의 중 (코드 변경 전, 합의 후 ADR 승격 예정)
> 관련 ADR: ADR-027, ADR-029, ADR-031, ADR-047 (DCA → BE REST 의존)
> 관련 plan: [`sss_contract_alignment.md`](sss_contract_alignment.md), [`scan_queue_retry_branch_alignment.md`](scan_queue_retry_branch_alignment.md)

## 1. 배경

### 의도
- 플로터(Jetson)가 촬영한 사진을 S3에 저장한다.
- `scan_id`/`section_id`/`frame_id`와 함께 메타데이터를 MySQL `image_assets`에 저장해 "어떤 스캔의 어떤 섹션에서 몇 번째 사진인지" 추적한다.
- 한 스캔에서 여러 컷이 발생한다 — overview 초기 1장 + SSS `next_action`(MOVE_FRONT/BACK/LEFT/RIGHT/UP/DOWN/NEXT_AREA, RETRY 포함)이 트리거하는 모든 **재촬영(re-snap)**.

### 전제 (다른 plan에서 확정/협의)
- SSS와의 컨트랙트는 [`../api/sss/external_api.md`](../api/sss/external_api.md)에 정리되어 있다.
- SSS의 모든 `next_action`은 본질적으로 카메라 이동(또는 close-up) 명령이며 그 후 재촬영을 동반한다 — 새 `image_data`가 생긴다.
- `next_action == "RETRY"` 분기는 코드(`scan_queue.py:201-224`)에서 현재 snap 없이 같은 이미지로 처리되지만, 이는 의도와 다른 상태로 [`scan_queue_retry_branch_alignment.md`](scan_queue_retry_branch_alignment.md)에서 별도 보강한다. **본 plan은 의도된 동작(=모든 SSS 호출에 새 이미지 동반)을 전제로 한다.**

### 현재 상태
- BE 측 수신 인프라는 준비됨: `POST /api/v1/internal/scan/{scan_id}/image` + S3 PUT + `image_assets` INSERT (`backend/app/api/v1/internal.py:82-117`).
- 하지만 **호출자가 없다.** DCA·AI 어느 쪽에서도 이 엔드포인트를 호출하지 않는다.
- DCA는 `_scan_section` 안에서 `image_data = await jetson.shot_image()`로 사진을 보유하지만 SSS forward에만 사용 (`scan_queue.py:108, 150, 182`).

## 2. 결정 사항

### 2-1. 업로드 주체: **DCA**
- 사진을 직접 보유하고 `scan_id`도 들고 있는 DCA가 업로드를 담당한다.
- AI는 분석에만 집중. BE는 수신만.
- ADR-047 흐름(DCA → BE REST API 의존)과 일관.
- 분석 실패와 저장 실패가 독립 — SSS 분석이 실패해도 사진은 보존된다.

### 2-2. frame·section 식별 방식: **S3 key에 임베드**
- BE 엔드포인트는 `frame_id`, `section_id` form 필드를 추가로 받는다 (DDL 무변경).
- `image_assets` 테이블 DDL은 **변경하지 않는다**. section 컬럼은 운영상 자주 조회될 경우 후속 작업으로 검토.

### 2-3. S3 key 포맷

```
scan-images/{scan_id}/section{section_id}/frame{frame_id}_{uuid}.{ext}
```

예시:
```
scan-images/1747645231123/section3/frame1_a1b2c3.jpg   # section 3, overview 초기 촬영
scan-images/1747645231123/section3/frame2_d4e5f6.jpg   # MOVE_FRONT 후 재촬영
scan-images/1747645231123/section3/frame3_g7h8i9.jpg   # MOVE_RIGHT 후 재촬영
```

- `frame_id`는 DCA에 이미 존재하는 카운터를 그대로 사용 (`scan_queue.py:120, 127, 157, 163, 189, 195`).
  - 1부터 시작, 매 `jetson.shot_image()` 성공마다 +1.
- `section_id`는 DCA가 `_scan_section`에서 항상 보유 (path/payload에서 결정된 DB PK).
- `uuid`는 충돌 방지·동일 frame 재처리 대비 6~8자리 hex 권장.
- `.ext`는 jetson이 반환하는 JPEG 가정 → `.jpg` 고정으로 시작.

### 2-4. SSS·BE 식별자 통일

DCA가 SSS와 BE 양쪽에 같은 이미지를 보낼 때, 식별자 3종을 동일 값으로 전송한다.

| 식별자 | DCA 내부 타입 | SSS form (`/analyze/overview` `/retry`) | BE form (`/internal/scan/{scan_id}/image`) |
|---|---|---|---|
| `scan_id` | int | string (`str(scan_id)`) — SSS 인터페이스 | path int |
| `section_id` | int | string (`str(section_id)`) — SSS 인터페이스 | form string (SSS와 동일하게 전송, BE는 INT 캐스팅) |
| `frame_id` | int | string (`str(frame_id)`) — SSS 인터페이스 | form int |

같은 시점에 두 곳으로 같은 식별자가 흘러가야 추적이 깨지지 않는다. 컨트랙트 정합 메모는 [`sss_contract_alignment.md`](sss_contract_alignment.md) 참조.

## 3. 합의 필요 항목 (정책)

| # | 항목 | 디폴트 / 결정 |
|---|---|---|
| P1 | 업로드 동기/비동기 | **fire-and-forget**. 업로드 결과가 스캔 진행을 막지 않는다. 실패 시 WARN 로깅만. |
| P2 | 실패 시 재시도 | 1단계는 재시도 없음. 운영에서 손실 메트릭 보고 결정. |
| P3 | 업로드 발사 위치 | **`motion_service`의 `execute_analyze_overview` / `execute_analyze_retry` 진입 직후** — SSS 호출과 같은 컨텍스트에서 동일 `image_data` 변수 재사용 (C2). |
| P4 | site_id 전달 | DCA `settings.SITE_ID` 또는 환경변수에서 가져와 multipart form에 포함. |
| P5 | captured_at | DCA가 `shot_image()` 직후 시각(UTC ISO8601)으로 채움. |
| P6 | content_type | `image/jpeg` 고정 (jetson 출력 가정). |
| P7 | 업로드 타임아웃 | 5초. 운영 시 mp4 도입까지 고려하면 별도 재조정 가능. |
| P8 | 업로드 실패 메트릭 | `scan_image_upload_failed_total` 카운터 신설 (DCA 측). 선택 사항. |
| P9 | section_id 타입 | 양쪽 모두 string으로 전송. SSS 컨트랙트와 일관. BE는 받은 string을 int로 캐스팅 후 사용. |

위 디폴트에 별 이견 없으면 그대로 채택 — 구현은 짧다.

## 4. 동작 흐름

```
DCA scan_queue _scan_section
 ├─ jetson.shot_image()  → image_data 획득
 │
 ├─ motion_svc.execute_analyze_overview(image_data, scan_id, section_id, frame_id, ...)
 │     ├─ asyncio.create_task(backend_client.upload_scan_image(...))   ← ① fire-and-forget BE 업로드
 │     │       └─ BE POST /internal/scan/{scan_id}/image (multipart)
 │     │            └─ BE: S3 PUT (key = scan-images/{scan_id}/section{section_id}/frame{frame_id}_{uuid}.jpg)
 │     │                 + MySQL image_assets INSERT
 │     │
 │     └─ await self.analysis.analyze_overview(image_data, ...)        ← ② SSS 호출 (기존)
 │
 ├─ (response.next_action 분기 — MOVE_FRONT/BACK, XY, RETRY 등)
 │     └─ 분기 안에서 jetson.shot_image() 재호출 후 frame_id++, execute_analyze_overview 또는
 │        execute_analyze_retry 재진입 → 자동으로 ①·② 다시 발사
 │
 └─ SECTION_FINISH → 종료
```

핵심:
- 업로드 호출은 **`motion_service`의 SSS forward 메서드 두 개**에 단일하게 위치. 호출자(`scan_queue.py`)는 변경 없음.
- 재촬영(MOVE_* 분기 + RETRY 보강 후)이 발생할 때마다 `execute_analyze_*` 재진입 → 자동 업로드.
- BE 업로드 실패가 SSS 호출이나 스캔 흐름을 막지 않음.

## 5. 각자 할 일

### 5-1. DCA (임베디드 device_control_api)
1. **업로드 헬퍼 신설** — `app/services/backend_client.py`(가칭) + `upload_scan_image(scan_id, section_id, frame_id, image_data, captured_at)` 비동기 함수. `httpx` 사용.
   - URL: `${BACKEND_URL}/api/v1/internal/scan/{scan_id}/image`
   - multipart: `file=<bytes>`, `site_id=<...>`, `section_id=<str>`, `frame_id=<int>`, `captured_at=<iso>`
   - S3 key는 BE가 생성 — 클라이언트는 식별자만 전달
2. **`MotionService` 의존성 주입** — `__init__`에 `backend_client: BackendClient` 추가. 기존 SSS·jetson·repo와 동일한 방식.
3. **`execute_analyze_overview` / `execute_analyze_retry` 진입 직후 fire-and-forget 호출**:
   ```python
   asyncio.create_task(
       self.backend_client.upload_scan_image(
           scan_id=scan_id,
           section_id=section_id,
           frame_id=frame_id,
           image_data=image_data,
       )
   )
   ```
4. **환경변수 확인** — `BACKEND_URL`, `SITE_ID` (이미 존재 가능성 높음. 없으면 추가).
5. **테스트**
   - 단위: 업로드 헬퍼가 multipart 페이로드를 올바로 만드는지
   - 통합: `execute_analyze_overview` 호출 시 BE 업로드 task가 발사되는지 (httpx mock)
   - frame_id가 재진입마다 증가해 1, 2, 3 순으로 전달되는지 검증

영향 파일 (예상):
- `onpremise/embedded/device_control_api/app/services/backend_client.py` (신규)
- `onpremise/embedded/device_control_api/app/services/motion_service.py` (의존성·호출 추가)
- 환경변수: 필요 시 `.env.example` 갱신

### 5-2. BE (백엔드)
- BE 측 변경은 **작성자가 단독으로 처리** (협의 불요). 본 plan은 DCA가 보낼 인터페이스만 명시하고, BE의 form 수용·S3 key 생성·테스트는 별도 진행.
- DCA가 보내는 인터페이스 (BE가 받아야 할 것):
  - `POST /internal/scan/{scan_id}/image` form에 `frame_id` (int), `section_id` (str), `site_id` (str), `captured_at` (iso), `file` (bytes) 포함
  - S3 key 포맷 `scan-images/{scan_id}/section{section_id}/frame{frame_id}_{uuid}.{ext}` (§2-3)

### 5-3. AI / FE / 인프라
- **AI**: 변경 없음. (영상 업로드 도입 시 별도 협의)
- **FE**: 변경 없음. 인벤토리 조회 시 presigned URL을 이미 BE가 발급.
- **인프라**: 변경 없음. S3 버킷·IAM 그대로.

## 6. 검증 시나리오

- **V1 (overview만)**: 1개 섹션 스캔 + SECTION_FINISH 즉시 응답 → S3에 `scan-images/{scan_id}/section{section_id}/frame1_*.jpg` 1개, `image_assets`에 1행.
- **V2 (MOVE_FRONT 1회)**: overview → MOVE_FRONT → 재촬영 → SECTION_FINISH → frame1·frame2 두 객체 + 2행.
- **V3 (BE 다운)**: BE를 의도적으로 중단한 상태 → DCA 스캔은 정상 완료, WARN 로그만 발생 (스캔 흐름 영향 없음).
- **V4 (식별자 통일성)**: 한 스캔의 SSS 요청 로그와 BE 업로드 로그를 비교 → `scan_id`/`section_id`/`frame_id` 셋이 일치하는지 확인.
- **V5 (RETRY 분기)**: [`scan_queue_retry_branch_alignment.md`](scan_queue_retry_branch_alignment.md) 코드 보강 후 — RETRY 분기에서도 재촬영 + BE 업로드 + frame_id++ 발생 확인.

## 7. 후속 처리

- 본 협의안 합의 시 ADR로 승격 (차기 번호).
- **선행 작업**: [`scan_queue_retry_branch_alignment.md`](scan_queue_retry_branch_alignment.md) — RETRY 분기가 본 plan의 전제(모든 SSS 호출에 새 이미지 동반)와 정합하도록 코드 보강. 본 plan의 V5 검증 시점에 같이 검증.
- 영상 업로드는 별도 협의 — 본 문서에서 다루지 않음.
- 운영 중 frame_id/section_id 컬럼화가 필요해지면 (`image_assets` DDL 추가) 마이그레이션은 그때 별도 ADR로.

## 8. 비고

- DCA 측 변경량은 ~30 LOC 안쪽 예상. BE 측은 작성자 단독 진행이라 본 plan에서 다루지 않음.
- S3 key에 `section_id`/`frame_id`를 끼워넣는 방식은 DDL 변경을 피하고 운영 단계에서 손쉽게 추적 가능. 다만 SQL JOIN으로 section별 필터링이 어려움 — 그런 요구가 생기면 DDL 컬럼 추가로 확장.
- C2 호출 위치(`motion_service`) 선택의 이점: (1) 호출자 `scan_queue.py` 무변경, (2) 같은 `image_data` 변수 재사용, (3) RETRY 분기 보강 후에도 자동으로 업로드 흐름이 따라옴 (`execute_analyze_retry` 진입 자체가 트리거).
