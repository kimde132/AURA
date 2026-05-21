"""AURA 와이어프레임 docx 생성 스크립트 (S302 제출용).

실행:
    python frontend/docs/presentation/_build_wireframe_docx.py

산출물:
    frontend/docs/AURA_wireframes_S302.docx
"""

from __future__ import annotations

import os
from pathlib import Path

from docx import Document
from docx.shared import Cm, Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


REPO_ROOT = Path(__file__).resolve().parents[3]
WIREFRAME_DIR = REPO_ROOT / "frontend" / "docs" / "wireframes"
OUTPUT_PATH = REPO_ROOT / "frontend" / "docs" / "AURA_wireframes_S302.docx"


# (filename, screen_title, [UI 블록 요약 bullets])
GROUPS: list[tuple[str, list[tuple[str, str, list[str]]]]] = [
    (
        "00 인증 (Auth)",
        [
            (
                "00-1_login_default.png",
                "00-1 Login — Default",
                [
                    "중앙 정렬 로그인 패널: AURA 로고, 타이틀 'AURA Inventory', 부제 'Login to system'",
                    "Email 입력 (mail 아이콘) / Password 입력 (lock 아이콘 + 표시·숨김 토글)",
                    "Sign In 버튼 (DHL yellow) — 이메일·비밀번호 모두 입력되기 전 disabled",
                    "Request password reset 링크 (관리자 재설정 요청 모달 진입)",
                    "회원가입 / 자동 로그인 없음 (계정은 관리자 초대 방식)",
                ],
            ),
            (
                "00-1_login_error.png",
                "00-1 Login — Error",
                [
                    "Default와 동일 레이아웃 유지, 입력값은 보존",
                    "Password 입력 아래 inline error: '이메일 또는 비밀번호가 올바르지 않습니다.'",
                    "입력창 border와 error text만 red 계열 적용",
                    "보안상 어떤 값이 틀렸는지는 구분하지 않음",
                ],
            ),
            (
                "00-2_password_reset_request.png",
                "00-2 Password Reset Request — Request",
                [
                    "Login 화면 위 neutral gray dim + blur overlay (yellow tint 사용 안 함)",
                    "모달 카드: 닫기 X, 타이틀 'Request password reset', 안내 문구",
                    "Email 입력 (mail 아이콘) + Submit request 버튼 (yellow, 입력 전 disabled)",
                    "Cancel 텍스트 버튼",
                    "실제 임시 비밀번호 발급·전달은 관리자가 처리 (이메일 링크 발송 X)",
                ],
            ),
            (
                "00-2_password_reset_submitted.png",
                "00-2 Password Reset Request — Submitted",
                [
                    "동일 모달, success check 아이콘 표시",
                    "타이틀: 'Password reset request submitted.'",
                    "안내: 'Please contact your administrator for the temporary password.'",
                    "Back to login 버튼만 노출 (새 비밀번호 입력 필드 없음)",
                ],
            ),
        ],
    ),
    (
        "01 대시보드 (Dashboard)",
        [
            (
                "01_dashboard.png",
                "01 Dashboard",
                [
                    "상단 Controls 행: Period 토글 (Today / 1 Week / 1 Month / Custom) + Updated 시각",
                    "KPI 카드 4개 (icon-left): Inbound / Outbound / Validity / Capacity (Capacity 카드 하단에 yellow progress bar)",
                    "본문 3-column Grid",
                    "  · SKU Movement Top 5 — 헤더 Inbound/Outbound 토글, row × 5 + yellow bar, row click → SKU Detail",
                    "  · Validity Top List — SKU Name / Location / D-day pill (color-coded), View more → Validity Tracking",
                    "  · Stock Watchlist — urgent · below standard 카운트 헤더, SKU / Shortage / Status 뱃지, View All → Alert List",
                ],
            ),
        ],
    ),
    (
        "02 재고 (Inventory · SKU)",
        [
            (
                "02-1_sku_list.png",
                "02-1 SKU List",
                [
                    "상단 toolbar: Search / Status 필터 dropdown / Sort dropdown",
                    "우측 액션: 신규 입고 (New Inbound) / Request Refill (선택 시 활성화)",
                    "테이블 컬럼: checkbox, SKU ID, Product Name, Qty, Capacity Rate, Location, Status",
                    "기본 정렬: capacityRate asc — 위험도 높은 SKU 우선 (out_of_stock → critical → warning → watch)",
                    "Pagination: 'Showing 1 to 10 of N results' (MVP page size 10 고정)",
                    "overstock SKU는 checkbox / Request Refill 비활성화 (잘못된 보충 요청 차단)",
                ],
            ),
            (
                "02-2_sku_detail.png",
                "02-2 SKU Detail",
                [
                    "Back to SKU List 진입 경로",
                    "SKU hero header: SKU ID, Product Name, Status badge + Capacity Rate 강조, Current/Standard Qty, Location chip, Nearest Expiry, Last Scan indicator",
                    "Action 버튼: Request Refill (overstock 시 disabled)",
                    "Stock Trend chart — Chart.js line chart, 7d/30d toggle, Standard Qty 기준선",
                    "SKU Information / Validity Summary (Top 3 Lot/Batch + View All in Validity Tracking) / Recent Stock Events (최근 5건, View all events)",
                ],
            ),
            (
                "02-3_refill_request_modal.png",
                "02-3 Refill Request Modal",
                [
                    "SKU List 다중 선택과 SKU Detail 단일 진입을 모두 처리하는 공통 modal",
                    "선택 SKU row 리스트: SKU ID / Product Name / Location / Current Qty / Standard Qty / Suggested Request Qty",
                    "Suggested Request Qty = max(Standard Qty − Current Qty, 0), 각 row 수동 수정 가능",
                    "Reason / Note 입력 + Submit (운영 관리자 검토 큐로 전송)",
                    "성공 시 toast가 아닌 확인형 overlay/dialog (OK 클릭으로 닫음)",
                ],
            ),
            (
                "02-4_new_inbound_modal.png",
                "02-4 New Inbound Modal",
                [
                    "헤더: 'New Inbound' / 부제 'Register received quantity for one SKU in one section.'",
                    "Context row: Scope (DHL / Singapore / Warehouse 1) + Current mode 'Manual inbound'",
                    "Form: SKU selector / Zone select / Section select / Expiry Date / Inbound Qty",
                    "Read-only preview: Current Qty / Standard Qty / Expected Qty After Inbound",
                    "Footer: Cancel / Register Inbound — submit body { sku_id, section_id, expiry_date, qty }",
                ],
            ),
        ],
    ),
    (
        "03 공간 (Inventory · Zone / Section)",
        [
            (
                "03-1_zone_overview.png",
                "03-1 Zone Overview — All Zones",
                [
                    "TopBar Scope = All Zones일 때만 진입 (특정 Zone 선택 시 03-2로 바로 이동)",
                    "Zone 카드 그리드: Zone name, status badge, primary issue count, section count, optional top attention item, View Zone",
                    "Zone Risk Summary / Cross-Zone Attention List (5 row 기본, viewport 허용 시 최대 8)",
                    "Row 클릭 → 03-3 Section Detail 또는 02-2 SKU Detail",
                    "Batch/Lot, FEFO, OCR, slot 단위 정보는 미노출 (각 전용 화면이 담당)",
                ],
            ),
            (
                "03-2_zone_detail.png",
                "03-2 Zone Detail — Selected Zone",
                [
                    "상단: Scope / 창고 / Zone / Last Updated",
                    "중앙: 2D Section Layout grid — 등간 사각 타일 (section_name / total_qty / stock_status 색 / sku_count)",
                    "Section tile은 SKU명을 표시하지 않음 (MVP 단순화), 상태색은 low-opacity tint + border",
                    "우측 패널: 선택 Section 요약 (Capacity rate, SKU list up to 3, Open Alerts count, View Section Detail)",
                    "하단: Recent Section Events (선택 Section 기준 5 row, View snapshot → modal)",
                ],
            ),
            (
                "03-3_section_detail.png",
                "03-3 Section Detail",
                [
                    "상단: Section 정보 (Section명 / Zone명 / 상태)",
                    "통합 Section Summary 헤더 — Current Qty + Standard Gap을 키 지표로, SKU count는 metadata",
                    "Section SKUs (checkbox + Request Refill 가능, overstock·normal row 비선택)",
                    "Section Information / Related Alerts (최대 3건, View all alerts → Alert List with section filter)",
                    "Recent Section Events (5 row 기본, View all events로 전체 이벤트 drawer)",
                ],
            ),
        ],
    ),
    (
        "04 유통기한 (Validity)",
        [
            (
                "04_validity_tracking.png",
                "04 Validity Tracking",
                [
                    "상단 Status 요약 chips: Expired / Critical / Warning / FEFO Violation",
                    "Toolbar: Search / Status 필터 / Sort (default Expiry asc)",
                    "테이블 컬럼: Expiry / D-day, Product + SKU ID, Batch/Lot, Qty, Location, Status",
                    "Row 단위는 SKU + Batch/Lot + Expiry Date — 같은 SKU도 batch가 다르면 별개 row",
                    "Row click → 04 Validity Detail Modal (view-only), SKU/위치 link → SKU Detail / Section Detail",
                ],
            ),
            (
                "04_validity_detail_modal.png",
                "04 Validity Detail Modal (view-only)",
                [
                    "표시 항목: SKU, Batch/Lot, Expiry Date, Quantity, Location, FEFO Signal, Last Updated, risk 설명",
                    "근거 정보: read_method, OCR / barcode 근거, snapshot, captured/scanned time",
                    "수정·보정·폐기·OCR scan·발주 액션 없음 (MVP는 view-only)",
                    "Footer: Close / View SKU Detail (상단 닫기 아이콘 별도 X)",
                    "진입 경로: Validity Tracking row 또는 SKU Detail Validity Summary",
                ],
            ),
        ],
    ),
    (
        "05 알림 (Alerts)",
        [
            (
                "05_alert_list.png",
                "05 Alert List",
                [
                    "Summary chips 3개 (site/scope 카운트, pagination 무관): Pending / In Process / Critical",
                    "Filter toolbar 단일 행: Search / Type / Status / Severity / Created At sort",
                    "테이블 컬럼: Type (stock_shortage / validity_risk / device_issue / abnormal_access) / Description / Location / Status / Severity / Created At",
                    "checkbox·bulk action·row action 메뉴 없음 — 상태 전이는 상세에서 처리",
                    "Row click → 05 Alert Detail Modal",
                ],
            ),
            (
                "05_alert_detail_modal.png",
                "05 Alert Detail Modal",
                [
                    "Alert type / title / message, severity / status, created time",
                    "관련 inventory context: SKU, location, before/after qty",
                    "Recommended action 문구",
                    "Footer: Close / View SKU Detail / 상태 전이 액션 (예: Mark In Process)",
                    "Bulk 처리·발주 생성·임계값 편집·차트 inspection 없음 (MVP)",
                ],
            ),
        ],
    ),
    (
        "06 알림 설정 (Alert Settings)",
        [
            (
                "06_alert_settings.png",
                "06 Alert Settings",
                [
                    "Scope / Category 헤더 — 단일 inline bar",
                    "Stock Thresholds 테이블: SKU ID / Product Name / Current Qty / Standard Qty / Trigger Rule (Below standard, read-only)",
                    "Alert Rules 4개 카드 (Title Case): Stock Shortage / Validity Risk / Device Issue / Abnormal Access — 36×36 severity 아이콘 + toggle + threshold + action chip(disabled)",
                    "우하단 액션: Save Settings (save 아이콘 prepend) / Reset to Defaults",
                    "draft Map 누적 → 글로벌 Save가 sequential PATCH 호출, Reset은 fetched 응답으로 복원",
                ],
            ),
        ],
    ),
    (
        "07 운영 통계 (Operational Stats)",
        [
            (
                "07_operational_stats.png",
                "07 Operational Stats",
                [
                    "Top control band: Period selector (Today / 7 Days / 30 Days / Month) + local Zone dropdown",
                    "상단 row: Operational Signals (Top Picked SKUs + FEFO Watch — Compliance Rate / Violations / Latest Issue) + 우측 action·KPI 레일 (Refill Requests / Create Purchase Order / Inventory Accuracy)",
                    "Middle: KPI Trend (line chart — Inventory Accuracy / FEFO Compliance)",
                    "하단 2열: SKU Consumption (`/analytics/consumption`) / Zone Activity (`/analytics/zone-access`)",
                    "맨 아래: Recent Operational Events 테이블 (full-width)",
                ],
            ),
            (
                "07_purchase_order_offline_modal.png",
                "07 Purchase Order Offline Modal",
                [
                    "외부 ERP 발주 API 미연결 상태 unavailable-state 안내 modal",
                    "본문: 외부 의존성을 명시 — 'ERP purchasing is not connected yet.'",
                    "Footer: View Request List (primary) / Close (secondary)",
                    "MVP에서는 발주 form / 발주 API 호출을 노출하지 않음",
                ],
            ),
        ],
    ),
    (
        "09 계정 (Account)",
        [
            (
                "09_account_profile.png",
                "09 Account Profile",
                [
                    "진입 경로: 좌측 사이드바 하단 사용자 영역 클릭 (4 role 공통)",
                    "Header Summary: name / email / role badge",
                    "Account Information: name / email / role (읽기 전용)",
                    "Access Scope (read-only): company / warehouse / zone 라벨 — 권한 수정은 10 User Management에서",
                    "Security 섹션: Change Password 버튼",
                ],
            ),
            (
                "09_password_change_modal.png",
                "09 Change Password Modal",
                [
                    "Account Profile의 Change Password 버튼에서 진입",
                    "현재 비밀번호 입력",
                    "새 비밀번호 + 새 비밀번호 확인 입력",
                    "비밀번호 정책 안내 문구",
                    "Footer: Cancel / Change Password (성공 시 본 화면 복귀 + 토스트)",
                ],
            ),
        ],
    ),
    (
        "10 사용자 관리 (User Management)",
        [
            (
                "10-1_user_list_default.png",
                "10-1 User List — Default",
                [
                    "상단 toolbar: Scope / Search / Role 필터 / Status 필터",
                    "테이블: name / email / role / status / access scope label / last login",
                    "Row 액션: Detail / Edit Permissions / Disable",
                    "우측에 선택 사용자 detail panel (modal 아닌 right-side 패널 권장)",
                    "Add User 버튼 (10-2 modal 진입)",
                ],
            ),
            (
                "10-1_user_list_with_reset_request.png",
                "10-1 User List — Reset Request Indicator",
                [
                    "Default 레이아웃 유지",
                    "비밀번호 재설정 요청을 보낸 사용자에 indicator (예: row dot 또는 status 컬럼 보조 표시)",
                    "운영자가 해당 row의 Reset Password 액션으로 임시 비밀번호 재발급 진입",
                    "재발급 응답은 한 번만 표시되는 임시 비밀번호 modal로 처리 (Invite 흐름과 동일)",
                ],
            ),
            (
                "10-2_add_user_modal_default.png",
                "10-2 Add User Modal — Request",
                [
                    "Username 입력 (실제 로그인 ID — backend `users.username` 컬럼)",
                    "Email 입력",
                    "Role selector (본인 권한 이하만 노출 — ops_manager는 field_manager까지)",
                    "Scope assignment — 대상 role에 따라 분기 (zone 다중 / warehouse 다중 / 숨김 / AI Monitor 토글)",
                    "Create 버튼 → POST /admin/users",
                ],
            ),
            (
                "10-2_add_user_modal_submitted.png",
                "10-2 Add User Modal — Submitted",
                [
                    "POST /admin/users 응답 수신 후 상태",
                    "임시 비밀번호 큰 글씨 한 번만 표시 (DB는 bcrypt hash라 이후 조회 불가)",
                    "복사 버튼 + (선택) 인쇄용 print view",
                    "안내: '운영자가 사용자에게 직접 전달해주세요. 닫으면 다시 확인할 수 없습니다.'",
                    "Close 클릭 시 한 번 더 confirmation ('비밀번호 복사 / 전달 완료하셨나요?')",
                ],
            ),
            (
                "10-4_permission_assignment.png",
                "10-4 Permission Assignment Modal",
                [
                    "target user + target role 표시",
                    "Scope assignment — 대상 role에 따라 UI 분기 (role-based scope picker)",
                    "  · field_manager → zone 다중 선택 checkbox (본인 scope 이하만)",
                    "  · ops_manager → warehouse 다중 선택 (frontend가 자동으로 zone_ids[]로 expand)",
                    "  · super_admin → scope picker 숨김 / ai_monitor → 'AI Monitoring Console 접근권' 단일 토글",
                    "Save / Cancel — backend는 zone 단위 단일 모델 (`POST /admin/users/{id}/permissions`)",
                ],
            ),
        ],
    ),
]


def _set_cell_border(cell) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_borders = OxmlElement("w:tcBorders")
    for side in ("top", "left", "bottom", "right"):
        b = OxmlElement(f"w:{side}")
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), "4")
        b.set(qn("w:color"), "BFBFBF")
        tc_borders.append(b)
    tc_pr.append(tc_borders)


def _add_cover(doc: Document) -> None:
    for _ in range(6):
        doc.add_paragraph()

    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title_p.add_run("AURA")
    title_run.font.size = Pt(48)
    title_run.font.bold = True

    sub_p = doc.add_paragraph()
    sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub_run = sub_p.add_run("Autonomous Unmanned Resource Agent")
    sub_run.italic = True
    sub_run.font.size = Pt(13)
    sub_run.font.color.rgb = RGBColor(0x55, 0x55, 0x55)

    tag_p = doc.add_paragraph()
    tag_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tag_run = tag_p.add_run("AI 비전 기반 지능형 재고 운영 서비스 · 와이어프레임 제출 문서")
    tag_run.font.size = Pt(12)
    tag_run.font.color.rgb = RGBColor(0x77, 0x77, 0x77)

    for _ in range(8):
        doc.add_paragraph()

    meta_rows = [
        ("프로젝트", "AURA"),
        ("팀", "S302팀"),
        ("제출자", "S302팀"),
        ("제출일자", "2026-05-21"),
        ("문서 종류", "와이어프레임 제출 문서 (정식 확정본 26화면 / 10그룹)"),
    ]
    table = doc.add_table(rows=len(meta_rows), cols=2)
    table.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for i, (k, v) in enumerate(meta_rows):
        kc, vc = table.rows[i].cells
        kc.text = k
        vc.text = v
        for cell in (kc, vc):
            _set_cell_border(cell)
            for par in cell.paragraphs:
                for r in par.runs:
                    r.font.size = Pt(11)
        for r in kc.paragraphs[0].runs:
            r.font.bold = True

    doc.add_page_break()


def _add_toc(doc: Document) -> None:
    doc.add_heading("목차", level=1)
    for idx, (group_name, items) in enumerate(GROUPS, start=1):
        gp = doc.add_paragraph()
        gp.paragraph_format.space_after = Pt(2)
        gr = gp.add_run(f"{idx}. {group_name}")
        gr.font.size = Pt(12)
        gr.font.bold = True
        for _, screen_title, _ in items:
            sp = doc.add_paragraph(style="List Bullet")
            sp.paragraph_format.left_indent = Cm(1.0)
            sp.paragraph_format.space_after = Pt(0)
            sr = sp.add_run(screen_title)
            sr.font.size = Pt(10.5)
    doc.add_page_break()


def build_doc() -> Document:
    doc = Document()

    # 기본 폰트 설정
    style = doc.styles["Normal"]
    style.font.name = "맑은 고딕"
    style.font.size = Pt(10)

    # 표지
    _add_cover(doc)

    # 목차
    _add_toc(doc)

    # 개요
    doc.add_heading("문서 개요", level=1)
    overview = doc.add_paragraph()
    overview.add_run(
        "본 문서는 AURA v2 와이어프레임의 화면별 구성 요소를 정리한 제출용 자료입니다. "
        "총 26장의 화면이 9개 그룹(인증 / 대시보드 / 재고 / 공간 / 유통기한 / 알림 / 알림 설정 / "
        "운영 통계 / 계정 / 사용자 관리)으로 구성됩니다. 각 화면은 핵심 UI 블록 요약과 "
        "와이어프레임 이미지로 구성되며, 본 문서의 그림은 "
        "frontend/docs/wireframes 경로에 보관된 PNG 원본을 그대로 옮긴 것입니다."
    )

    summary_para = doc.add_paragraph()
    summary_para.add_run(
        "MVP 정책 / 상태 enum / Post-MVP 후보에 관한 상세 정의는 frontend/docs/specs 및 "
        "frontend/docs/wireframes/README.md를 참조해주십시오."
    ).italic = True

    # 그룹별 본문
    for group_name, items in GROUPS:
        doc.add_page_break()
        doc.add_heading(group_name, level=1)
        for filename, screen_title, bullets in items:
            doc.add_heading(screen_title, level=2)
            for bullet in bullets:
                doc.add_paragraph(bullet, style="List Bullet")
            img_path = WIREFRAME_DIR / filename
            if img_path.exists():
                doc.add_picture(str(img_path), width=Inches(6.0))
            else:
                missing = doc.add_paragraph()
                run = missing.add_run(f"[이미지 누락: {filename}]")
                run.font.color.rgb = RGBColor(0xCC, 0x00, 0x00)
            doc.add_paragraph("")

    return doc


def main() -> None:
    if not WIREFRAME_DIR.exists():
        raise SystemExit(f"Wireframe directory not found: {WIREFRAME_DIR}")
    doc = build_doc()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUTPUT_PATH))
    print(f"Generated: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
