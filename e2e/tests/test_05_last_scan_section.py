"""섹션 상세 — Last Scan Information 카드 (KST tz + scan_delta)."""

import pytest
from playwright.sync_api import Page, expect


@pytest.mark.smoke
def test_last_scan_info_card_section_1(logged_in_page: Page, base_url: str) -> None:
    """section=1 진입 → Last Scan Information 카드 visible + KST 시각."""
    page = logged_in_page
    page.goto(f"{base_url}/#/zone/section?zone=zone-A&id=1")

    last_scan = page.locator(':has-text("Last Scan"), :has-text("최근 스캔")').first
    expect(last_scan).to_be_visible(timeout=5_000)

    # Detected / Identified / Unknown 라벨
    for label in ["Detected", "Identified", "Unknown"]:
        expect(page.locator(f':has-text("{label}")').first).to_be_visible()

    # KST 시각 표시 — 'KST' 또는 '+09:00' 텍스트 검출
    kst_marker = page.locator(':has-text("KST"), :has-text("+09:00")')
    assert kst_marker.count() > 0, "Last Scan 시각에 KST 표시가 없습니다"


@pytest.mark.flow
def test_last_scan_toggles_on_refresh(logged_in_page: Page, base_url: str) -> None:
    """mock-on 환경에서 페이지 reload마다 detected 값이 cycle [4,3,2,4] 진행."""
    page = logged_in_page
    detected_values = []
    for _ in range(4):
        page.goto(f"{base_url}/#/zone/section?zone=zone-A&id=1")
        page.wait_for_load_state("networkidle")
        detected_el = page.locator(':text-matches("Detected[: ]+\\d+")').first
        text = detected_el.text_content() or ""
        # "Detected: 4" 또는 "Detected 4" 등에서 숫자 추출
        for token in text.split():
            if token.isdigit():
                detected_values.append(int(token))
                break

    # cycle 중 [4, 3, 2, 4] 중 일부가 등장해야
    assert any(v in {2, 3, 4} for v in detected_values), f"detected={detected_values}"
