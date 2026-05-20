# Backend 협의 합의 — Event Snapshot + /scope/zones (Agreement)

> **합의 단일 진실 문서.** 아래 2개 원본을 합본·정합한 결과이며, 본 문서가 이후 단일 기준입니다.
> - 요청: `requests/backend_milestone_request.md` (2026-05-16, Frontend BK)
> - 회신: `requests/backend_milestone_response.md` (2026-05-17, Backend 강동휘)
>
> **명칭 주**: 원래 "milestone" 으로 불렀으나 "milestone" 은 시점 의미라 내용이 불명확하여, agreements/ 폴더 명명 관습(내용 도메인 기반)에 맞춰 본 문서로 재명명. 핵심은 §2 event snapshot, §1 scope/zones 500 은 부수 항목.

---

## 회신 요약

| § | 항목 | 상태 | 배포 |
|---|---|---|---|
| §1 | `GET /scope/zones` 500 | ✅ 수정 완료 (FE 분석 정확) | 2026-05-16 |
| §2 | snapshot 시나리오 | ✅ **시나리오 A 선택, 구현 완료** | 2026-05-16 |
| §2.x | `scan_id` / `detected_by` 노출 | ✅ 확인 완료 | — |

---

## 1. `GET /scope/zones` 500 — ✅ 해소

**요청 요지** (request §2): `sections.site_id` 컬럼 부재. `sections.zone_id → zones.zone_id → zones.site_id` JOIN 으로 필터 제안. 영향 메서드 3개 지목.

**회신** (response §2): ✅ 수정·배포(2026-05-16). FE 분석·제안 SQL 그대로 적용.

| 파일 | 메서드 | 변경 |
|---|---|---|
| `scope_repo.py` | `find_section_counts_by_zone()` | `JOIN zones z` + `WHERE z.site_id` |
| `inventory_repo.py` | `find_sections()` | `WHERE s.site_id` → `WHERE z.site_id` |
| `inventory_repo.py` | `find_sections_by_zone()` | 동일 |

**Frontend 액션**:
- **코드 변경 불필요** (backend 버그 수정). 실 API 모드에서 `/scope/zones` 정상 응답 **검증**만.
- 연계: `backend_api_audit_findings §2.4`(`/auth/me` 가 customer/region 노출)도 ✅ 반영됨 → `TopBar.js:89-98` 의 "customerIds==null → Site 단일 라벨" **임시 분기가 실 API 에서 더는 안 탐** → 실 API 검증 후 **임시 분기 제거 검토** (audit §2.4 가 "회신 후 제거" 명시한 항목).

---

## 2. Inventory event snapshot — ✅ 시나리오 A 확정·구현

**요청 요지** (request §3): 03-3 Section Detail Recent Events 의 eye 버튼 → 이벤트 시점 촬영 이미지 미리보기. 시나리오 A(모든 스캔 이벤트 이미지) / B(위반·이상만) / C(미제공) 중 협의 요청. FE 선호 = A, B/C 도 수용.

**회신** (response §3.3): ✅ **시나리오 A 선택, S3 + endpoint 구현·배포(2026-05-16)**.

### 2.1 구현된 backend 인프라

| 항목 | 값 |
|---|---|
| S3 버킷 | `aura-s302-media-storage` (`ap-northeast-2`) |
| 오브젝트 prefix | `scan-images/{scan_id}/{uuid}.{ext}` |
| 활용 테이블 | 기존 DDL `image_assets` 그대로 (스키마 변경 없음) |
| URL 방식 | **presigned URL (서명 만료 1시간)** — 정적 공개 URL 아님 |

**endpoint 2개**:
- `POST /internal/scan/{scan_id}/image` — **AI 서버 전용** (인증 없음, 네트워크 신뢰). multipart `file`/`site_id`/`captured_at`. → S3 업로드 + `image_assets` insert. **frontend 무관**.
- `GET /inventory/events/{event_id}/snapshots` — **Frontend 용 (JWT 필요)**. `event_id → scan_id → image_assets → presigned URL`. 응답:
  ```json
  { "success": true, "data": {
      "event_id": "evt_scan_abc123", "scan_id": 42,
      "snapshots": [ { "id": 1, "presigned_url": "https://...", "file_size_kb": 128, "captured_at": "2026-05-16T14:20:01Z" } ] } }
  ```

### 2.2 §2.x `scan_id` / `detected_by` 노출 (response §3.2)

| 필드 | 포함 | 값 |
|---|---|---|
| `detected_by` | **항상 포함** | 스캔=`"system"` / 수동=user_id |
| `scan_id` | **스캔 이벤트만** | 수동 이벤트(`manual_adjust`/`register_inbound`)는 null |

### 2.3 Frontend 액션 (work_plan 그룹 B-1)

**[2026-05-18 구현 완료]** §2 frontend 액션 1~4 전부 구현·MR 머지됨. 아래 표·체크리스트는 당시 계획이며 현재는 완료 상태(§3 체크리스트 갱신 참조).

~~현 상태: 03-3 SectionDetailPage 에 eye/snapshot UI **자체가 없음** (미구현). zoneApi 는 `/inventory/events` 만 호출. zoneMock recentEvents 에 `scan_id`/`detected_by` 없음.~~ ← stale (구현 전 기술)

| # | 작업 | 비고 |
|---|---|---|
| 1 | `zoneApi.fetchEventSnapshots(eventId)` 신설 | `GET /inventory/events/{event_id}/snapshots`. mock 동일 형태 |
| 2 | zoneMock recentEvents 에 `scan_id`·`detected_by` + snapshot mock | 스캔=scan_id 有/`"system"`, 수동=null/user |
| 3 | SectionDetailPage Recent Events 표 **eye 버튼** | **`scan_id == null` → disabled (필수)** — backend 명시 요청 |
| 4 | **snapshot 미리보기 모달** 컴포넌트 신규 | 클릭 시 **lazy fetch**(presigned 1h라 모달 오픈 시점 호출), `snapshots:[]` 면 "이미지 없음" 안전 표시 |
| 5 | (선택) `detected_by` 자동(`system`)/수동 구분 표시 | 필수 아님 — 선택적 UX |

**backend 추가 안내 반영**: ① 수동 이벤트에 snapshot 호출해도 `snapshots:[]` 안전 응답 → 방어 코드 단순 ② presigned URL 1시간 만료 → eager 금지, **모달 오픈 시 lazy fetch** 권장.

---

## 3. 합의 후 frontend TODO 체크리스트

- [ ] (§1) 실 API 모드 `/scope/zones`·`/auth/me` 정상 검증 → `TopBar.js:89-98` 임시 분기 제거 검토 *(실 API 검증 사안 — `pending §2.55` 와 묶임, 미완 유지)*
- [x] (§2) `zoneApi.fetchEventSnapshots(eventId)` + zoneMock `scan_id`/`detected_by`/snapshot — **완료**
- [x] (§2) SectionDetailPage Recent Events eye 버튼 (`scan_id==null` → 버튼 미표시 = 수동 간접신호) — **완료**
- [x] (§2) snapshot 미리보기 모달 신규 (`SnapshotModal.js`, lazy fetch + 빈 배열 안전) — **완료**
- [x] (§2, 선택) `detected_by` 자동/수동 명시 표시 — **C(생략) 결정** (work_plan §B-1.1): scan_id null→eye 미표시가 이미 "수동" 간접신호라 별도 라벨 불요. 미구현 확정

> **B-1 종결 (2026-05-18)**: §2 eye/snapshot = 구현 완료. detected_by 명시표시 = C 생략 확정. §1 실API 검증만 별도 잔여(`pending §2.55`). 본 합의의 frontend 작업 부분 클로즈.

---

## 4. 원본 처리

- 본 문서가 합의 단일 진실. 원본 `requests/backend_milestone_request.md` + `requests/backend_milestone_response.md` 는 본 문서로 흡수됨 → **원본 2개 삭제는 BK 수행** (audit findings 이동 패턴과 동일하게 BK 가 직접 정리).
- 후속 협의: response §"후속 협의 예정" — 이번 협의 종료 후 frontend 가 별도 정리·전달 예정 (backend 수신 후 검토).

## 변경 이력

| 일자 | 내용 | 작성자 |
|---|---|---|
| 2026-05-16 | 원본 요청 (scope/zones 500 + snapshot 시나리오 협의) | Frontend (BK) |
| 2026-05-17 | 원본 회신 (§1 ✅수정 / §2 ✅시나리오 A 구현 / §2.x ✅확인) | Backend (강동휘) |
| 2026-05-17 | request+response 합본 → agreement 단일화. frontend 액션(work_plan B-1) 도출. "milestone" → 내용 기반 재명명 | Frontend (BK) |
| 2026-05-18 | §2 eye/snapshot 구현 완료 반영(§2.3 stale 정정 + §3 체크리스트 [x]). detected_by = C(생략) 확정. B-1 frontend 부분 클로즈 | Frontend (BK) |
