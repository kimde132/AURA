"""Playwright fixtures — 공통 로그인 + 환경변수."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterator

import pytest
from dotenv import load_dotenv
from playwright.sync_api import BrowserContext, Page

# .env 로드 (e2e/.env 가 있으면 base_url, 계정 override)
load_dotenv(Path(__file__).parent / ".env")

ADMIN_USERNAME = os.getenv("E2E_ADMIN_USER", "admin")
ADMIN_PASSWORD = os.getenv("E2E_ADMIN_PASS", "admin")


@pytest.fixture(scope="session")
def base_url(request: pytest.FixtureRequest) -> str:
    """pytest --base-url 또는 E2E_BASE_URL env 사용."""
    return os.getenv("E2E_BASE_URL") or request.config.getoption("--base-url")


@pytest.fixture
def logged_in_page(page: Page, base_url: str) -> Iterator[Page]:
    """admin 로그인 + #/dashboard 진입 상태의 page 제공."""
    page.goto(f"{base_url}/#/login")
    page.fill('input[name="username"], input[placeholder*="아이디"], input[type="text"]', ADMIN_USERNAME)
    page.fill('input[name="password"], input[type="password"]', ADMIN_PASSWORD)
    page.click('button[type="submit"], button:has-text("로그인")')
    page.wait_for_url("**/#/dashboard", timeout=10_000)
    yield page


@pytest.fixture
def authenticated_context(browser, base_url: str) -> Iterator[BrowserContext]:
    """token 받아 storage_state 주입한 context. socket.io 등 비동기 흐름 검증용."""
    ctx = browser.new_context(base_url=base_url)
    page = ctx.new_page()
    page.goto(f"{base_url}/#/login")
    page.fill('input[name="username"], input[type="text"]', ADMIN_USERNAME)
    page.fill('input[name="password"], input[type="password"]', ADMIN_PASSWORD)
    page.click('button[type="submit"], button:has-text("로그인")')
    page.wait_for_url("**/#/dashboard", timeout=10_000)
    page.close()
    yield ctx
    ctx.close()
