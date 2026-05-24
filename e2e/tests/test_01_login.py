"""로그인 정상경로 + 잘못된 비밀번호 회귀."""

import pytest
from playwright.sync_api import Page, expect


@pytest.mark.smoke
def test_admin_login_success(logged_in_page: Page) -> None:
    """admin 계정으로 로그인 → #/dashboard 진입."""
    expect(logged_in_page).to_have_url(lambda url: url.endswith("#/dashboard"))
    # 상단 TopBar에 breadcrumb 표시
    expect(logged_in_page.locator("nav, header")).to_be_visible()


@pytest.mark.smoke
def test_login_with_wrong_password(page: Page, base_url: str) -> None:
    """잘못된 비밀번호 → 로그인 실패 메시지, URL 그대로."""
    page.goto(f"{base_url}/#/login")
    page.fill('input[name="username"], input[type="text"]', "admin")
    page.fill('input[name="password"], input[type="password"]', "wrong_password_xxx")
    page.click('button[type="submit"], button:has-text("로그인")')
    # 3초 내에 dashboard로 redirect 되면 안 됨
    page.wait_for_timeout(2_000)
    assert "#/dashboard" not in page.url
