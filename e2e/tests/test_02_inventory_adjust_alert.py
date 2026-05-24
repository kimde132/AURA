"""재고 조정 → 알림 자동 등장 (Change Stream + socket.io)."""

import pytest
from playwright.sync_api import Page, expect


DEMO_SKU = "tmp-20763000001136"  # 타이레놀 500mg


@pytest.mark.flow
@pytest.mark.slow
def test_inventory_adjust_triggers_alert(logged_in_page: Page, base_url: str) -> None:
    """SKU 상세 → 재고 조정 4→3 → 알림 카드 자동 등장."""
    page = logged_in_page
    page.goto(f"{base_url}/#/inventory/sku-detail?sku_id={DEMO_SKU}")

    # 재고 조정 modal
    page.click('button:has-text("재고 조정"), [data-testid="adjust-stock-btn"]')
    page.fill('input[name="adjusted_qty"], input[type="number"]', "3")
    page.fill('input[name="reason"], textarea[name="reason"]', "E2E 테스트 출고")
    page.click('button:has-text("저장"), button[type="submit"]')

    # 응답 confirm
    expect(page.locator(':has-text("성공"), :has-text("완료")').first).to_be_visible(timeout=5_000)

    # 알림 페이지로 이동 → 카드 등장 대기 (socket.io polling 고려)
    page.goto(f"{base_url}/#/alerts")
    expect(
        page.locator(':has-text("재고 부족"), :has-text("타이레놀 500mg")').first
    ).to_be_visible(timeout=10_000)
