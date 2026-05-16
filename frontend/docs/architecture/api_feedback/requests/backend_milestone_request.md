# Backend 마일스톤 협의 요청

> **작성**: 2026-05-16, Frontend (BK)
> **전달 대상**: Backend 담당자
> **회신 권장 일정**: 2026-05-17 (Day 1) 정도면 일정 맞춰 진행하기 좋을 것 같습니다 (마일스톤 일정상)
> **목적**: Frontend MVP 진입을 위해 확인 부탁드리는 항목 2건 정리
>
> 본 문서는 기존 협의 자료 중 **이번 마일스톤 전에 확인이 필요한 항목만 추려서** 합본한 단일 요청서입니다. 나머지 협의 항목은 마일스톤 종료 후 별도로 정리해서 전달드릴 예정입니다.
>
> **출처 (참고용)**:
> - [../post_mvp_backlog.md (이전 §0.1)](../post_mvp_backlog.md) — `/scope/zones` 500 에러 원인 분석 자료
> - 자체 조사 (backend `alert_jobs.py` / `internal_service.py` / `ADR-024` 기반) — snapshot 협의 부분

---

## 1. 진척 요약

| 항목 | 우선순위 | Frontend 측 영향 | 예상 작업량 (추정) |
|---|---|---|---|
| §2. `GET /scope/zones` 500 에러 | 🟡 가능한 한 빨리 | 실 API 검증 진행에 영향 | 쿼리 2~3개 수정 (참고용 SQL 본문 첨부) |
| §3. Inventory event snapshot 미리보기 (Recent Events eye 버튼) | 🟢 회신 받는 대로 | 03-3 Section Detail eye 버튼이 현재 비활성 상태 | endpoint 1개 신설 또는 schema 결정 |

---

## 2. `GET /scope/zones` 500 에러 — 확인 부탁드립니다

### 2.1 재현 순서

```
1) POST /auth/login 으로 admin 로그인
2) Swagger 'Authorize'에 Bearer <access_token> 입력
3) GET /scope/zones 실행
```

### 2.2 실제 에러

```text
sqlalchemy.exc.OperationalError: (pymysql.err.OperationalError)
(1054, "Unknown column 'site_id' in 'where clause'")

[SQL:
    SELECT zone_id, COUNT(*) AS cnt
    FROM sections
    WHERE site_id = %s AND is_active = TRUE
    GROUP BY zone_id
]
[parameters: ('site-001',)]
```

### 2.3 원인 (frontend 조사 결과)

현재 backend 쿼리는 `sections.site_id` 컬럼을 참조하고 있는데, 로컬 DDL 기준 `sections` 테이블에는 `site_id`가 없고 `zone_id`만 있는 것으로 보입니다. `site_id`는 `zones` 테이블에 있어 `sections -> zones` 조인을 통해 필터링하는 형태가 자연스러울 것 같습니다.

- DDL 기준: `infra/mysql/init/01_ddl.sql`
- `sections`: `section_id`, `section_name`, `section_code`, `section_no`, `zone_id`, `plotter_id`, 좌표 컬럼, `camera_id`, `is_active`, timestamp
- `zones`: `zone_id`, `site_id`, `zone_name` 등

제가 잘못 본 부분이 있다면 알려주세요.

### 2.4 영향 받는 frontend 작업

`GET /scope/zones`가 응답해야 frontend 화면들의 실 API 검증을 이어갈 수 있어, 가능한 한 빨리 확인 부탁드립니다. `sections`를 `s.site_id` 기준으로 조회하는 다른 inventory section 관련 쿼리에서도 같은 패턴이 있을 수 있어 함께 봐주시면 좋을 것 같습니다.

### 2.5 추정 영향 코드 경로

- `backend/app/repositories/scope_repo.py`
  - `find_section_counts_by_zone()`
- `backend/app/repositories/inventory_repo.py`
  - `find_sections()`
  - `find_sections_by_zone()`

### 2.6 참고용 SQL (방향 제안)

`sections`에 중복 `site_id` 컬럼을 추가하는 방향보다는, 현재 스키마에 맞춰 `zones` 조인으로 가는 것이 부담이 적을 것 같습니다 — section의 site는 `sections.zone_id -> zones.site_id`로 유도되는 구조라서요. 다음은 단순 참고용입니다.

```sql
-- find_section_counts_by_zone (참고)
SELECT s.zone_id, COUNT(*) AS cnt
FROM sections s
JOIN zones z ON z.zone_id = s.zone_id
WHERE z.site_id = :site_id
  AND s.is_active = TRUE
GROUP BY s.zone_id;
```

inventory section 조회도 비슷한 패턴일 것 같습니다.

```sql
-- find_sections (참고)
SELECT s.section_id, s.section_name,
       s.zone_id, z.zone_name
FROM sections s
JOIN zones z ON z.zone_id = s.zone_id
WHERE z.site_id = :site_id
  AND s.is_active = TRUE
ORDER BY s.section_name;
```

`find_sections_by_zone()` 은 `z.site_id = :site_id`와 `s.zone_id = :zone_id` 두 조건 조합으로 가능할 것 같습니다.

### 2.7 Frontend 측 흐름

브라우저에서는 `http://localhost:3000` 기준 CORS 메시지처럼 보일 수 있는데, 실제 1차 원인은 backend 500입니다. `/scope/zones`가 정상 응답하면 이후 Swagger seed 검증을 capacity settings → inventory stock 순으로 이어갈 예정입니다.

---

## 3. Inventory event snapshot 미리보기 — Section Detail eye 버튼

### 3.1 배경 — Frontend 설계 vs Backend 현재 상태

03-3 Section Detail의 Recent Section Events 표 Action 컬럼에 eye(visibility) 아이콘이 있습니다. 현재 frontend는 이 버튼을 클릭해도 동작이 없는 비활성 상태입니다. 원래 의도는 **해당 이벤트 시점의 카메라 촬영 이미지를 모달로 보여주는 것**입니다.

운영자가 "왜 이 시점에 수량이 변했지?" 라는 의문을 시각적으로 확인할 수 있는 운영 도구로 frontend 설계 단계부터 가정한 기능이라, 협의 부탁드립니다.

**Frontend 설계 기준** ([page_feature_outline.md](../../../specs/page_feature_outline.md) §):
- Recent Stock Events: "근거 사진 1장 + motion 설명 + before/after qty 요약" 명시 (MVP 범위)
- Section / Section Detail / Alert 상세 모두 row 클릭 → snapshot 상세 모달 흐름

즉 frontend 설계는 **모든 inventory event 마다 snapshot 1장 가정**입니다.

### 3.2 Backend 현재 상태 (Frontend 조사 결과)

| 항목 | 상태 | 출처 |
|---|---|---|
| `inventory_events.scan_id` 필드 | ✅ 이미 존재 | `internal_service.py:330, 402` |
| `image_assets` 테이블 (S3 URL 저장) | ✅ DDL 정의됨 | `infra/mysql/init/01_ddl.sql:247-261` |
| `image_assets` insert / query 코드 | ❌ 0건 | grep 결과 backend/app/ 어디서도 사용 없음 |
| S3 저장 흐름 결정 | ⏳ 미확정 | [ADR-016 §6](../../../../../docs/adr/adr_016_device_control_api.md) — "S3 업로드는 추후 추가 가능성. 위반 발생 시 증거 / AI 학습용 검토" |
| 분석 서버 응답에 image_url | ❌ 0건 | [ADR-024](../../../../../docs/adr/adr_024_analysis_server_pipeline.md) |

**요약**: DB schema에 `image_assets` 테이블이 미리 reserve 되어 있고 `s3_url VARCHAR(500)` 컬럼까지 있지만, 실제 image upload / S3 흐름 / 조회 endpoint는 아직 미구현 상태입니다 (ADR-016 §6 "미확정" 과 일관).

### 3.3 시나리오 3개 — 협의 부탁드립니다

Frontend 설계 의도와 backend ADR-016 §6 사이 차이가 있어 다음 3가지 시나리오 중 어느 쪽으로 갈지 backend 측 의견 부탁드립니다.

#### 시나리오 A — 모든 inventory event 마다 image (Frontend 설계 원안)

- 모든 `picking` / `replenishment` event 시점의 image를 S3에 저장
- Manual inbound (`scan_id=null`)는 image 없음
- **추정 backend 작업량 (frontend 추정 — 정확도 낮음)**:
  - S3 인프라 / boto3 / IAM / bucket 생성: 0.5~2일 (이미 인프라 있으면 ↓)
  - scan 처리 흐름에 upload 단계 추가 (`internal_service.py`): 반나절
  - 조회 endpoint 신설: 30분~1시간
  - 보존 정책 결정 + 테스트: 반나절
  - **총: 1.5~3일**
- 장점: frontend 설계 그대로 동작 / 모든 event에 image
- 단점: S3 비용 누적 / 보존 정책 부담 / 분석 서버 응답에 image_url 추가 협의 동반

#### 시나리오 B — 위반 / 이상 케이스에만 image (ADR-016 §6 와 정합)

- FEFO 위반 (`fefo_compliant=false`) / scan 실패 (`scan_logs`) 등 이상 case 만 image 저장
- 정상 picking / replenishment 는 image 없음
- **추정 backend 작업량**: 시나리오 A 의 절반 정도 (대상 event 수 적음, S3 비용 작음)
- 장점: ADR-016 §6 와 일치 / S3 비용 부담 ↓ / 운영 가치 가장 높은 케이스 우선
- 단점: frontend eye 버튼은 위반/이상 event row 에만 활성 — 일부 row 비활성

#### 시나리오 C — 이번 마일스톤 image 미제공

- 이번 마일스톤 범위에서 image 흐름 보류
- Frontend 가 eye 버튼 자체를 제거하거나 비활성 처리
- **backend 작업량 0**
- 장점: backend 부담 0 / 마일스톤 일정 안정
- 단점: frontend 설계 의도 일부 손실 (Recent Events 의 "근거 사진 1장" 가정 미충족)

### 3.4 Frontend 의견 — 시나리오 A 선호, 다만 B 도 수용 가능

Frontend 설계 원안은 시나리오 A 입니다. 다만:
- backend 작업량이 부담스러우면 **시나리오 B (위반/이상 케이스만)** 도 충분히 의미 있습니다 (실 운영에서 운영자가 가장 확인하고 싶은 케이스가 이상 case이기도 합니다)
- backend 측 진행이 어려우면 **시나리오 C** 도 받아들이겠습니다. frontend 가 eye 버튼 제거 또는 비활성 처리하겠습니다

### 3.5 만약 A 또는 B 결정 시 — endpoint 제안 (참고용)

`inventory_event.scan_id` 또는 `event_id` 를 키로 별도 endpoint 호출하는 형태가 자연스러울 것 같습니다. 응답 schema 예시:

```
GET /scan-sessions/{scan_id}/snapshots
또는 GET /inventory/events/{event_id}/snapshots

response 예시:
{
  "success": true,
  "data": {
    "snapshots": [
      {
        "url": "https://...",          // S3 URL (signed 또는 정적)
        "captured_at": "2026-05-16T14:20:01Z",
        "kind": "section_overview"     // section_overview | slot_zoom | retry
      }
    ]
  }
}
```

inventory_event list 응답에 URL 을 함께 내려주는 방식보다 별도 endpoint 가 응답 크기 / URL 만료 영향 면에서 운영상 편할 것 같다고 보지만, backend 측 컨벤션에 맞춰 조정 부탁드립니다.

### 3.6 Frontend 측 회신 전 진행 가능 작업

회신 전이라도 frontend가 미리 준비할 수 있는 부분:

- Recent Events row 에 `scan_id` / `detected_by` 필드 표시 준비
- eye 버튼을 `scan_id == null` (manual inbound 등) 일 때 비활성 분기
- 시나리오 B 결정 시: `fefo_compliant=false` event 에만 eye 버튼 활성 분기

회신 후 진행:
- snapshot 미리보기 모달 컴포넌트 신규
- API client 추가
- eye 버튼 click → modal open + lazy fetch

---

## 4. 회신 요청 정리

| § | 항목 | 회신 권장 시점 | Frontend 측 의존도 |
|---|---|---|---|
| §2 | `GET /scope/zones` 500 fix | 🟡 가능한 한 빨리 (Day 1 정도면 좋음) | 실 API 검증 전체 |
| §3.3 | 시나리오 A / B / C 중 선택 (image 범위 결정) | 🟢 Day 1~2 회신 부탁 | Section Detail eye 버튼 동작 분기 |
| §3.3 (A or B 결정 시) | 가능한 작업 ETA + 응답 형태(signed URL / 정적 URL) | 🟢 시나리오 결정 후 | 실 snapshot 데이터 |
| §3.2 | inventory_event 응답에 `scan_id` / `detected_by` 그대로 노출되는지 확인 | 🟢 Day 1~2 회신 부탁 | frontend 분기 처리 |

---

## 5. 후속

위 항목 외에 추가로 정리할 협의 사항이 더 있어, 이번 마일스톤 종료 후 별도로 정리해 전달드릴 예정입니다.

---

## 6. 작성자 주

이번 마일스톤 일정상 §2가 회신되면 frontend 실 API 검증을 이어갈 수 있어 가능한 한 빨리 확인 부탁드립니다.

§3은 frontend 설계 단계부터 Recent Events 의 "근거 사진 1장"으로 가정한 부분이라 backend 측 진행 의향을 확인하고 싶습니다. 다만 backend 작업 부담이 큰 시나리오라면 §3.3-B (위반/이상 케이스만) 또는 §3.3-C (이번 마일스톤 보류, frontend 측 버튼 제거) 도 충분히 수용 가능합니다.

회신 가능 ETA만 알려주셔도 frontend 일정 조정에 도움이 될 것 같습니다. 편하신 채널(Slack / Jira / 직접 등) 어디든 괜찮습니다.
