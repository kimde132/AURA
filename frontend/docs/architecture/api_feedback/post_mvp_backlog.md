# Post-MVP Backlog — 의도적 이연 / 부분 적용 항목

## 0. 실 API 차단 이슈 / 백엔드 전달 사항

### 0.1 `GET /scope/zones` 500: `sections.site_id` 스키마/쿼리 불일치

**상태**: Post-MVP 개선 항목이 아니라 MVP 실 API 검증 차단 이슈.

**확인 일시**: 2026-05-15, Swagger `https://k14s302.p.ssafy.io/api/v1/docs`.

**재현 순서**

1. `POST /auth/login`으로 admin 로그인.
2. Swagger `Authorize`에 `Bearer <access_token>` 입력.
3. `GET /scope/zones` 실행.

**실제 에러**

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

**원인**

현재 백엔드 쿼리는 `sections.site_id` 컬럼이 있다고 가정하지만, 로컬 DDL 기준 `sections` 테이블에는 `site_id`가 없고 `zone_id`만 있습니다. `site_id`는 `zones` 테이블에 있으므로 `sections -> zones` 조인을 통해 필터링해야 합니다.

- DDL 기준: `infra/mysql/init/01_ddl.sql`
- `sections`: `section_id`, `section_name`, `section_code`, `section_no`, `zone_id`, `plotter_id`, 좌표 컬럼, `camera_id`, `is_active`, timestamp
- `zones`: `zone_id`, `site_id`, `zone_name` 등

**영향 범위**

- `GET /scope/zones`가 즉시 500으로 실패합니다.
- scope/zone 또는 inventory stock에 의존하는 프론트 화면의 실 API 검증이 막힙니다.
- `sections`를 `s.site_id = :site_id`로 조회하는 inventory section 관련 쿼리에서도 같은 문제가 발생할 수 있습니다.

**확인된 영향 코드 경로**

- `backend/app/repositories/scope_repo.py`
  - `find_section_counts_by_zone()`가 현재 `sections.site_id`를 기준으로 필터링합니다.
- `backend/app/repositories/inventory_repo.py`
  - `find_sections()`가 `s.site_id`를 기준으로 필터링합니다.
  - `find_sections_by_zone()`가 `s.site_id`를 기준으로 필터링합니다.

**수정 제안**

`sections`에 중복 `site_id` 컬럼을 추가하기보다, 현재 스키마에 맞춰 `zones` 조인으로 수정하는 것을 권장합니다. 현 DDL에서는 section의 site가 `sections.zone_id -> zones.site_id`로 유도됩니다.

```sql
SELECT s.zone_id, COUNT(*) AS cnt
FROM sections s
JOIN zones z ON z.zone_id = s.zone_id
WHERE z.site_id = :site_id
  AND s.is_active = TRUE
GROUP BY s.zone_id;
```

inventory section 조회도 동일한 패턴을 사용하는 것이 안전합니다.

```sql
SELECT s.section_id, s.section_name,
       s.zone_id, z.zone_name
FROM sections s
JOIN zones z ON z.zone_id = s.zone_id
WHERE z.site_id = :site_id
  AND s.is_active = TRUE
ORDER BY s.section_name;
```

`find_sections_by_zone()`에서는 `z.site_id = :site_id`와 `s.zone_id = :zone_id` 조건을 함께 유지하면 됩니다.

**프론트엔드 영향**

브라우저에서는 `http://localhost:3000` 기준 CORS 문제처럼 보일 수 있지만, 1차 원인은 백엔드 500입니다. `/scope/zones`가 정상 응답하면 이후 Swagger seed 검증은 capacity settings와 inventory stock 순서로 이어가면 됩니다.

> **작성**: 2026-05-15 (Phase 5 audit 결과 기반)
> **목적**: agreement 표에서 ⏳가 아니라 **deliberately 미룬 항목** / **부분 적용** 항목을 한 곳에 모아 추적. 거절도 아니고 합의 끝도 아닌 회색지대. MVP 동안 신경 안 써도 OK, Post-MVP 진입 시 재검토 트리거 명시.
>
> **단일 진실**: 본 문서는 agreements / requests / pending_design_decisions 의 항목을 cross-link만 합니다. 본문 변경은 원본 문서에서 진행.
>
> **갱신 정책**: 새 agreement 합의 시 Post-MVP 항목이 생기면 본 문서에 줄 추가. Post-MVP 항목이 MVP로 승격되면 줄 제거 + 적절한 agreement 표 update.

---

## 1. 항목 일람

| # | 항목 | 분류 | 출처 | 트리거 / 메모 |
|---|---|---|---|---|
| 1 | **account §3.2 password-reset-requests 임시 비밀번호 자동 발송 정책** | 🔵 Post-MVP | [backend_account_agreements §3.2](agreements/backend_account_agreements.md#L94) | backend endpoint는 적용 완료 (단순 기록). 자동 이메일 발송은 정책 미정 → Post-MVP에 정책 + 메일링 인프라 결정 후 도입 |
| 2 | **alerts `abnormal_access` 알림 활성화** | 🔵 Post-MVP | [backend_alerts_agreements §C.142-148](agreements/backend_alerts_agreements.md), [기능명세 F-022](../../03_기능_명세.md) | alert schema는 정의됨, 활성화는 보류. 이상행동 감지 ML/CV 인프라 안정화 후 |
| 3 | **dashboard `/scope/zones` 응답에 `section_count` 필드 추가** | Post-MVP | [backend_dashboard_agreements §1](agreements/backend_dashboard_agreements.md#L23) | Zone 카드에 section 수 표시 시 필요. 현재는 frontend가 별도 계산하거나 미표시 |
| 4 | **inventory `shortage_qty` 명명 / 의미 layer 분리** (§3.2.1) | 이연 → 06 Alert Settings | [backend_inventory_agreements §3.2.1](agreements/backend_inventory_agreements.md#L200) | 현재 `MAX(0, safety_stock - current)` 공식 유지. 의미 정합 (Alert Settings의 standard_qty와 분리)는 Alert Settings 합의 시점에 재검토 |
| 5 | **user_mgmt §3.4 흐름 A UI 흡수** (self-service reset 흐름) | 🔵 Post-MVP | [backend_user_management_agreements §3.4](agreements/backend_user_management_agreements.md#L181) | account §3.2 self-service 진입 시 같이. backend 추가 요청 3건 (list 배지, detail 메타, 자동 마킹 검증) 예정 |
| 6 | **11 Company Management 페이지 전체** | 🔵 Post-MVP 이연 | [pending §2.29](../../pending_design_decisions.md), [backend_user_management_agreements §1](agreements/backend_user_management_agreements.md#L22) | MVP 페이지 카탈로그에서 제외. SaaS 회사 관리 페이지 별도 인프라 작업 |
| 7 | **user_mgmt §3.4 흐름 A 정책 차이** (자동 마킹 vs 명시 마킹) | 🟡 부분 적용 | [pending §2.38](../../pending_design_decisions.md), [backend_user_management_agreements §3.4·§5.2](agreements/backend_user_management_agreements.md) | backend는 frontend 원안 (자동 마킹) 대신 명시 마킹 + 별도 큐 endpoint로 신설. frontend 측 워크플로우 결정 필요 (사용자 list 배지 vs 큐 화면) |
| 8 | **alerts §3.2.D title/message 정책** | 하이브리드 | [backend_alerts_agreements §3.2.D / §5.1](agreements/backend_alerts_agreements.md) | 합의 wording은 옵션 2 (자유 텍스트 제거), backend 구현은 옵션 1 (자동 생성) + §3.2.C target denormalize 병행. 2026-05-15 frontend가 hybrid 채택 (현 상태 인정). 이후 i18n 강화 시 backend title/message 무시하고 alert_type+target 재구성 가능 |
| 9 | **Mock i18n parity** — `inventoryMock.SKU_MASTER`의 `category` / `uom` 단일 언어 (현재 English) | Post-MVP (mock 한정) | [`src/mocks/inventoryMock.js`](../../src/mocks/inventoryMock.js) | backend는 `Accept-Language` 헤더로 `sku_name_en` vs `sku_name_ko` 분기 (`auth_service.py:88`). mock도 동일하게 lang에 따라 다른 필드 반환하도록 정리 필요. MVP는 영어 단일로 충분 (와이어프레임 정합) |
| 10 | **`/inventory/events` 전용 페이지 (SKU별 전체 이벤트 history)** | Post-MVP | [`SkuDetailPage.js`](../../src/components/inventory/SkuDetailPage.js) | 02-2 SKU Detail의 "View All Events" 진입점 제거 (2026-05-15) — 별도 페이지 없음. 필요 시 별도 turn에 신설 (라우트 + 페이지 + 페이지네이션). 현재는 최근 10건만 표시 |

---

## 2. 분류 의미

- **🔵 Post-MVP**: MVP 완전 종료 후 시작. backend 작업 또는 운영 정책 결정 선행 필요.
- **🟡 부분 적용**: MVP에 일부 들어갔으나 합의·기능 측면에서 불완전. 후속 결정 필요.
- **이연 → {도메인}**: 특정 도메인 작업 진입 시점에 재검토. 트리거 명확.
- **하이브리드**: 합의 wording과 실제 구현 차이를 frontend가 흡수해 운영 중. 추가 backend 요청 없음.

---

## 3. 운영 가이드

### 본 문서에 항목 추가하는 시점

새 agreement 합의 진행 중 다음 케이스가 발생하면 본 문서에 줄 추가:

- backend가 "Post-MVP에 도입 예정"이라고 회신한 항목
- backend가 frontend 요청과 다른 방식으로 구현해서 후속 정리 필요한 항목
- 의도적으로 MVP 범위 밖으로 이연된 항목 (Company Management 같은 페이지 단위 포함)

### 항목 제거 시점

- Post-MVP 항목이 MVP에 승격되거나
- 후속 결정이 완료되어 agreement 표에 ✅로 반영되거나
- 항목 자체가 영구 폐기될 때

→ 변경 즉시 agreement 원본 문서도 갱신.

### 본 문서를 보지 않아도 되는 항목

agreement 표가 ✅ / ❌ / N/A로 명확히 끝난 항목은 본 문서에 들어오지 않음. 본 문서는 회색지대 추적 전용.

---

## 4. 변경 이력

| 일자 | 내용 | 작성자 |
|---|---|---|
| 2026-05-15 | 초안 작성 — Phase 5 audit 결과 기반 8 항목 식별. agreements 4 파일 / pending 2 항목 cross-link | Frontend (BK) |
| 2026-05-15 | 실 API 차단 이슈 추가 — `GET /scope/zones` 500 원인: 백엔드 쿼리는 `sections.site_id`를 기대하지만 현 DDL은 `zones.site_id`를 통해 site를 유도하는 구조. | Frontend (BK) |
