# Wireframe Image Index

이 폴더는 페이지 대표 화면 및 상태별 변형(에러, 제출 완료, 모달 등) wireframe PNG를 보관합니다.

## Naming Rule

```text
{page-number}_{page-name}[_{state}].png
```

- `page-number`는 `page_layout_outline.md`의 v2 페이지 번호와 정합 (`00-1`, `02-1`, `03-2`, `10-2` 등).
- `page-name`은 소문자 + 단어 사이 `_`. 공백/대문자 금지.
- 상태 변형이 없으면 `_state` 생략 (예: `01_dashboard.png`).

예시:

```text
01_dashboard.png
03-2_zone_detail.png
05_alert_list.png
10-2_add_user_modal_default.png
10-2_add_user_modal_submitted.png
```

## Images

| 파일 | 화면 | 상태 | layout outline § |
|---|---|---|---|
| [00-1_login_default.png](./00-1_login_default.png) | Login | 기본 | §3 |
| [00-1_login_error.png](./00-1_login_error.png) | Login | 로그인 실패 에러 | §3 |
| [00-2_password_reset_request.png](./00-2_password_reset_request.png) | Password Reset Request | 요청 입력 | §4 |
| [00-2_password_reset_submitted.png](./00-2_password_reset_submitted.png) | Password Reset Request | 요청 완료 | §4 |
| [01_dashboard.png](./01_dashboard.png) | Dashboard | 최신 보정안 | §5 |
| [02-1_sku_list.png](./02-1_sku_list.png) | SKU List | 5컬럼 + checkbox + Request Refill | §7 (02-1) |
| [03-2_zone_detail.png](./03-2_zone_detail.png) | Zone Detail | Section grid + 우측 패널 + Recent Events | §8 (03-2) |
| [04_validity_tracking.png](./04_validity_tracking.png) | Validity Tracking | KPI 4 chips + Batch/Lot table | §9 |
| [05_alert_list.png](./05_alert_list.png) | Alert List | 3 chips + 5컬럼 (Type/Description/Status/Severity/Created) | §10 |
| [06_alert_settings.png](./06_alert_settings.png) | Alert Settings | Stock Thresholds + Alert Rules (Track 1 재설계 보류) | §11 |
| [07_operational_stats.png](./07_operational_stats.png) | Operational Stats | Operational Signals + Refill Requests/Create PO + Inventory Accuracy + KPI Trend + SKU Consumption + Zone Activity | §12 |
| [09_account_profile.png](./09_account_profile.png) | Account Profile | Header + Account Info + Access Scope + Security (Change Password) | §14 |
| [10-1_user_list_default.png](./10-1_user_list_default.png) | User Management | 사용자 목록 기본 | §15 |
| [10-1_user_list_with_reset_request.png](./10-1_user_list_with_reset_request.png) | User Management | 비밀번호 초기화 요청 표시 | §15 |
| [10-2_add_user_modal_default.png](./10-2_add_user_modal_default.png) | Add User Modal | 기본 | §15 (10-2) |
| [10-2_add_user_modal_submitted.png](./10-2_add_user_modal_submitted.png) | Add User Modal | 제출 완료 (임시 비번 표시) | §15 (10-2) |

## Layout 정합 메모

- **02-1_sku_list.png**: layout outline §7 (02-1) 정합 ✅. 5컬럼 (SKU ID / Product Name / Qty / Capacity / Location / Status) + checkbox + Toolbar (Search / Status / Sort by + 방향 토글 / + New Inbound / Request Refill). 현재 코드 [SkuListPage.js](../../src/components/inventory/SkuListPage.js)와 일치.
- **03-2_zone_detail.png**: layout outline §8 + §8 final Track1 adjustment 정합 ✅. Section tile에 SKU 이름 없이 `section_name / total_qty / sku_count` 구성, 색은 status 기반 ✅.
- **04_validity_tracking.png**: layout outline §9 + §9 추가 확정 정합 ✅. 컬럼 순서 `Expiry · D-day / Product / Batch / Qty / Location / Status` 정합. 우측 하단 빨간 + FAB은 layout outline에 없는 항목 — 코드 구현에서는 제외 (수동 batch 입력은 backend `POST /inventory/inbound` 합의 후 검토 후보).
- **05_alert_list.png**: layout outline §10 + ADR-019 정합 ✅ (4종 카테고리 Type, 5컬럼, chip 3개, severity 단일).
- **06_alert_settings.png**: 일부 정책 충돌 — `Baseline Qty` 단어 노출, action channels(Push/Banner/SMS) 노출, Abnormal Access rule 누락, 글로벌 Save/Reset 버튼. layout outline §11 / pending §3.8과 충돌하므로 **Track 1 재설계 회의에서 정정 후 wireframe 재발주 권장**.
- **07_operational_stats.png**: layout outline §12 + Track 1 §66 정책 정합 ✅. **Zone Activity 컬럼 라벨 정합 주의** — wireframe의 `CONFIRMED 99.2%`는 퍼센트값이므로 **컬럼명을 `Confirm Rate`로 표기 + frontend가 `confirmed_count / access_count` 계산해서 % 노출** (backend 담당자 회신 정합). `Refill Requests` / `Create Purchase Order` 우측 카드는 진입점 형태 (PO는 `API Offline` 배지로 placeholder). `LIVE FEED` 배지는 Phase 6 socket 활성 시 의미 활성.
- **09_account_profile.png**: layout outline §14 MVP decision 정합 ✅. Breadcrumb `Account > Profile` + 빨간 avatar + 우측 role pill + Account Info 3필드 + Access Scope 단일 경로(`DHL / Singapore / Warehouse 1 / Zone A`) + Security PASSWORD 마스킹 + 빨간 Change Password 버튼. **Sign out은 페이지가 아닌 TopBar 우측 아이콘으로 분리** (코드도 동일 반영).

## 누락된 wireframe (보강 후보)

| 우선순위 | 페이지 | 필요한 이유 |
|---|---|---|
| 높음 | `02-2_sku_detail.png` | 02 SKU Detail Stitch 산출물(§40/§41) 캡처본이 폴더에 없음. Stock Trend chart는 placeholder 상태이므로 발주 시 chart 영역 분리 표기. |
| 높음 | `02-3_refill_request_modal.png` | layout outline §02-3 정책 (Suggested Qty / 단일·다중 진입 / 확인 overlay) 검증용. |
| 높음 | `00-2_password_change_modal.png` | 09 Account Profile 의 Change Password modal (form / submitted state). PasswordResetModal과 시각적 일관성 확인용. |
| 중간 | `03-1_zone_overview.png` | Cross-Zone Attention List 5행 / Zone 카드 compact 형태 확정용. |
| 중간 | `03-3_section_detail.png` | layout outline §7 Section Detail은 layout만 확정, wireframe 미발주. |
| 중간 | `04_validity_detail_modal.png` | row click → view-only modal (현재 코드 구현 완료, wireframe 캡처 없음). Batch/Lot 상세 + FEFO Violation 표기 검증용. |
| 중간 | `05_alert_detail_modal.png` | row click → modal UI (지금 코드는 있으나 wireframe 캡처 없음). enum 의미 1줄 + status 전이 footer 검증용. |
| 중간 | `06_alert_settings_revised.png` | 위 정합 충돌 정리 후 재발주본. |
| 낮음 | `10-3_user_detail.png` (= UserList 우측 panel) | UserListPage의 row select → 우측 panel 형태. 현재 코드 구현 완료, 기준 wireframe 없음. 별도 페이지가 아닌 panel 모양 캡처 권장. |
| 낮음 | `10-4_permission_assignment.png` (= EditZoneAccessModal) | role-based scope picker 분기 (zone / warehouse / hidden / ai-monitor 토글). modal 형태로 발주. |

## Usage

- 새 wireframe을 추가하면 본 README의 `Images` 표 + `Layout 정합 메모`를 함께 갱신합니다.
- layout outline 정책과 충돌하는 wireframe은 그대로 두지 말고 `Layout 정합 메모`에 차이를 기록 + Track 1 회의 안건으로 가져갑니다.
