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
| [02-4_new_inbound_modal.png](./02-4_new_inbound_modal.png) | New Inbound Modal | Manual inbound registration for an existing SKU and section | `page_layout_outline.md` 02-4 |
| [03-1_zone_overview.png](./03-1_zone_overview.png) | Zone Overview | Cross-zone status cards and attention list | `page_layout_outline.md` 03-1 |
| [03-2_zone_detail.png](./03-2_zone_detail.png) | Zone Detail | Section grid, zone summary, recent events | `page_layout_outline.md` 03-2 |
| [03-3_section_detail.png](./03-3_section_detail.png) | Section Detail | Section summary, section SKUs, recent events, and related alerts | `page_layout_outline.md` 03-3 |
| [04_validity_tracking.png](./04_validity_tracking.png) | Validity Tracking | Batch/Lot expiry-risk table | `page_layout_outline.md` 04 |
| [04_validity_detail_modal.png](./04_validity_detail_modal.png) | Validity Detail Modal | View-only Batch/Lot expiry-risk detail | `page_layout_outline.md` 04 |
| [05_alert_list.png](./05_alert_list.png) | Alert List | Alert categories, status/severity, created time; row click opens detail modal | `page_layout_outline.md` 05 |
| [05_alert_detail_modal.png](./05_alert_detail_modal.png) | Alert Detail Modal | Inspect alert context and transition alert status from Alert List row | `page_layout_outline.md` 05 |
| [06_alert_settings.png](./06_alert_settings.png) | Alert Settings | Stock thresholds and alert rules | `page_layout_outline.md` 06 |
| [07_operational_stats.png](./07_operational_stats.png) | Operational Stats | Operational signals, KPI trend, SKU consumption, zone activity | `page_layout_outline.md` 07 |
| [07_purchase_order_offline_modal.png](./07_purchase_order_offline_modal.png) | Purchase Order Offline Modal | External ERP purchase-order integration unavailable state | `page_layout_outline.md` 07 |
| [09_account_profile.png](./09_account_profile.png) | Account Profile | Profile, access scope, security section | `page_layout_outline.md` 09 |
| [09_password_change_modal.png](./09_password_change_modal.png) | Change Password Modal | Logged-in user changes own password from Account Profile | `page_layout_outline.md` 09 |
| [10-1_user_list_default.png](./10-1_user_list_default.png) | User Management | User list default state | `page_layout_outline.md` 10-1 |
| [10-1_user_list_with_reset_request.png](./10-1_user_list_with_reset_request.png) | User Management | User list with reset-request indicator | `page_layout_outline.md` 10-1 |
| [10-2_add_user_modal_default.png](./10-2_add_user_modal_default.png) | Add User Modal | Default create-account modal | `page_layout_outline.md` 10-2 |
| [10-2_add_user_modal_submitted.png](./10-2_add_user_modal_submitted.png) | Add User Modal | Submitted state with temporary password | `page_layout_outline.md` 10-2 |
| [10-4_permission_assignment.png](./10-4_permission_assignment.png) | Permission Assignment Modal | Edit user warehouse/zone access scope | `page_layout_outline.md` 10-4 |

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
- `02-4_new_inbound_modal.png` is the accepted New Inbound modal opened from SKU List.
- New Inbound is a focused manual inbound flow for existing SKU-section stock records only.
- New Inbound fields are limited to SKU, Zone, Section, Expiry Date, and Inbound Qty.
- New Inbound preview shows Current Qty, Standard Qty, and Expected Qty After Inbound.
- New Inbound should use ISO date format (`YYYY-MM-DD`) and reserve red for shortage/error states.
- Do not add supplier, memo, barcode, batch code, approval status, purchase-order, or reason fields to New Inbound in MVP.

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

## 04 Validity Notes

- `04_validity_detail_modal.png` is the accepted view-only detail modal for a Validity Tracking row.
- The modal can also be opened from SKU Detail > Validity Summary.
- The modal displays `SKU`, `Batch / Lot`, `Expiry Date`, `Quantity`, `Location`, `FEFO Signal`, `Last Updated`, and a short risk explanation.
- It intentionally uses footer `Close` plus `View SKU Detail`; no top-right close icon is required in implementation.
- Do not add edit, discard, OCR, scan-image, or purchase-order actions to this modal in MVP.

## 05 Alert List Notes

- `05_alert_list.png` is the accepted Alert List baseline.
- `05_alert_detail_modal.png` is the accepted Alert Detail modal baseline.
- Alert List is for monitoring and navigation: rows summarize alert type, description, status, severity, and creation time.
- Row click opens `05_alert_detail_modal.png`.
- Status changes are not handled in the list table. Status transition actions belong in the detail modal footer.
- The list intentionally has no checkbox column, bulk action, row action menu, or dedicated `Actions` column in MVP.
- The summary cards show site/scope-level counts for `Pending`, `In Process`, and `Critical`; they are not affected by pagination.
- The filter toolbar stays as a single horizontal row: search, type, status, severity, and created-at sort.
- Status/severity chips are the primary visual indicators. Summary-card icon accents may be subtle, but the table should remain neutral and scan-friendly.
- Alert Detail shows alert type/title/message, severity/status, created time, related inventory context, and a recommended action.
- Alert Detail footer actions are `Close`, `View SKU Detail`, and a status transition action such as `Mark In Process`.
- Alert Detail is not used for bulk handling, purchase-order creation, threshold editing, or chart inspection in MVP.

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
| Missing | `10-3_user_detail.png` | User list right-side selected-user detail panel |

## Modal Work Queue

Modal screens are secondary to the main page layout and can be refined iteratively.

| Candidate | Source Page | Purpose | Current Direction |
|---|---|---|---|
| `10-3_user_detail.png` | User Management | Inspect selected user details | Right-side panel is likely better than a modal |

## 07 Operational Stats Modal Notes

- `07_purchase_order_offline_modal.png` is the accepted modal for the `Create Purchase Order` placeholder.
- It is an unavailable-state modal only. It must not expose purchase-order form fields or submit a purchase-order API call in MVP.
- Primary action routes to `View Request List`; secondary action closes the modal.
- Copy should keep the external dependency explicit: ERP purchasing is not connected yet.

## 10 User Management Notes

- `10-4_permission_assignment.png` is the accepted modal for editing warehouse/zone access scope.
- `Add User` remains `10-2_*`; it is separate from permission editing.
- User detail should remain a right-side selected-user panel on the User Management page, not a modal by default.
- Warehouse selection can represent all zones under the warehouse; partial zone selection should be visually distinguishable in implementation.

## Non-Canonical Draft Files

The following files may exist locally as Stitch drafts or previous iterations and are not implementation references:

- `02-1_sku_list_previous.png`
- `02-3_refill_request_modal_multi_draft.png`
- `02-3_refill_request_modal_single_draft.png`
- `10-1_user_list_no_selection_draft.png`

They should not be referenced from implementation docs unless explicitly promoted.
