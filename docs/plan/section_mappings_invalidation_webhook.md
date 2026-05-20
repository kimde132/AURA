# section_mappings 캐시 무효화 webhook 도입 협의안

> 작성일: 2026-05-19
> 상태: 협의 중 (코드 변경 전, 합의 후 ADR 승격 예정)
> 관련 ADR: ADR-027, ADR-029, ADR-034 (calibration sync 구조)

## 1. 배경

### 현재 동작
- BE `POST /internal/ai/settings-sync` 응답에는 `section_mappings: [{section_code, section_id, section_no}, ...]`가 포함된다 (`backend/app/api/v1/internal.py:397-408`).
- AI는 이를 `DeviceControlClient.settings_cache.section_mappings`에 `{"S-1": 1, "S-2": 2, ...}` 형태로 저장한다 (`onpremise/ai/api/device_control.py:102-119`).
- AI가 DCA `POST /scan-queue` 호출 시 `section_code → section_id` 변환이 필요하다. 혹은 `section_code` 그대로 쓰는 것을 권한다.

> 참고: 현재 시드 데이터에서는 `section_id == section_no == "S-N"의 N`이 모두 일치하는 **삼중 일치 가정** 위에서 우연히 동작하고 있다. seed/마이그레이션 작업 시 이 암묵적 계약이 깨지지 않도록 유지해야 하며, 깨질 가능성이 보이면 본 webhook 도입 + 캐시 사용을 우선 적용한다.

### 문제
- 현재 AI의 `map_section_codes` → `build_scan_sections` → `section_code_to_scan_id`는 캐시를 **사용하지 않고** 정규식으로 `S-N`의 N만 추출한다 (`device_control.py:214-215, 454-468, 471-483`).
- 코드 주석도 이를 인지하고 있으며, "DB의 `section_id`가 `S-N`의 N과 같다"는 가정 위에서만 동작한다 (`device_control.py:455-459`).
- DB section_id 발급 정책이 바뀌거나 zone이 둘 이상이 되면 **잘못된 섹션으로 plotter가 이동**할 수 있다.

### 보조 문제
- `ai/docs/ai_api_spec_final_2.md:322`에 "settings 변경 시 → BE가 AI로 webhook push → 캐시 갱신"이 명시되어 있으나, AI 측 수신 엔드포인트는 아직 없다.
- 부팅 직후 settings-sync가 실패하면 캐시는 비어있고, 이후 자동 재동기화 트리거도 없다.

## 2. 목표

1. AI가 `scan-queue` 호출 시 항상 **현재 BE/DB 기준의 정확한 `section_id`**를 사용한다.
2. BE가 `sections` 테이블을 갱신했을 때 AI 캐시가 일정 시간 안에 자동 반영된다.
3. 운영자 수동 개입 없이 동작한다.

## 3. 합의 필요 항목 (정책)

코드 변경 전에 다음만 확정되면 됩니다.

| # | 항목 | 옵션 / 디폴트 |
|---|---|---|
| P1 | webhook 엔드포인트 경로/포트 | AI 컨테이너에 신규 FastAPI 라우터 추가. 디폴트: `POST http://<ai-host>:<ai-port>/internal/cache-invalidate` |
| P2 | 인증 방식 | 온프레미스 내부망 가정. 1단계는 공유 시크릿 헤더 `X-Internal-Token`(.env). mTLS는 추후 |
| P3 | webhook payload 범위 | (a) 전체 무효화 신호만 보내고 AI가 settings-sync 재호출 / (b) 변경된 mappings를 payload에 포함. **(a) 권장**: 단순하고 BE 책임 최소 |
| P4 | BE에서 webhook을 쏘는 트리거 | sections CRUD 성공 직후. 비동기 fire-and-forget. 실패 시 BE 요청 자체는 성공 처리 |
| P5 | AI 측 fallback (webhook 미수신/유실 대비) | `map_section_codes`에서 캐시 미스 발생 시 (i) `sync_settings()` 1회 재시도, (ii) 여전히 미스면 기존 정규식 fallback + WARN |
| P6 | 다중 AI 인스턴스 대응 | 현재 1대 가정. 향후 다대일 되면 BE가 `site_id+camera_id`별 webhook URL 레지스트리 보유 |
| P7 | site_id/camera_id 스코프 | BE는 webhook 호출 시 `site_id, camera_id`를 함께 전달. AI는 자기 인스턴스와 일치할 때만 처리 |

### 권장 디폴트 요약
- P3: (a) "변경 발생" 신호만 전송. AI가 받아서 `sync_settings()` 호출 → 응답으로 캐시 통째로 교체.
- P5: 캐시 미스 → 즉시 재동기화 → 그래도 미스면 fallback + 메트릭 카운트.

위 7개 모두 디폴트로 가도 큰 결정 사항은 없습니다. 사용자가 별도 의견 없으면 디폴트 채택.

## 4. 인터페이스 정의 (디폴트 P3=(a) 기준)

### 4-1. BE → AI webhook
```
POST {AI_INTERNAL_URL}/internal/cache-invalidate
X-Internal-Token: <shared secret>
Content-Type: application/json

{
  "site_id": "site-001",
  "camera_id": "camera-001",
  "reason": "sections.updated",        // sections.created | sections.updated | sections.deleted | manual
  "changed_at": "2026-05-19T12:34:56Z"
}
```
응답:
```
202 Accepted
{ "accepted": true }
```
- AI는 즉시 202 응답. 실제 `sync_settings()`는 백그라운드에서 실행.
- 타임아웃: 2초.
- 실패해도 BE는 fire-and-forget (sections CRUD 자체는 성공).

### 4-2. AI → BE settings-sync (기존 재사용, 변경 없음)
- `POST /api/v1/internal/ai/settings-sync` (ADR-034 그대로).
- webhook 수신 시 AI가 한 번 더 호출 → 응답의 `section_mappings`로 캐시 교체.

### 4-3. AI 캐시 사용 경로 (변경)
- `DeviceControlClient.map_section_codes`가 캐시(`settings_cache.section_mappings`) **우선 조회**.
- 미스 시 fallback 흐름 (P5 참조).

## 5. 각자 할 일

### 5-1. BE (백엔드)
1. **webhook 송신 클라이언트 추가** — `backend/app/services/` 아래에 `ai_webhook.py`(가칭). 함수 `notify_cache_invalidate(site_id, camera_id, reason)`. 비동기, fire-and-forget, 3초 타임아웃, 실패는 WARN 로깅만.
2. **sections CRUD 핸들러에서 호출** — sections를 변경하는 모든 경로 (생성/수정/삭제/활성화 토글) 마지막에 `notify_cache_invalidate` 호출.
   - 호출 위치 후보: `backend/app/services/`의 sections 관련 서비스. (sections 라우터 확인 필요)
3. **환경변수 추가**
   - `AI_INTERNAL_URL` (예: `http://ai:8002`)
   - `AI_INTERNAL_TOKEN` (공유 시크릿)
   - `.env.example`과 `backend/.env.example` 갱신.
4. **테스트**
   - sections CRUD 호출 후 webhook이 1회 발사되는지 단위 테스트 (httpx mock).
   - webhook 실패 시 CRUD 자체는 성공 응답하는지 확인.

영향 파일 (예상):
- `backend/app/services/ai_webhook.py` (신규)
- `backend/app/services/sections_service.py` 또는 sections CRUD가 있는 서비스 (호출 1줄 추가)
- `backend/app/core/config.py` (env 2개)
- `backend/.env.example`, `.env.example`

### 5-2. AI (분석 서버)
1. **webhook 수신 FastAPI 라우터 신설** — AI 서버에 현재 FastAPI 라우터가 없으면 신규 도입 필요. 있으면 `POST /internal/cache-invalidate` 추가.
   - 인증: `X-Internal-Token` 헤더 검증.
   - 즉시 202 응답 후 백그라운드 task로 `device_control_client.sync_settings()` 실행.
   - `site_id/camera_id` 검증: 자기 인스턴스와 다르면 무시 + WARN.
2. **`map_section_codes` 변경** — `onpremise/ai/api/device_control.py:214-215`을 캐시 우선 조회 + 미스 fallback 로직으로 교체 (이전 회의에서 합의한 패턴).
3. **fallback 정책 구현** — 캐시 미스 시 `sync_settings()` 1회 재호출 후 재조회, 그래도 미스면 정규식 fallback + WARN.
4. **메트릭 추가 (선택)** — `onpremise/ai/monitoring/metrics.py`에 `section_mapping_cache_miss_total`, `section_mapping_cache_resync_total` 카운터.
5. **환경변수 추가**
   - `INTERNAL_TOKEN` (BE와 동일한 시크릿)
   - `AI_INTERNAL_PORT` (webhook 수신 포트)
   - `onpremise/ai/.env.example` 갱신.
6. **테스트**
   - `map_section_codes` 단위 테스트 3종: (1) 캐시 명중 (2) 캐시 미스 → re-sync 후 명중 (3) 모두 실패 → fallback.
   - webhook 핸들러 단위 테스트: 토큰 누락 시 401, 정상 시 202 + 백그라운드 sync 호출.

영향 파일 (예상):
- `onpremise/ai/api/internal_webhook.py` (신규) 또는 기존 FastAPI 진입점에 라우터 추가
- `onpremise/ai/api/device_control.py` (`map_section_codes`)
- `onpremise/ai/config/settings.py` (env 2개)
- `onpremise/ai/monitoring/metrics.py` (선택, 카운터 2개)
- `onpremise/ai/.env.example`

### 5-3. DCA / FE / 인프라
- **DCA**: 변경 없음. DCA는 이미 `sections: list[int]`만 받아 그대로 plotter 이동에 사용하므로, AI의 변환 정확도 향상이 곧 DCA의 신뢰성 향상.
- **FE**: 변경 없음.
- **인프라**:
  - `docker-compose.yml`: AI 컨테이너에 webhook 수신 포트 노출 (내부 네트워크면 expose만, 외부 노출 없음).
  - BE → AI 호스트명: docker-compose 서비스명(`ai`) 사용. 공유 `.env`에 `AI_INTERNAL_URL=http://ai:<port>`.
  - 공유 시크릿: 루트 `.env`에 `AI_INTERNAL_TOKEN` 한 번 정의 후 BE/AI 양쪽에서 참조.

## 6. 에러·재시도·관측

- BE→AI webhook 실패: BE는 재시도하지 않음. AI의 부팅 시 settings-sync + 캐시 미스 시 re-sync가 안전망이므로 일시적 유실은 다음 scan-queue에서 자동 회복.
- AI re-sync 실패: 캐시 유지 (이전 값). fallback 정규식이 최종 안전망.
- 관측 지표 (Prometheus 권장):
  - `section_mapping_cache_miss_total` — 0이 정상. 증가 시 webhook 유실 의심.
  - `section_mapping_cache_resync_total` — webhook 수신 횟수와 비교해 누락 추적.
  - `ai_webhook_invalidate_failed_total` — BE 측 카운터.

## 7. 검증 시나리오

- **V1**: BE에서 sections 신규 추가 → AI 로그에서 cache-invalidate 수신 + sync_settings 1회 호출 확인 → 새 section_code로 scan-queue 발사 시 정확한 section_id로 변환되는지 확인.
- **V2**: BE → AI webhook을 의도적으로 막은 상태에서 sections 갱신 후 scan-queue 발사 → AI가 캐시 미스 감지 → re-sync → 정상 변환 + WARN 로그.
- **V3**: BE-AI 모두 정상이고 캐시도 정상인 상태에서 scan-queue 100회 발사 → cache_miss=0, resync=0 확인.

## 8. 후속 처리

- 본 협의안 합의 시 ADR로 승격 (ADR-037 또는 차기 번호).
- ADR-034 본문에 "캐시 무효화는 ADR-XXX 참조" 한 줄 추가.
- `ai/docs/ai_api_spec_final_2.md`의 webhook 언급 부분을 본 문서 또는 ADR로 링크 갱신.

## 9. 비고

- 본 문서에 적힌 디폴트(P1~P7)에 별도 이견 없으면 그대로 채택. 합의 후 코드 변경은 BE 1파일 신규 + sections 서비스 1줄, AI 1파일 신규 + device_control.py 1함수 교체 수준으로 종료될 것으로 예상.
