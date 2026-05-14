# Wireframe Image Index

This folder stores the accepted v2 wireframe PNG files used as visual references for frontend implementation.

## Naming Rule

```text
{page-number}_{page-name}[_{state}].png
```

Examples:

```text
01_dashboard.png
02-1_sku_list.png
02-3_refill_request_modal.png
09_password_change_modal.png
10-2_add_user_modal_submitted.png
```

## Accepted Images

| File | Screen | State / Notes | Layout Reference |
|---|---|---|---|
| [00-1_login_default.png](./00-1_login_default.png) | Login | Default login state | `page_layout_outline.md` auth |
| [00-1_login_error.png](./00-1_login_error.png) | Login | Login error state | `page_layout_outline.md` auth |
| [00-2_password_reset_request.png](./00-2_password_reset_request.png) | Password Reset Request | Request form | `page_layout_outline.md` auth |
| [00-2_password_reset_submitted.png](./00-2_password_reset_submitted.png) | Password Reset Request | Submitted/confirmation state | `page_layout_outline.md` auth |
| [01_dashboard.png](./01_dashboard.png) | Dashboard | Main operational summary | `page_layout_outline.md` 01 |
| [02-1_sku_list.png](./02-1_sku_list.png) | SKU List | SKU-level aggregated inventory list | `page_layout_outline.md` 02-1 |
| [02-2_sku_detail.png](./02-2_sku_detail.png) | SKU Detail | SKU detail with stock trend, validity summary, and recent stock events | `page_layout_outline.md` 02-2 |
| [02-3_refill_request_modal.png](./02-3_refill_request_modal.png) | Request Refill Modal | Shared modal for SKU List multi-select and SKU Detail single-SKU entry | `page_layout_outline.md` 02-3 |
| [03-1_zone_overview.png](./03-1_zone_overview.png) | Zone Overview | Cross-zone status cards and attention list | `page_layout_outline.md` 03-1 |
| [03-2_zone_detail.png](./03-2_zone_detail.png) | Zone Detail | Section grid, zone summary, recent events | `page_layout_outline.md` 03-2 |
| [03-3_section_detail.png](./03-3_section_detail.png) | Section Detail | Section summary, section SKUs, recent events, and related alerts | `page_layout_outline.md` 03-3 |
| [04_validity_tracking.png](./04_validity_tracking.png) | Validity Tracking | Batch/Lot expiry-risk table | `page_layout_outline.md` 04 |
| [05_alert_list.png](./05_alert_list.png) | Alert List | Alert categories, status/severity, created time | `page_layout_outline.md` 05 |
| [06_alert_settings.png](./06_alert_settings.png) | Alert Settings | Stock thresholds and alert rules | `page_layout_outline.md` 06 |
| [07_operational_stats.png](./07_operational_stats.png) | Operational Stats | Operational signals, KPI trend, SKU consumption, zone activity | `page_layout_outline.md` 07 |
| [09_account_profile.png](./09_account_profile.png) | Account Profile | Profile, access scope, security section | `page_layout_outline.md` 09 |
| [09_password_change_modal.png](./09_password_change_modal.png) | Change Password Modal | Logged-in user changes own password from Account Profile | `page_layout_outline.md` 09 |
| [10-1_user_list_default.png](./10-1_user_list_default.png) | User Management | User list default state | `page_layout_outline.md` 10-1 |
| [10-1_user_list_with_reset_request.png](./10-1_user_list_with_reset_request.png) | User Management | User list with reset-request indicator | `page_layout_outline.md` 10-1 |
| [10-2_add_user_modal_default.png](./10-2_add_user_modal_default.png) | Add User Modal | Default create-account modal | `page_layout_outline.md` 10-2 |
| [10-2_add_user_modal_submitted.png](./10-2_add_user_modal_submitted.png) | Add User Modal | Submitted state with temporary password | `page_layout_outline.md` 10-2 |

## 02 Inventory Notes

- `02-1_sku_list.png` is the accepted SKU List baseline.
- SKU List rows are SKU-level summaries, not Batch/Lot rows.
- SKU List columns: checkbox, SKU ID, Product Name, Current Qty, Capacity Rate, Location, Status.
- `Capacity Rate` is retained as a stock sufficiency metric: `currentQty / Standard Qty`.
- In SKU List, the Status pill is the primary severity indicator. The Capacity Rate bar is a secondary visual aid and should stay low-saturation.
- Batch/Lot and expiry information belong to SKU Detail Validity Summary and 04 Validity Tracking.
- `Request Refill` is disabled until at least one refill-eligible SKU row is selected.
- `02-3_refill_request_modal.png` is one shared modal. SKU List multi-select shows multiple rows; SKU Detail entry uses the same modal with one row.
- The Request Refill modal uses `Current Qty`, `Standard Qty`, and `Request Qty`. Do not use `Target Qty` or `Min Level`.
- Suggested request quantity is `max(Standard Qty - Current Qty, 0)`.

## 03 Zone Notes

- `03-1_zone_overview.png` is the accepted Zone Overview baseline for `All Zones` scope.
- Zone Overview uses zone status cards plus `Cross-Zone Attention List`.
- Use `standard`, not `baseline`, for shortage and status wording.
- Zone Overview does not show Batch/Lot, expiry, OCR, FEFO, or section slot diagrams.
- `03-3_section_detail.png` is the accepted Section Detail baseline.
- Section Detail uses an integrated section summary header, not a separate 4-card KPI grid.
- Section Detail key metrics are `Current Qty` and `Standard Gap`; SKU count is header metadata.
- Section Detail keeps `Section SKUs`, `Recent Section Events`, `Section Information`, and `Related Alerts`.
- `Recent Section Events` shows only recent rows; full history uses `View all events`.
- `Related Alerts > View all alerts` should route to Alert List with the section filter applied.

## 06 Alert Settings Notes

- `06_alert_settings.png` is the accepted Alert Settings baseline.
- Stock Thresholds table uses `Standard Qty` (UI label). Internal code and backend may use `standard_qty` / `baseline` — UI surface stays `Standard`.
- Trigger Rule column is a read-only `Below standard` placeholder. SKU-level `alert_when` is Post-MVP and not yet agreed with backend.
- Alert Rules are 4 cards aligned with ADR-019: `stock_shortage`, `validity_risk`, `device_issue`, `abnormal_access`.
- Each rule card has a single threshold value with a unit-aware label; per-rule action channels are shown as disabled chips (Post-MVP).
- Save and Reset are global, not row-level. The store accumulates a draft `Map` per slice and the global `Save Settings` button issues sequential PATCH calls; `Reset to Defaults` clears the drafts back to the last fetched response.
- Backend endpoints (mock + real):
  - `GET /admin/capacity-settings` / `PATCH /admin/capacity-settings` — SKU `standard_qty`
  - `GET /alerts/settings` / `PATCH /alerts/settings/{alert_type}` — rule toggle and threshold

### Visual standard (06_alert_settings.png — 2026-05-14 확정)

- 카드 헤더는 **Title Case** (예: "Stock Shortage", "STOCK SHORTAGE" 금지).
- 각 Rule 카드 헤더 왼쪽에 36×36 severity 아이콘 사각형:
  - `stock_shortage`  — red warning-triangle (active 시 red-tinted 배경)
  - `validity_risk`   — hourglass (neutral 배경)
  - `device_issue`    — wifi-off (active 시 red-tinted 배경)
  - `abnormal_access` — padlock (neutral 배경)
- Action 행은 `Action:` muted-gray 라벨 + chip 그룹. active 카드의 chip은 red-tinted, inactive 카드는 neutral.
- Trigger Rule 컬럼은 trend-down 아이콘 + `Below standard` (muted gray) — italic 금지.
- 우하단 primary 버튼 `Save Settings`는 floppy-disk save 아이콘을 라벨 왼쪽에 prepend. `Reset to Defaults`는 text-only.
- Toggle은 색상만으로 ON/OFF 표시 (ON/OFF 텍스트 라벨 부착 금지).
- Scope / Category 헤더는 단일 inline bar (별도 카드 분리 금지).
- 컬럼 헤더와 모든 UI 텍스트는 **"standard"** (UI 표면) — "baseline" 단어는 와이어프레임 surface에 등장 금지. 내부 코드 / backend는 baseline / standard_qty 혼용 OK.

### Intentional omissions in current implementation

- **Stock Thresholds 검색 박스**는 와이어프레임 헤더에 표시되어 있으나 현재 구현에서는 의도적으로 누락. MVP 단계의 SKU 모수가 4개 수준이라 검색 input은 불필요한 UI 노이즈로 판단. 모수가 늘어나는 시점에 다시 도입.
- **Scope / Category 헤더 칩 영역**도 동일 사유로 미구현. 단일 site / 단일 category MVP 가정 하에서는 표시 가치가 낮음.
- **Rule 카드의 active 상태 외곽 outline** (와이어프레임의 빨간 테두리) — 현재는 dirty(미저장) 상태 강조에만 사용. active vs dirty 시각 분리는 디자인 정합 후속 turn에서 결정.

## Remaining High-Priority Wireframes

| Status | File | Notes |
|---|---|---|
| Missing | `04_validity_detail_modal.png` | View-only Batch/Lot detail modal |
| Missing | `05_alert_detail_modal.png` | Alert row detail modal |
| Missing | `10-3_user_detail.png` | User list right-side selected-user detail panel |
| Missing | `10-4_permission_assignment.png` | Edit zone/access-scope modal |

## Modal Work Queue

Modal screens are secondary to the main page layout and can be refined iteratively.

| Candidate | Source Page | Purpose | Current Direction |
|---|---|---|---|
| `04_validity_detail_modal.png` | Validity Tracking / SKU Detail | View Batch/Lot expiry detail | View-only detail modal; no editing |
| `05_alert_detail_modal.png` | Alert List / Section Detail | Inspect alert context and linked stock state | Detail modal or right-side drawer candidate |
| `07_purchase_order_offline_modal.png` | Operational Stats | Placeholder for external purchase-order integration | Simple unavailable/offline modal |
| `10-3_user_detail.png` | User Management | Inspect selected user details | Right-side panel is likely better than a modal |
| `10-4_permission_assignment.png` | User Management | Edit user warehouse/zone access scope | Modal candidate |

## Non-Canonical Draft Files

The following files may exist locally as Stitch drafts or previous iterations and are not implementation references:

- `02-1_sku_list_previous.png`
- `2-3.png`
- `2-3-2.png`

They should not be referenced from implementation docs unless explicitly promoted.
