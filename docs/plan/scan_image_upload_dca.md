# 스캔 이미지 S3 업로드 흐름 협의안 (DCA 직접 업로드)

> 작성일: 2026-05-19
> 상태: 협의 중 (코드 변경 전, 합의 후 ADR 승격 예정)
> 관련 ADR: ADR-027, ADR-029, ADR-031, ADR-047 (DCA → BE REST 의존)

## 1. 배경

### 의도
- 플로터(Jetson)가 촬영한 사진을 S3에 저장한다.
- `scan_id`와 함께 메타데이터를 MySQL `image_assets`에 저장해 "어떤 스캔에서 어떤 사진이 찍혔는지" 추적한다.
- 한 스캔에서 여러 컷이 발생한다 (overview 초기 1장 + `MOVE_FRONT/MOVE_BACK/XY 이동` 후 재촬영 + `RETRY`는 기존 이미지 재사용). 컷별 추적이 가능해야 한다.

### 현재 상태
- BE 측 수신 인프라는 준비됨: `POST /api/v1/internal/scan/{scan_id}/image` + S3 PUT + `image_assets` INSERT (`backend/app/api/v1/internal.py:82-117`).
- 하지만 **호출자가 없다.** DCA·AI 어느 쪽에서도 이 엔드포인트를 호출하지 않는다.
- DCA는 `_scan_section` 안에서 `image_data = await jetson.shot_image()`로 사진을 보유하지만 SSS `analyze_overview/retry` forward에만 사용 (`scan_queue.py:108, 150, 182`).

## 2. 결정 사항

### 2-1. 업로드 주체: **DCA**
- 사진을 직접 보유하고 `scan_id`도 들고 있는 DCA가 업로드를 담당한다.
- AI는 분석에만 집중. BE는 수신만.
- ADR-047 흐름(DCA → BE REST API 의존)과 일관.
- 분석 실패와 저장 실패가 독립 — AI 분석이 실패해도 사진은 보존된다.

### 2-2. frame 식별 방식: **S3 key에 frame_id 임베드**
- BE 엔드포인트 시그니처는 **변경하지 않는다** (`scan_id, site_id, file, captured_at`).
- `image_assets` 테이블 DDL도 **변경하지 않는다**.
- 대신 S3 key에 frame 정보를 끼워 넣어 추적성 확보.

### 2-3. S3 key 포맷

```
scan-images/{scan_id}/frame{frame_id}_{uuid}.{ext}
```

예시:
```
scan-images/1747645231123/frame1_a1b2c3.jpg   # overview 초기 촬영
scan-images/1747645231123/frame2_d4e5f6.jpg   # MOVE_FRONT 후 재촬영
scan-images/1747645231123/frame3_g7h8i9.jpg   # MOVE_RIGHT 후 재촬영
```

- `frame_id`는 DCA에 이미 존재하는 명칭/규칙을 그대로 사용 (`scan_queue.py:120, 127, 157, 163, 189, 195`).
  - 1부터 시작.
  - 매 `jetson.shot_image()` 성공마다 +1.
  - `RETRY` (next_action) 시에는 snap 없으므로 frame_id 증가하지 않음 (기존 이미지 재사용).
- `uuid`는 충돌 방지·동일 frame 재처리 대비 6~8자리 hex 권장.
- `.ext`는 jetson이 반환하는 JPEG 가정 → `.jpg` 고정으로 시작 가능.

## 3. 합의 필요 항목 (정책)

| # | 항목 | 디폴트 / 결정 |
|---|---|---|
| P1 | 업로드 동기/비동기 | **fire-and-forget**. 업로드 결과가 스캔 진행을 막지 않는다. 실패 시 WARN 로깅만. |
| P2 | 실패 시 재시도 | 1단계는 재시도 없음. 운영에서 손실 메트릭 보고 결정. |
| P3 | `RETRY` 경로의 사진 | 기존 frame 이미지를 재사용하므로 **재업로드하지 않음**. |
| P4 | site_id 전달 | DCA `motion_svc.settings` 또는 환경변수에서 가져와 multipart form에 포함. |
| P5 | captured_at | DCA가 `shot_image()` 직후 시각(UTC ISO8601)으로 채움. |
| P6 | content_type | `image/jpeg` 고정 (jetson 출력 가정). |
| P7 | 업로드 타임아웃 | 5초. 운영 시 mp4 도입까지 고려하면 별도 재조정 가능. |
| P8 | 업로드 실패 메트릭 | `scan_image_upload_failed_total` 카운터 신설 (DCA 측). 선택 사항. |

위 디폴트에 별 이견 없으면 그대로 채택 — 구현은 짧다.

## 4. 동작 흐름

```
DCA _scan_section
 ├─ jetson.shot_image()                            ← image_data 획득
 ├─ asyncio.create_task(_upload_scan_image(...))   ← fire-and-forget
 │    └─ BE POST /internal/scan/{scan_id}/image (multipart)
 │         └─ BE: S3 PUT (key = scan-images/{scan_id}/frame{frame_id}_{uuid}.jpg)
 │              + MySQL image_assets INSERT
 └─ motion_svc.execute_analyze_overview(image_data=..., scan_id=..., frame_id=...)
      (기존 SSS forward — 변경 없음)
```

- `_handle_z_action` 내부의 재촬영 경로(`MOVE_FRONT/BACK`, XY 이동 후 snap)도 동일하게 `shot_image()` 직후 업로드 task 발사.
- `RETRY` 분기는 snap이 없으므로 업로드도 없음.

## 5. 각자 할 일

### 5-1. DCA (임베디드 device_control_api)
1. **업로드 헬퍼 신설** — `app/services/` 또는 `app/clients/`에 `backend_client.py`(가칭) + `upload_scan_image(scan_id, image_data, frame_id, captured_at)` 비동기 함수. `aiohttp`/`httpx` 사용.
   - URL: `${BACKEND_URL}/api/v1/internal/scan/{scan_id}/image`
   - multipart: `file=<bytes>`, `site_id=<...>`, `captured_at=<iso>`
   - S3 key를 클라이언트가 결정하지 않음 — **현재 BE가 키를 생성**하므로 frame_id를 BE에 알려줘야 함.
2. **BE 엔드포인트에 frame_id 전달 수단 확보** — 결정사항 2-2에 따라 BE 시그니처를 바꾸지 않으려면 둘 중 하나:
   - **(option-α) BE 엔드포인트에 `frame_id` form 필드만 1개 추가** (DDL 무변경). BE가 key 생성 시 끼워 넣음. 가장 단순. **권장.**
   - (option-β) 클라이언트가 key를 만들어 별도 헤더/필드로 전달하고 BE는 그대로 사용. 키 결정권이 갈리므로 비권장.
3. **`_scan_section`에 호출 삽입** — 모든 `shot_image()` 성공 직후 (`scan_queue.py:108-112, 150-156, 182-188`) `asyncio.create_task(...)`로 발사.
4. **환경변수 확인** — `BACKEND_URL`, `SITE_ID` (이미 있을 가능성 높음. 없으면 추가).
5. **테스트** — 단위 테스트: 업로드 헬퍼가 multipart 페이로드를 올바로 만드는지 / `_scan_section` 통합 테스트로 frame_id가 1,2,3 순으로 증가하는지 검증.

영향 파일 (예상):
- `onpremise/embedded/device_control_api/app/services/backend_client.py` (신규)
- `onpremise/embedded/device_control_api/app/api/v1/scan_queue.py` (호출 삽입 ~3곳)
- 환경변수: 필요 시 `.env.example` 갱신

### 5-2. BE (백엔드)
1. **`POST /internal/scan/{scan_id}/image`에 `frame_id: int` form 필드 추가** (option-α 채택 시).
   - 기본값 처리: 미전송 시 None → 기존 키 포맷(`scan-images/{scan_id}/{uuid}.{ext}`) 유지 (하위 호환).
   - 전송 시: `scan-images/{scan_id}/frame{frame_id}_{uuid}.{ext}` 사용.
2. **테스트** — frame_id 포함/미포함 양쪽 케이스.

영향 파일 (예상):
- `backend/app/api/v1/internal.py` (~5 LOC 변경)

### 5-3. AI / FE / 인프라
- **AI**: 변경 없음. (AI는 영상을 별도 업로드할 계획이 있다면 이건 별도 협의안에서 다룸 — 현재 영상은 로컬에만 저장 중)
- **FE**: 변경 없음. 인벤토리 조회 시 presigned URL을 이미 BE가 발급하므로 그대로 사용.
- **인프라**: 변경 없음. S3 버킷·IAM은 그대로.

## 6. 검증 시나리오

- **V1**: 1개 섹션 스캔 (overview 1장만) → S3에 `scan-images/{scan_id}/frame1_*.jpg` 1개, `image_assets`에 1행.
- **V2**: `MOVE_FRONT` 1회 발생하는 시나리오 → frame1, frame2 두 객체 + 2행.
- **V3**: BE를 의도적으로 다운 → DCA 스캔은 정상 완료, WARN 로그만 발생 (스캔 흐름 영향 없음).
- **V4**: `RETRY` 경로 → 업로드 task가 신규 발사되지 않음.

## 7. 후속 처리

- 본 협의안 합의 시 ADR로 승격 (차기 번호).
- 영상 업로드는 별도 협의 — 본 문서에서 다루지 않음.
- 운영 중 frame_id 컬럼화가 필요해지면 (`image_assets`에 frame_id 정식 컬럼 추가) 마이그레이션은 그때 별도 ADR로.

## 8. 비고

- BE/DCA 양쪽 변경량 합쳐도 100 LOC 안쪽 예상. 합의 즉시 구현 가능.
- S3 key에 frame_id를 끼워넣는 방식은 DDL 변경을 피하고 운영 단계에서 손쉽게 추적 가능. 다만 SQL JOIN으로 frame을 필터링하긴 어려움 — 그런 요구가 생기면 DDL 컬럼 추가로 확장.
