# SSS 컨트랙트 정합 점검 및 적용 계획

> 작성일: 2026-05-19
> 상태: 협의 중 (코드 변경 전)
> 관련 문서: [docs/api/sss/external_api.md](../api/sss/external_api.md), [scan_image_upload_dca.md](scan_image_upload_dca.md)

## 1. 배경

SSS(외부 기업 분석 서버) API를 우리 측 호출자(DCA) 관점에서 [docs/api/sss/external_api.md](../api/sss/external_api.md)로 1차 문서화했다.

문서화 과정에서 확인된 사실들과, 이로 인해 우리 시스템(BE/DCA/계획 중인 S3 업로드)에 적용/확인해야 할 작업들을 본 문서에 정리한다.

## 2. 확인된 사실 (재정리)

1. SSS 엔드포인트는 `/analyze/overview`, `/analyze/retry` **두 개뿐**이다. 그 외 motion·set-position 류는 SSS가 아니라 DCA·jetson 내부 (ADR-031 결과).
2. SSS의 form 인터페이스에서 `scan_id`, `section_id`, `frame_id` 등 식별자가 **string으로 정의**되어 있다. DCA는 내부적으로 int를 보유하고 `str()` 캐스팅 후 전송.
3. SSS는 **echo 방식** — 응답 JSON의 `scan_id`/`section_id`/`frame_id`는 우리가 보낸 값을 그대로 돌려준다. SSS 자체 카운터는 없다.
4. SSS는 **`sku_id`를 반환하지 않는다.** DCA가 `barcode → sku_id` 매핑을 별도 수행한다.
5. SSS 응답은 v1(`items`만)과 v2(`confirmed_items`/`pending_items`/`retry_items`/`skipped_items`) 두 형식이 공존한다. DCA가 자동 분기.
6. `next_action` 집합에 `NEXT_AREA`는 코드에는 매핑되어 있지만, [result.md](result.md) W5에 따르면 기업 측 실사용 여부 미확인 상태.

## 3. 정합성 이슈와 조치

### 이슈 A. section_id 타입 표면화
- **상황**: SSS 인터페이스는 string, DB/DCA 내부는 int. DCA가 매번 `str()` 캐스팅.
- **위험도**: 낮음. 변환 로직이 한 곳(`analysis_server_real.py:77, 128`)에 집중되어 있고, 응답 측은 pydantic validator(`analysis.py:86-93`)가 보정.
- **조치**: 변경 없음. 문서에 "외부 인터페이스는 string, 내부는 int — 경계에서 변환"이라고 명시해둠 ([docs/api/sss/external_api.md §6](../api/sss/external_api.md)).

### 이슈 B. frame_id 카운터 출처
- **상황**: DCA가 1부터 매기는 단일 카운터를 사용. SSS는 echo만 함.
- **위험도**: 없음 (DCA가 단독 소스).
- **조치**: scan_image_upload_dca.md의 S3 key 포맷(`frame{frame_id}`)을 **DCA 카운터 그대로** 사용 — 확정. 별도 변경 없음.

### 이슈 C. NEXT_AREA 실사용 미확인
- **상황**: 코드에는 `_XY_ACTIONS`에 포함(`scan_queue.py:28-31`), `_XY_ACTION_TO_DIR`에서 `+x` 방향으로 매핑(`scan_queue.py:32-40`).
- **위험도**: 낮음. 사용되지 않으면 죽은 분기일 뿐. 사용되더라도 동작은 함.
- **조치**: 기업 측에 실사용 여부 문의 — 외부 의존 [result.md W5]. 본 plan 범위 밖.

### 이슈 D. sku_id 매핑 책임이 DCA에 있음
- **상황**: DCA가 `site_config.lookup_sku_by_barcode("", item.barcode)`로 SKU 매핑 수행(`motion_service.py:260-262`).
- **위험도**: 낮음. 정상 설계 — SSS는 바코드 파싱만, 도메인 매핑은 우리.
- **조치**: 변경 없음. 문서에 명시 ([docs/api/sss/external_api.md §6](../api/sss/external_api.md)).

## 4. S3 이미지 업로드 plan에 미치는 영향

[scan_image_upload_dca.md](scan_image_upload_dca.md)와 본 문서의 관계를 정리한다.

| 항목 | 이전 plan | SSS 문서화 후 |
|---|---|---|
| 업로드 주체 | DCA | 변경 없음 (DCA가 SSS에도 같은 이미지 보내므로 한 번에 두 곳으로 fire-and-forget) |
| `scan_id` | path param | 변경 없음 (int) |
| `frame_id` | form 필드 추가 (option-α) | 변경 없음 — DCA 카운터 1-based 그대로 |
| `section_id` 포함 여부 | (가) S3 key에 끼워넣기 | **권장: (가) 채택, key 포맷 확정** |
| S3 key 포맷 | `scan-images/{scan_id}/frame{frame_id}_{uuid}.jpg` | `scan-images/{scan_id}/section{section_id}/frame{frame_id}_{uuid}.jpg` |
| section_id 타입 | 미정 | DCA가 SSS에 보내는 그대로 string으로 BE에도 전송. BE는 form `section_id: str` 수용 |
| image_assets DDL | 변경 없음 | 변경 없음 (section_id는 S3 key에만 포함, DB 컬럼은 추후 필요 시 추가) |

scan_image_upload_dca.md의 결정사항 2-3 (S3 key 포맷)이 다음과 같이 갱신되어야 한다:

```
scan-images/{scan_id}/section{section_id}/frame{frame_id}_{uuid}.{ext}
```

→ [scan_image_upload_dca.md](scan_image_upload_dca.md) 본문 보강 필요 (별도 커밋).

## 5. 우리 측 작업 항목

### 5-1. 문서화 (이번 커밋에서 완료)
- [x] `docs/api/sss/external_api.md` 작성
- [x] `docs/api/sss/samples/` 응답 샘플 3종 정리
- [x] `onpremise/embedded/device_control_api/docs/sss_api.md` 포인터 추가

### 5-2. 후속 — scan_image_upload_dca.md 보강
- [x] S3 key 포맷에 `section{section_id}` 추가
- [x] form 필드 목록에 `section_id: str` 추가
- [x] DCA가 SSS·BE 양쪽에 동일 이미지를 보낼 때 식별자(`scan_id`/`section_id`/`frame_id`) 통일성 명시

> 보강 결과는 [`scan_image_upload_dca.md`](scan_image_upload_dca.md)에 반영. 추가로 RETRY 분기 코드 정합 작업이 [`scan_queue_retry_branch_alignment.md`](scan_queue_retry_branch_alignment.md)로 분리됨.

### 5-3. 후속 — 외부 확인 필요 (별도 작업 아님, 정보 요청)
- [ ] NEXT_AREA 실사용 여부 기업 측 문의 (result.md W5)
- [ ] SSS 측에 인증 도입 가능 여부 문의 (현재 인증 없음 — 내부망 가정)
- [ ] SSS 응답 타임아웃 SLA 합의 (현재 60초 클라이언트 측 타임아웃만 존재)

### 5-4. 검증
- [ ] `docs/api/sss/external_api.md`와 실제 코드(`analysis_server_real.py`, `motion_service.py`, `analysis.py`)의 필드 표가 일치하는지 PR 리뷰 시 재확인
- [ ] 샘플 JSON 3종이 현재 `AnalysisResponse` pydantic 모델로 파싱되는지 단위 테스트 1건 추가 권장 (회귀 방지)

## 6. 비고

- 본 문서는 ADR로 승격하지 않는다 — 외부 API 스펙 문서화 + 후속 작업 메모이지 설계 결정이 아님.
- 향후 SSS 컨트랙트가 v3 등으로 변경되면 본 문서·`docs/api/sss/external_api.md`·`AnalysisResponse` 셋을 함께 갱신.
- 기업 측이 공식 API 명세 문서를 발행할 경우 본 문서는 "우리 측 호출 메모"로 격하되고 정본은 그쪽이 된다.
