# 통합 흐름 감사 — BE ↔ DCA ↔ FE ↔ AI 정합 검증

> 작성일: 2026-05-20
> 상태: 진행 중
> 트리거: BaseModel 응답 전환(0~4차) 완료 후, codebase 방대화로 인해 각 컴포넌트가 *같은 흐름을 같은 방식으로 이해하는지* 확인 필요.

## 1. 배경

- 최근 6개월간 변경 누적: SSS 통합(ADR-039), sections 정규화(ADR-015), 절대값 reconcile(ADR-041), 수동 트리거(ADR-039), Mock 런타임(ADR-046), DCA DB 의존 제거(ADR-047), BaseModel 응답 전환(plan 0~4차).
- 각 변경마다 BE/DCA/FE/AI에 동시에 영향 — 한 측은 갱신되었으나 다른 측이 옛 가정으로 남았을 가능성.
- 본 plan은 **flow 단위 정합 검증** + **실제 호출 점검**을 묶어 발견된 불일치를 정리한다.

## 2. 검증 방식 (사용자 합의 — 다)

- **(가) 문서 기반 정합** — BE 코드 + DCA 코드 + FE 코드의 contract(필드명·타입·시그니처)를 코드 레벨에서 대조.
- **(나) 실행 기반 점검** — 운영 EC2에서 실제 호출하며 응답·socket 이벤트 확인. flow 끊긴 부분 검증.
- 두 결과를 본 문서에 누적 기록 후, 코드 수정이 필요한 항목은 **별도 plan**으로 분리하거나 의미가 크면 ADR로 승격.

### 수정 권한 (2026-05-20 사용자 결정)

- **자유 수정**: backend, onpremise/ai, onpremise/embedded (DCA·plotter) — 다른 팀도 MVP 마무리 단계라 동일 수준 권한 있음
- **협의 필요**: frontend — 코드 변경은 협의 후 진행

## 3. 검증 결과 정리 위치

- (a) 본 plan 문서 — 진행 상황·소규모 불일치 기록 + 수정 plan으로의 포인터
- (b) 별도 plan (`docs/plan/`) — 코드 변경이 필요한 큰 항목
- (c) ADR (`docs/adr/`) — 의미가 큰 결정 (정책 변경 등)

## 4. 검증 대상 7 flow (사용자 결정 — 작성자 추천 순서)

| # | flow | 진입점 | 끝점 | 의존성 |
|---|---|---|---|---|
| 1 | section CRUD | DCA `section_repo_http.py` | BE `/internal/sections/*` 6 endpoint | 모든 후속 flow의 기초 (section_id) |
| 2 | AI calibration sync | AI `(syncer)` | BE `/internal/ai/settings-sync` | section_mappings 정합, flow 1 후 |
| 3 | 수동 스캔 트리거 | FE `POST /scans` | BE → DCA `/scan-queue` | role/scan_id 생성, 운영자 액션 |
| 4 | 자동 스캔 (E2E) | 카메라 → DCA → AI(SSS) → BE | FE socket `scan_state` | 가장 복잡, ADR-039 흐름 |
| 5 | scan 이미지 업로드 | DCA | BE `/internal/scan/{id}/image` → S3 | S3 key naming, 4와 병행 |
| 6 | inventory 조회 | FE `/inventory/*` | BE → mongo/mysql | FE 사용 필드 정합 |
| 7 | 인증·권한 | FE `/auth/*` | BE JWT + role | access_scope 7 필드 활용 |

순서 근거: 의존성 낮은 기초(1) → contract 좁은 것(2) → 운영자 동선(3) → 가장 복잡한 E2E(4) → 별도 파이프라인(5) → 사용자 사용 확인(6,7).

## 5. 진행 상황

> 각 flow 완료 시 ✅ + 발견 사항 요약 + (코드 수정 필요 시) plan 링크.

| flow | 상태 | 발견 사항 요약 |
|---|---|---|
| 1. section CRUD | ✅ 완료 | F1-1·F1-2 → ✅ fix 적용 (BE INNER JOIN + AI mapping 우선) |
| 2. AI calibration sync | ✅ 완료 | F1-2와 강결합 — fix로 해결 |
| 3. 수동 스캔 트리거 | ✅ (가) 완료 | F3-1: **FE 협의 대기** (`SCAN_API_BACKEND_READY=true` 한 줄) |
| 4. 자동 스캔 (E2E) | ✅ (가) 완료 | F4-1: BE 미사용 무해. F4-2: **FE 협의 대기** (`wireSocket()` 활성화, F3-1과 묶음) |
| 5. scan 이미지 업로드 | ✅ 완료 | DCA→BE form contract 호환, 발견 없음 |
| 6. inventory 조회 | ✅ 완료 | F6-1 → ✅ fix 적용 (BE scan_summary 평탄화). FE `deltaVsPrevScan` 명명 정합은 협의 대기 |
| 7. 인증·권한 | ✅ 완료 | contract 호환, AccessScope 7 필드 FE 활용 OK |

## 5-1. fix 적용 (2026-05-20)

7 flow 검증에서 발견된 BE/AI 측 fix를 일괄 적용:

| 발견 | 변경 위치 | 변경 내용 |
|---|---|---|
| F1-1 | `backend/app/api/v1/internal.py` `_SEC_SELECT` | LEFT JOIN → INNER JOIN. plotter 매핑 있는 section만 노출 |
| F1-2 | `onpremise/ai/api/device_control.py` `map_section_codes` | BE settings-sync mapping 우선, 누락 시 정규식 fallback + 경고 |
| F6-1 | `backend/app/models/inventory.py` `SectionDetailResponse` | `scan_summary: ScanSummary` nested → 5 평탄 필드 (`section_total_quantity` 등). `ScanSummary` 모델 제거 |
| F6-1 | `backend/app/services/inventory_service.py` `get_zone_section_detail` | repo dict → 평탄 필드 매핑 |

본 fix 적용으로 `section_identifier_alignment.md` plan은 폐기.

## 5-2. FE 협의 대기 항목

다음은 권한 외(FE)이므로 별도 협의로 처리:

| ID | 위치 | 필요 변경 |
|---|---|---|
| F3-1 | `frontend/src/api/scanApi.js:18` | `SCAN_API_BACKEND_READY = true` (한 줄) |
| F4-2 | `frontend/src/store/scanStore.js` | `wireSocket()` 활성화 호출 (앱 초기화 시점) |
| F6-1 (잔여) | `frontend/src/components/zone/SectionDetailPage.js:362` | `detail.deltaVsPrevScan` → `detail.scanDelta` (한 곳) |

## 6. flow 1 — section CRUD

### 검증 범위
| 측 | 파일 |
|---|---|
| BE | `backend/app/api/v1/internal.py` (sections 7 endpoint + `_sec_row()`) |
| BE | `backend/app/models/internal.py` (`InternalSectionResponse`) |
| DCA | `onpremise/embedded/device_control_api/app/` 의 section 조회 호출부 |

### (가) 문서 정합 — 진행 예정
- BE `_sec_row()` 응답 키 ↔ DCA 측 dataclass/dict 키
- 필수 필드 vs nullable 일치
- `section_no`, `plotter_id`, `priority` (plotter_sections JOIN) 처리

### (나) 실행 점검 — 진행 예정
- `curl GET /internal/sections/by-no?section_no=1&plotter_id=XXX` 응답 dump
- `curl POST /internal/sections` create → `GET` 재조회 시 동일 필드
- DCA 컨테이너 로그에 에러 없는지

### 발견 사항

#### F1-1: `section_no` nullable/required 불일치 🚨

**위치**
- BE `backend/app/api/v1/internal.py:155-168` (`_sec_row()`): `section_no` ← `ps.section_no` (LEFT JOIN, plotter_sections 매핑 없으면 NULL)
- BE `backend/app/models/internal.py:InternalSectionResponse`: `section_no: int | None = None`
- DCA `onpremise/embedded/device_control_api/app/models/section.py:31-44` (`SectionResponse`): **`section_no: int` (필수)**

**시나리오**
1. 운영자가 `POST /admin/sections`로 plotter 매핑 없이 section만 생성 (Q-6 d 결정사항 — plotter 옵셔널)
2. DCA `find_all_sections()` 호출 시 list에 그런 section 포함 가능
3. `SectionResponse.model_validate(item)` 시 ValidationError (section_no None인데 required로 받음)

**영향**
- 운영 시 plotter 매핑 없는 section 1개라도 있으면 DCA `find_all_sections()` 전체 실패
- `find_section_by_no` / `find_section_by_mapping`은 `ps.section_no` 조건이 있어 항상 매핑된 section만 반환 → 영향 없음
- `find_section_by_id` 는 LEFT JOIN — 영향 받음

**해결 옵션**
| | 방안 | 영향 |
|---|---|---|
| (a) DCA 수정 | `SectionResponse.section_no: Optional[int]`로 nullable | DCA에서 None 처리 추가 필요 (plotter goto 불가 case) |
| (b) BE 수정 | `internal.py` list/by-id 엔드포인트가 plotter_sections 매핑 없는 section은 제외 | BE는 LEFT JOIN → INNER JOIN. zone-only section은 admin endpoint(`/admin/sections`)로만 노출 |
| (c) 양쪽 모두 | (a) + DCA가 section_no None인 section은 skip | 가장 안전, 작업 분량 가장 큼 |

추천: **(b)** — internal API는 DCA 전용이므로 DCA가 쓸 수 있는 section만 반환. zone-only section은 admin/inventory에서만 사용. 의미 일관.

**별도 plan 분리 여부**: ✅ 분리 완료 → [`section_identifier_alignment.md`](section_identifier_alignment.md)
- AI 검증 중 추가 발견(F1-2)이 합쳐져 BE + AI 양쪽 수정이 됨 → 별도 plan이 의미적으로 자연
- 사용자 결정: 방안 **(e')** — BE INNER JOIN + AI mapping 우선 + 정규식 fallback 유지

### F1-2: AI가 BE mapping을 받고도 사용 안 함 🚨

**위치**
- AI `onpremise/ai/api/device_control.py:107-166`: BE settings-sync 응답 mapping을 dict로 저장
- AI `device_control.py:471-483` `build_scan_sections()`: **mapping 무시**, 정규식 `"S-{N}" → N` fallback 사용
- 주석 자체가 "Temporary MVP conversion"으로 인정

**영향**
- 운영자가 admin endpoint로 임의 section 생성 시 `section_id != section_no` 분기 → AI scan-queue 호출 시 잘못된 section_id 전달
- ADR-030 section identifier system이 AI 측에 실제 적용 안 됨

**해결** → [`section_identifier_alignment.md`](section_identifier_alignment.md)에 일괄 정리

---

### (나) 실행 점검 — 사용자 EC2 수행

```bash
# 운영 EC2에서 (Jenkins 머지 후)
# 1. plotter 매핑 없는 section이 있는지 확인
docker exec -i mysql sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" aura' <<'SQL'
SELECT s.section_id, s.section_name, ps.section_no, ps.plotter_id
  FROM sections s
  LEFT JOIN plotter_sections ps ON ps.section_id = s.section_id
 WHERE ps.section_id IS NULL;
SQL
# 결과가 0 row면 발견 #1은 잠재적이지만 운영 영향 없음.
# 1+ row면 즉시 DCA 호출 실패 발생 중일 가능성.

# 2. DCA가 BE를 호출하는 패턴 확인
docker logs --tail 200 device_control 2>&1 | grep -E "find_all_sections|ValidationError|section_no"
```

## 7. flow 2 — AI calibration sync

### 검증 범위
| 측 | 파일 |
|---|---|
| BE | `backend/app/api/v1/internal.py` (`/ai/settings-sync`), `models/internal.py` (`AiSettingsSyncRequest/Response`, `AiSettingsSectionMapping`) |
| AI | `onpremise/ai/api/device_control.py:79-167` (`sync_settings`, `_parse_section_mappings`) |
| AI | `onpremise/ai/api/settings_sync.py` (mtime 감시 daemon) |

### (가) 문서 정합 — 완료

#### Request (AI → BE) — 호환 ✓
| 필드 | AI payload | BE `AiSettingsSyncRequest` |
|---|---|---|
| `site_id` | str | str ✓ |
| `camera_id` | str | str ✓ |
| `calibration.plotters` | `list[dict]` | `list[dict[str, Any]]` ✓ |
| `calibration.sections` | `list[dict]` | `list[dict[str, Any]]` ✓ |
| `calibration.camera_resolution` | `{"width": int, "height": int}` (`DEFAULT_CAMERA_RESOLUTION` fallback) | `_CalibrationResolution(width: int, height: int)` ✓ |

#### Response (BE → AI) — 호환 ✓
- BE: `SuccessResponse[AiSettingsSyncResponse]` — `{success, data: {timezone, delay_sec, section_mappings: [...]}}`
- AI `_settings_sync_data()`: `body.get("data")` 우선, fallback `body` — SuccessResponse 구조 정상 대응
- `_parse_section_mappings()`: section_code/section_id None 시 skip — 안전 처리

#### mapping 사용 미흡 (F1-2)
- AI가 mapping을 dict로 저장만 하고 `build_scan_sections()` 호출 시 무시
- → [`section_identifier_alignment.md`](section_identifier_alignment.md)에서 일괄 해결

### (나) 실행 점검 — 사용자 EC2 수행

```bash
# AI 컨테이너에서 settings-sync 완료 로그 확인
docker logs --tail 500 ai 2>&1 | grep "settings-sync completed"
# 기대: section_mappings 갯수가 0 이상

# section_mappings가 0이면 운영 sections 테이블 비어있거나 plotter 매핑 없음
```

## 8. flow 3 — 수동 스캔 트리거

### 검증 범위
| 측 | 파일 |
|---|---|
| FE | `frontend/src/api/scanApi.js`, `store/scanStore.js`, `mocks/scanMock.js` |
| BE | `backend/app/api/v1/scans.py`, `models/scans.py` |
| DCA | `onpremise/embedded/device_control_api/app/api/v1/scan_queue.py` (`ScanQueueRequest`) |

### (가) 문서 정합 — 완료

#### FE → BE
| 필드 | FE 송신 | BE `ManualScanRequest` |
|---|---|---|
| `section_id` | `Number` | `int` ✓ |

응답: BE `SuccessResponse[ManualScanResponseData]` (`{scan_id, section_id, status}`) — FE `toCamel` 변환 후 사용. 202 ACCEPTED 처리 OK.

#### BE → DCA
| 필드 | BE 송신 | DCA `ScanQueueRequest` |
|---|---|---|
| `scan_id` | `int (BE 생성, ms timestamp)` | `int \| None` ✓ |
| `sections` | `[section_id]` | `list[int]` ✓ |
| `plotter_id` | `str (section JOIN)` | `str` ✓ |
| `zone_id` | `str (None → "")` | `str = ""` ✓ |
| `trigger_source` | `"manual"` | `str = "access"` (default), `"manual"` 수신 OK ✓ |

DCA가 받은 후 `accepted` state push — BE도 이미 emit (`scans.py:160-171`) 했지만 멱등 처리. ✓

### 발견 사항

#### F3-1: FE SCAN_API_BACKEND_READY=false 고정 (FE 협의 필요) ⚠️

**위치**
- `frontend/src/api/scanApi.js:18`: `export const SCAN_API_BACKEND_READY = false;`
- `frontend/src/api/scanApi.js:32`: `if (USE_MOCK || !SCAN_API_BACKEND_READY) → mock 반환`

**상황**
- BE는 2026-05-20 `POST /scans` ship 완료 (FE Q-7 협의 응답)
- FE 코드 주석에 "ship 시 SCAN_API_BACKEND_READY = true 한 줄 (+ scanStore.wireSocket)" 명시
- 운영 환경에서도 mock 응답이라 실제 BE/DCA 호출 안 됨

**영향**
- 수동 스캔 트리거 flow는 실제 코드 path가 작동하지 않음 (mock만 작동)
- BE/DCA 측은 본 호출을 거의 받지 못하고 있을 가능성

**액션 (사용자 결정 필요)**
- (a) FE 팀에 `SCAN_API_BACKEND_READY=true` + `scanStore.wireSocket` 활성화 협의
- (b) FE 작업 추적용 별도 plan/Linear/Jira ticket 신설
- (c) audit 문서에만 기록하고 후속 작업으로 미룸

추천: (a) — 1줄 변경이고 BE가 이미 준비 완료라 FE 팀이 빠르게 처리 가능.

### (나) 실행 점검 — 사용자 EC2 수행

```bash
# BE 로그에서 manual 트리거 호출 빈도
docker logs --tail 500 backend 2>&1 | grep -E "POST /api/v1/scans|scan_state.*manual"
# 기대: ship 후 FE 갱신되면 manual scan 호출 다수
# 현재: F3-1 때문에 FE에서 mock만, BE 호출 거의 0건일 것
```

## 9. flow 4 — 자동 스캔 E2E

### 검증 범위
| 측 | 파일 |
|---|---|
| AI | `onpremise/ai/api/device_control.py` (`send_scan_queue`) |
| DCA | `onpremise/embedded/device_control_api/app/api/v1/scan_queue.py`, `services/motion_service.py` (`_send_scan_result`, `send_scan_state`) |
| BE | `backend/app/api/v1/internal.py` (`/scan/result`, `/scan/state`), `services/internal_service.py`, `models/internal.py` (`ScanResultRequest`) |
| FE | `frontend/src/store/scanStore.js` (`wireSocket`) |

### (가) 문서 정합 — 완료

#### AI → DCA `/scan-queue`
- AI `device_control.py:217-256` `send_scan_queue` payload: `{sections: list[int], plotter_id: str}`
- DCA `ScanQueueRequest`: `{sections, plotter_id, zone_id="", scan_id=None, trigger_source="access"}`
- AI는 zone_id/scan_id/trigger_source 미전송 → DCA default 사용 ✓

#### DCA → BE `/internal/scan/result`
- DCA `motion_service.py:390-411` payload: `{scan_id, site_id, zone_id, section_id, items, snapshots, **summary}`
- BE `ScanResultRequest(model_config=ConfigDict(extra="allow"))`: `scan_id, site_id, zone_id, section_id, mode, next_action, next_action_mm, reason, target_item_id, read_success_count, read_fail_count, items`
- `**summary` 필드들 모두 BE 모델에 정의됨 ✓
- `snapshots` BE 모델에 미정의 → **F4-1**: `extra="allow"` 덕분에 무해, BE에서 사용 안 함

#### DCA → BE `/internal/scan/state`
- DCA `motion_service.py:413-` payload: scan_id/section_id/status/plotter_id/zone_id/trigger_source/current_action/error_message
- BE `ScanStateRequest`: 동일 8 필드 ✓
- BE 처리 후 Socket.io `scan_state` emit (멱등)

#### BE socket → FE
- BE emit `scan_state` 8 필드
- FE `scanStore.wireSocket()` subscribe — `d.scan_id/section_id/status/error_message`만 사용. 나머지 필드는 향후 UI 풍부화용 ✓

### 발견 사항

#### F4-1: `snapshots` 필드 BE 모델 미정의 (정보)
- DCA가 `inventory_snapshots` 저장과 동시에 BE에도 같은 데이터 보냄
- BE는 `extra="allow"`로 통과, 활용 안 함
- 잠재 후속: BE가 snapshot을 활용하려면 `ScanResultRequest`에 필드 추가. 현재는 무영향

#### F4-2: FE `scanStore.wireSocket()` dormant (FE 협의 필요)
- `frontend/src/store/scanStore.js:62` 정의됨, 그러나 호출 코드 없음
- `scanApi.js` 코멘트에 "ship 시 ... + scanStore.wireSocket" 후속 작업 명시
- **F3-1과 묶어 FE 협의** — `SCAN_API_BACKEND_READY=true` + `scanStore.wireSocket()` 동시 활성화

### (나) 실행 점검 — 사용자 EC2 수행

```bash
# DCA → BE /scan/state 푸시 빈도
docker logs --tail 1000 backend 2>&1 | grep "POST /api/v1/internal/scan/state"
# 기대: 자동 흐름 작동 시 다수 (carrier당 6단계: accepted→moving→scanning→analyzing→finished)

# DCA → BE /scan/result 푸시 빈도
docker logs --tail 1000 backend 2>&1 | grep "POST /api/v1/internal/scan/result"

# Socket.io emit 로그
docker logs --tail 1000 backend 2>&1 | grep "scan_state emit\|sio.emit"
```

## 10. flow 5 — scan 이미지 업로드

### 검증 범위
| 측 | 파일 |
|---|---|
| DCA | `onpremise/embedded/device_control_api/app/services/backend_client.py` (`upload_scan_image`), `motion_service.py:75-185` |
| BE | `backend/app/api/v1/internal.py:82-129` (`upload_scan_image`), `repositories/inventory_repo.py` (`insert_image_asset`) |

### (가) 문서 정합 — 완료

| 필드 | DCA 송신 (form) | BE 수신 |
|---|---|---|
| `site_id` | str | str ✓ |
| `section_id` | str (`str(section_id)`) | `str \| None` ✓ |
| `frame_id` | str (`str(frame_id)`) | `int \| None` (FastAPI Form 자동 변환) ✓ |
| `captured_at` | ISO string | `datetime \| None` ✓ |
| `file` | JPEG multipart | `UploadFile` ✓ |

S3 key naming 일관 — `scan-images/{scan_id}/section{section_id}/frame{frame_id}_{uid}.{ext}`. DCA가 항상 section_id, frame_id 전송하므로 fallback key 미트리거.

fire-and-forget 패턴 — HTTP 실패해도 SSS 호출과 스캔 흐름 무관. 안전.

### 발견 사항
없음. flow 5는 비교적 단순하고 contract가 명확하게 일치.

### (나) 실행 점검 — 사용자 EC2 수행

```bash
# BE 이미지 업로드 받은 빈도
docker logs --tail 1000 backend 2>&1 | grep "POST /api/v1/internal/scan/.*image"

# S3 asset 저장 확인 (MongoDB image_assets)
docker exec mongodb mongosh aura --eval 'db.image_assets.countDocuments({asset_type: "scan"})'
```

## 11. flow 6 — inventory 조회

### 검증 범위
| 측 | 파일 |
|---|---|
| FE | `frontend/src/api/inventoryApi.js`, `components/inventory/*`, `components/zone/SectionDetailPage.js` |
| BE | `backend/app/api/v1/inventory.py`, `models/inventory.py` (`SectionDetailResponse`, `ScanSummary` 등) |

### (가) 문서 정합 — 완료 (중요 발견 1건)

#### endpoint 경로 정합 ✓
- FE 호출 path 모두 BE 정합 (12 endpoint)
- `fetchInventoryZones`는 mock 전용 헬퍼 — 실 모드에서는 stock 응답에서 derive

#### display_name 활용 ✓
- FE 광범위하게 `displayName` 사용 (`toCamel` 변환). Q-10 정합

### 발견 사항

#### F6-1: BE `scan_summary` nested vs FE 평탄 접근 🚨

**위치**
- BE `models/inventory.py:ScanSummary`: `section_total_quantity / identified_quantity / unknown_quantity / last_scan_at / scan_delta` (`SectionDetailResponse.scan_summary: ScanSummary | None`)
- FE `components/zone/SectionDetailPage.js:343-368`: `detail.sectionTotalQuantity`, `detail.identifiedQuantity`, `detail.unknownQuantity`, `detail.lastScanAt`, `detail.deltaVsPrevScan`

**구조 차이**

| 필드 | BE 응답 (camelCase 변환 후) | FE 접근 |
|---|---|---|
| 총수량 | `scanSummary.sectionTotalQuantity` | `detail.sectionTotalQuantity` ❌ |
| 식별량 | `scanSummary.identifiedQuantity` | `detail.identifiedQuantity` ❌ |
| unknown | `scanSummary.unknownQuantity` | `detail.unknownQuantity` ❌ |
| last scan | `scanSummary.lastScanAt` | `detail.lastScanAt` ❌ |
| delta | `scanSummary.scanDelta` | `detail.deltaVsPrevScan` ❌ (**명명도 다름**) |

**영향**
- 운영 시 SectionDetailPage의 모든 scan 요약 필드가 undefined → 0으로 fallback (`(v ?? 0)`)
- 사용자에게는 "스캔 안 됨" 같은 잘못된 정보 노출

**원인 추정**
- FE Q-2 협의 시 평탄형(옵션 A) 기대
- BE 구현 시 nested(`ScanSummary` 객체) 채택
- 협의 시점 명세 검증 누락

**해결 옵션**
| | 방안 | 영향 |
|---|---|---|
| (a) FE 변경 | `detail.scanSummary.sectionTotalQuantity` 접근, `deltaVsPrevScan` → `scanDelta` 명명 정합 | FE 권한 X — 협의 필요 |
| (b) **BE 평탄화** ⭐ | `SectionDetailResponse`에 5 필드 직접 추가 (또는 `ScanSummary` 분해). FE는 무변경 | BE 자유 권한, FE 즉시 작동 |
| (c) BE 이중 응답 | nested + 평탄 양쪽 노출 (`scan_summary` 유지 + 평탄 추가) | 중복 필드 — 권장 X |

추천: **(b)** — BE가 평탄화, `scan_delta` 필드명도 FE의 `deltaVsPrevScan`에 맞춰 검토. 또는 FE의 `deltaVsPrevScan`을 `scanDelta`로 변경하면 FE 측 협의 필요 → 사용자 결정.

**별도 plan 분리**: F6-1은 단일 도메인(inventory) 변경이라 audit plan 내 fix commit으로 통합하거나 짧은 plan 신설 가능. 추천 — fix commit 통합.

### (나) 실행 점검 — 사용자 EC2 수행

```bash
# Section detail 응답에서 scan_summary 구조 확인
curl -H "Authorization: Bearer $TOKEN" \
  https://<도메인>/api/v1/inventory/zones/<zone_id>/sections/<section_id> | jq '.data | keys'
# 기대: scan_summary 객체 키 노출
# FE 운영 시 SectionDetailPage 화면이 "0/0/0"으로 표시되는지 확인
```

## 12. flow 7 — 인증·권한

### 검증 범위
| 측 | 파일 |
|---|---|
| FE | `frontend/src/store/authStore.js`, `components/account/AccountProfilePage.js` |
| BE | `backend/app/api/v1/auth.py`, `models/auth.py` (`LoginResponse`, `MeResponse`, `AccessScope`, `PasswordResetRequestResponse`) |

### (가) 문서 정합 — 완료

#### POST /auth/login
- BE `LoginResponse(access_token, token_type, expires_in, is_first_login)`
- FE `authStore.js:169`: `{accessToken, tokenType, expiresIn, isFirstLogin}` (camelCase) ✓

#### GET /auth/me
- BE `MeResponse(user: UserMe, access_scope: AccessScope)`
- FE 매핑: `state.user`, `state.accessScope` ✓
- **AccessScope 7 필드(siteId, customerIds, customerNames, regionIds, regionNames, warehouseIds, warehouseNames, zoneIds) — FE `AccountProfilePage.js`가 정확히 사용**. PR 4-1 모델 보강이 FE 형태와 정합

#### POST /auth/password-reset-requests
- BE `PasswordResetRequestResponse(request_id, submitted_at)`
- FE: `requestId`, `submittedAt` ✓

### 발견 사항
없음. PR 4-1의 AccessScope 모델 보강이 FE 실제 사용과 매칭됐다는 점이 검증됨.

### (나) 실행 점검 — 사용자 EC2 수행

```bash
# 로그인 후 /auth/me 응답에 7 필드 모두 노출 확인
curl -H "Authorization: Bearer $TOKEN" https://<도메인>/api/v1/auth/me \
  | jq '.data.access_scope | keys'
# 기대: customer_ids, customer_names, region_ids, region_names, warehouse_ids, warehouse_names, site_id, site_name, zone_ids
```

## 13. 종료 조건

- 7 flow 전부 ✅
- 발견된 모든 코드 수정 항목이 별도 plan 또는 ADR로 승격
- docs/project/* 갱신 (인수인계 가이드 등)
- 본 plan 폐기 (정합 작업 완료 — 검증 자체는 일회성)
