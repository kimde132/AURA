"""입고 등록 → 기존 stock low 알림 자동 close."""

import pytest
from playwright.sync_api import Page, expect


DEMO_SKU = "tmp-20763000001136"


@pytest.mark.flow
@pytest.mark.slow
def test_inbound_closes_existing_alert(logged_in_page: Page, base_url: str) -> None:
    """SKU 상세 → 입고 등록 +1 → 알림 페이지에서 stock low 카드 사라짐."""
    page = logged_in_page

    # 사전조건: test_02 이후 또는 admin trigger-stock으로 stock low 알림이 있다고 가정
    page.goto(f"{base_url}/#/inventory/sku-detail?sku_id={DEMO_SKU}")

    page.click('button:has-text("입고 등록"), [data-testid="new-inbound-btn"]')
    page.fill('input[name="qty"], input[type="number"]', "1")
    page.fill('input[name="expiry_date"], input[type="date"]', "2026-12-31")
    page.click('button:has-text("저장"), button[type="submit"]')

    expect(page.locator(':has-text("성공"), :has-text("완료")').first).to_be_visible(timeout=5_000)

    # 알림 페이지 → 해당 카드 자동 사라짐 (auto-close)
    page.goto(f"{base_url}/#/alerts")
    # 알림 잡 polling 주기 고려 (~10s)
    page.wait_for_timeout(11_000)
    page.reload()
    # 타이레놀 stock 카드가 없어야 함
    cards = page.locator(':has-text("재고 부족"):has-text("타이레놀 500mg")')
    expect(cards).to_have_count(0)
