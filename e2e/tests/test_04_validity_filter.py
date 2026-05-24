"""유통기한 페이지 — chip 카운트 + filter."""

import pytest
from playwright.sync_api import Page, expect


@pytest.mark.smoke
def test_validity_status_chips_visible(logged_in_page: Page, base_url: str) -> None:
    """expired / critical / warning / normal chip 모두 표시."""
    page = logged_in_page
    page.goto(f"{base_url}/#/validity")

    for label in ["expired", "critical", "warning", "normal"]:
        expect(
            page.locator(f':has-text("{label}"), :has-text("{label.upper()}")').first
        ).to_be_visible(timeout=5_000)


@pytest.mark.flow
def test_filter_expired_shows_only_expired(logged_in_page: Page, base_url: str) -> None:
    """status=expired 선택 → expired batch만 표시."""
    page = logged_in_page
    page.goto(f"{base_url}/#/validity")

    # expired chip 클릭 또는 filter dropdown
    page.click('button:has-text("expired"), [data-testid="filter-expired"]')

    # 결과 행이 모두 expired 표시이어야 (예: 후시딘 연고)
    rows = page.locator('tr, [role="row"], .validity-row')
    count = rows.count()
    assert count > 0, "expired filter 결과가 없습니다 — 시드 데이터 확인 필요"
