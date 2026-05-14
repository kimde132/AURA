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
| [02-3_refill_request_modal.png](./02-3_refill_request_modal.png) | Request Refill Modal | Shared modal for SKU List multi-select and SKU Detail single-SKU entry | `page_layout_outline.md` 02-3 |
| [03-2_zone_detail.png](./03-2_zone_detail.png) | Zone Detail | Section grid, zone summary, recent events | `page_layout_outline.md` 03-2 |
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

## Remaining High-Priority Wireframes

| Status | File | Notes |
|---|---|---|
| Missing | `02-2_sku_detail.png` | SKU Detail page with Stock Trend, SKU Information, Validity Summary, Request Refill action, Recent Stock Events |
| Missing | `03-1_zone_overview.png` | Cross-zone overview / attention list |
| Missing | `03-3_section_detail.png` | Section detail with related SKU rows and section events |
| Missing | `04_validity_detail_modal.png` | View-only Batch/Lot detail modal |
| Missing | `05_alert_detail_modal.png` | Alert row detail modal |
| Missing | `10-3_user_detail.png` | User list right-side selected-user detail panel |
| Missing | `10-4_permission_assignment.png` | Edit zone/access-scope modal |

## Non-Canonical Draft Files

The following files may exist locally as Stitch drafts or previous iterations and are not implementation references:

- `02-1_sku_list_previous.png`
- `2-3.png`
- `2-3-2.png`
- `3-1.png`

They should not be referenced from implementation docs unless explicitly promoted.
