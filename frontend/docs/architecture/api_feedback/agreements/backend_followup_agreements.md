# Backend 협의·확인 회신 (Backend → Frontend)

> Frontend의 `requests/backend_followup_request.md` (11개 Q) 회신.
> 작성: 2026-05-19, Backend.
> 구현 항목은 본 PR 내 코드 변경 + 단위 검증 완료. 회신만 항목은 의도/일정/방향 회신.

---

## 빠른 분류

| Q | 처리 결과 | 본 PR 변경 |
|---|---|---|
| Q-1 | 작성자 단독 후속 (운영 seed 작업) | 없음 |
| **Q-2** | ✅ **옵션 A 채택 — 구현 완료** | inventory_service / inventory_repo / scan_repo |
| Q-3 | 의도 회신 (현 설계 유지) | 없음 |
| **Q-4** | ✅ **구현 완료** | inventory_repo.find_sections* |
| Q-5 | 작성자 후속 (운영 1줄 insert 검증 예정) | 없음 |
| Q-6 | 후속 회차 분리 (`backend_device_api_agreements §4` 인지대로) | 없음 |
| Q-7 | 일정 회신 (MVP 데모 전 ship 완료 — 이미 머지) | 없음 |
| **Q-8** | ✅ **구현 완료** (+ 정규화 후속 회귀 1건 동반 정정) | scans.py |
| Q-9 | 인지·동의 (지금 액션 0) | 없음 |
| **Q-10** | ✅ **구현 완료** | inventory.py / inventory_service.get_events |
| Q-11 | 의견 회신 — 방안 B 선호 (구현은 별도 일정) | 없음 |

---

## 항목별 회신

### Q-1. customer/region seed (운영)

작성자 단독 영역으로 인지. dev/운영 EC2의 MySQL에 다음 seed가 후속 작업으로 들어갑니다:
- `customers` 1행 + `regions` 1행
- `users.customer_id` / `users.region_id`(없으면 `sites.region_id`) 연결

코드/스키마 변경 없음. seed 완료 시점에 별도 통지 → FE의 `auth_service.py:113` 분기로 4단계 breadcrumb 복원 자동 동작. 데모 비차단으로 인지하고 있어 ship 일정에 별도 부담 없이 진행.

### Q-2. scan 요약 4값 — ✅ 옵션 A로 구현

**선택**: 옵션 A — `GET /inventory/zones/{zone_id}/sections/{section_id}` 응답에 `scan_summary` 필드 포함.

**응답 시그니처**:
```jsonc
{
  // 기존 필드 …
  "scan_summary": {
    "section_total_quantity": 12,
    "identified_quantity": 11,
    "unknown_quantity": 1,
    "last_scan_at": "2026-05-19T03:20:00Z",
    "scan_delta": 3      // 직전 scan 대비 section_total_quantity 차이. 이전 scan 부재 시 null
  }
  // scan 이력 없는 섹션은 "scan_summary": null
}
```

**근거 데이터**: BE `scan_sessions` 컬렉션의 가장 최근 `status="FINISHED"` doc + 직전 1개. `internal_service.process_scan_result`가 이미 `section_total_quantity / identified_quantity / unknown_quantity / finished_at` 필드를 채우고 있어 신규 데이터 수집 없음.

**구현**:
- `inventory_repo.find_latest_section_scan_summary(site_id, section_id)` 신규
- `inventory_service.get_zone_section_detail`이 호출 + 응답에 포함
- (보조) `scan_repo.find_latest_finished_sessions_for_section(...)` 메서드도 같이 신설 (테스트·재사용용)

FE 측 mock-first 흐름은 유지하고 실 API 응답에 자동 정합됩니다.

### Q-3. 수동 보정 +정정 경로 — 의도 회신

`inventory_service.manual_adjust`의 `delta > 0` 거절은 **의도된 설계**. 이유:
- (+) 정정도 결국 새 batch 발생 — `expiry_date` 필수. 그게 없는 채로 SKU 총량만 +N 하면 ADR-044 batch 단위(`(section_id, sku_id, expiry_date)`) 정합 깨짐.
- `/inventory/inbound`는 expiry_date(또는 lot)을 받도록 설계되어 있어 +정정의 *유일한 정상 경로*.
- AI undercount 정정 시 운영자가 실사로 batch 라벨에서 `expiry_date` 확보한다는 전제 정합.

**FE 안내 문구**: "수량 증가는 New Inbound (유통기한 입력) 사용" 1줄 그대로 OK. 별도 경로(예: manual에 expiry 동반 +보정) 계획 없음 — inbound 겸용이 최종 설계.

### Q-4. section_code 응답 추가 — ✅ 구현 완료

`inventory_repo.find_sections` / `find_sections_by_zone` SELECT 컬럼에 `s.section_code` 추가. inventory_service의 두 응답에도 `section_code` 키 포함:
- `GET /inventory/zones/{zone_id}/sections` items[].section_code
- `GET /inventory/zones/{zone_id}/sections/{section_id}` 응답 section_code

운영 시 `section_code`가 `S-{section_id}` 패턴과 다른 *커스텀 값*으로 들어가면 자동 정합. FE 폴백(`'S-'+id`)도 그대로 두셔도 됩니다 — 응답에 값이 있으면 우선 사용되도록.

### Q-5. socket emit 1줄 검증

검증 자체는 **이번 PR 외 작성자 단독 후속**. 사용자가 운영 EC2에서:
```javascript
db.inventory_events.insertOne({
  site_id: "<운영 site>",
  event_type: "picking",
  zone_id: "<zone>",
  section_id: <int>,
  sku_id: "<sku>",
  before_qty: 10, after_qty: 9, delta_qty: -1,
  created_at: new Date()
});
```
실행 후 backend 로그에서 `inventory_update` emit 1회 확인 예정. 결과는 별도 통지. dev mock 모드는 그대로 동작 — FE 코드 변경 없음.

### Q-6. Section 등록 endpoint — 후속 회차

`backend_device_api_agreements §4`에 명시된 대로 본 회차 범위 밖. 후속 device 회차에서 정합 endpoint·권한·계약 확정 예정. FE의 mock-first(`zoneApi.createSection`)는 그대로 유효.

장비 좌표 자동 주입은 `/internal/sections/{section_id}` (DCA 측 plotter 현재 좌표 조회 흐름) 활용 가능성을 검토 중. 다만 본 회차 결정 아님.

### Q-7. scan 트리거 배포 시점

**이미 ship 완료**. `POST /api/v1/scans` + `POST /internal/scan/state` + Socket.io `scan_state`는 이전 MR (`5bc0e4d feat: 운영자 수동 스캔 트리거 및 scan_state push 구현`)로 master 머지 완료. MVP 데모(05-21) 전 운영 EC2에 배포되어 있는 상태.

FE 측 `SCAN_API_BACKEND_READY=true` 전환 가능 — 다만 본 PR의 Q-8 정정이 운영 배포 후에 토글하는 게 안전 (role 차단 회피).

### Q-8. scans.py role 상수 — ✅ 구현 완료

`_MANUAL_TRIGGER_ROLES = {"super_admin", "ops_manager", "field_manager"}`로 정정. 권한 분기:
- `super_admin`, `ops_manager`: zone 제한 없음
- `field_manager`: JWT `zone_id`가 section의 `zone_id`와 일치해야 통과 (기존 `site_admin` 위치)
- `ai_monitor`: 권한 없음 (수동 트리거 불가)

**추가 정정**: scans.py의 `_resolve_section`이 `sections.plotter_id`를 직접 SELECT하던 부분이 ADR-015 정규화로 깨져 있어 **plotter_sections JOIN으로 동반 정정** (별도 회귀였습니다 — Q-8과 같이 한 커밋에 처리).

### Q-9. Company Management Post-MVP

인지·동의. multi-tenant 사업 요구 발생 시 ②(편집) 단계부터 정식 논의 합의. 그 전까지 backend 액션 0. 응답 구조 ①(통합 endpoint `GET /companies/overview`)는 미래 시점에 결정 — frontend가 흡수 가능하다는 안내 반영.

### Q-10. /inventory/events display_name — ✅ 구현 완료

`GET /inventory/events` 응답 items[]에 다음 필드 모두 추가/유지:
- **`display_name`** (Q-10 요청. FEFO와 동일 패턴. `Accept-Language` 헤더로 ko/en 분기)
- `sku_name` (기존 필드, 하위 호환으로 유지)

구현:
- 라우터에 `lang: str = Depends(get_language)` 추가 (다른 inventory 엔드포인트와 동일 패턴)
- service에 `lang` 인자 + `_resolve_display_name(sku, lang)` 호출

FE의 렌더 `?? skuName` 우선 1줄 전환만 하시면 됩니다.

### Q-11. AI Monitoring (08) — 의견 회신

방안 B(POST → DB → 일반 API) 선호. 이유:
- 인프라 변경량 적음 (Pushgateway 보안그룹·Grafana nginx URL·`:3000` 충돌 모두 회피)
- 다른 BE-FE 패턴(Q-2 scan_summary 등)과 정합 — `GET /internal/ai/status` 같은 일반 endpoint로 통일
- 운영자 가치(*"AI 동작하는지"*)에 집중 — 엔지니어 FPS/VRAM 풀 대시보드는 AI측 로컬 유지(AI측 의도 정합)

**구현 일정**: 본 PR 범위 밖. 마감 후 일정 잡아 다음 진행:
1. POST 받는 형식 합의 (FE 출발 스키마 제안 환영) — `POST /internal/ai/status { ts, fps, vlm_queue, ... }`
2. BE 수신 핸들러 + 최근 1행 보관 (별도 MongoDB 컬렉션 또는 단일 doc)
3. `GET /internal/ai/status` 응답
4. FE 패널 wiring

방안 A는 현재 보류. 추후 엔지니어 대시보드 호스팅 요구가 들어오면 그때 재검토.

---

## 본 PR 외 후속

| 작업 | 책임 |
|---|---|
| Q-1 운영 seed 적용 | 작성자 단독 |
| Q-5 socket emit 1줄 검증 | 작성자 단독 |
| Q-6 후속 device 회차 (section 등록) | 별도 회차 |
| Q-11 방안 B 구현 (POST endpoint + 핸들러 + 응답) | 마감 후 일정 |

## 회신 메타

- 회신 작성: 2026-05-19
- 본 PR 머지 시점: TBD
- 추가 문의·재논의 필요 시 본 파일에 갱신 또는 `requests/`에 신규 항목 추가
