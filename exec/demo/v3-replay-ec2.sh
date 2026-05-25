#!/usr/bin/env bash
# 시연 v3 narrative 자동 replay (EC2, bash) — vision 없이 curl 트리거.
#
# v3 = v2 + multi-section scan [1,2] (TSP planner 가시화).
#
# 시퀀스 (10 phase narrative 의 backend 호출만):
#   [Action 1] PLOTTER_ENTER → dwell (작업자 s-1 출고 + s-2 입고) → PLOTTER_EXIT
#              → POST /scan-queue sections=[1,2] (multi-section, TSP planner)
#              → s-1 SSS=3 → reconcile 6→3 → stock_warning (타이레놀)
#              → s-2 SSS=6 → reconcile 5→6 (판콜에이 입고 확정, 알림 없음)
#
#   [Action 2] PLOTTER_ENTER → dwell (s-1 보충 2개, 1개 critical) → PLOTTER_EXIT
#              → POST /scan-queue sections=[1] (single)
#              → s-1 SSS=5 → reconcile 3→5 + 새 batch (qty=1, expiry=+1d)
#              → expiry_critical (타이레놀 critical 박스)
#              (stock_warning 도 pending 유지 — backend 자동 close 미구현)
#
# 전제:
#   - DCA running on localhost:8001 (EC2 컨테이너 default)
#   - DCA 가 per-section mock cycle 적용된 build (master 머지 후)
#   - 직전에 bash exec/demo/v3-setup-ec2.sh 실행 (s-1 6/6, s-2 5/6 baseline + DCA mock reset)
#
# 사용:
#   bash exec/demo/v3-replay-ec2.sh
#
# 종료 후: bash exec/demo/demo-check-alerts-ec2.sh 로 mongo 검증.

set -e

DCA_URL="${DCA_URL:-http://localhost:8001}"
PLOTTER_ID="${PLOTTER_ID:-plotter-001}"
CAMERA_ID="${CAMERA_ID:-camera-001}"

# action timing
DWELL_SEC="${DWELL_SEC:-6}"
SCAN_WAIT_SEC="${SCAN_WAIT_SEC:-90}"
BETWEEN_SEC="${BETWEEN_SEC:-5}"

_now_utc() { date -u +%Y-%m-%dT%H:%M:%SZ; }

_fire_event() {
    local type=$1 count=$2
    local resp
    resp=$(curl -s -o /dev/null -w "%{http_code}" -X POST "$DCA_URL/event/access" \
        -H "Content-Type: application/json" \
        -d "{\"event_type\":\"$type\",\"camera_id\":\"$CAMERA_ID\",\"plotter_id\":\"$PLOTTER_ID\",\"current_person_count\":$count,\"timestamp\":\"$(_now_utc)\"}")
    echo "  -> POST /event/access $type (count=$count) [$resp]"
}

_fire_scan() {
    local sections=$1   # e.g. "[1,2]" or "[1]"
    local resp
    resp=$(curl -s -X POST "$DCA_URL/scan-queue" \
        -H "Content-Type: application/json" \
        -d "{\"sections\":$sections,\"plotter_id\":\"$PLOTTER_ID\",\"trigger_source\":\"access\"}")
    echo "  -> POST /scan-queue sections=$sections -- $resp"
}

echo "> v3 narrative replay (DCA=$DCA_URL plotter=$PLOTTER_ID)"
echo ""

# DCA quick check
if ! curl -s -o /dev/null --max-time 3 "$DCA_URL/"; then
    echo "FAIL DCA not responding ($DCA_URL) — check container running"
    exit 1
fi

# ── Action 1 — s-1 출고 + s-2 입고 + multi-section scan ─────────────────
echo "=== Action 1 — 1st ENTER, s-1 take 3 + s-2 input 1 ==="
_fire_event PLOTTER_ENTER 1
echo "  (dwell ${DWELL_SEC}s — s-1 + s-2 actions)"
sleep "$DWELL_SEC"
_fire_event PLOTTER_EXIT 0
sleep 1
_fire_scan "[1,2]"
echo ""
echo "  (waiting ${SCAN_WAIT_SEC}s — multi-section scan + TSP planner + reconcile + alert fanout)"
echo "  watch points:"
echo "    - DCA log: 'plan_path: n=2 sections=[1, 2]' (TSP active)"
echo "    - DCA log: '[SSS DEMO STUB] section_id=1 count=3 barcode=20763000001136'"
echo "    - DCA log: '[SSS DEMO STUB] section_id=2 count=6 barcode=20753000091136'"
echo "    - BE log : s-1 stock_warning (타이레놀 6 to 3), s-2 reconcile 5 to 6 (no alert)"
sleep "$SCAN_WAIT_SEC"

# ── Between actions ──────────────────────────────────────────────────────
echo ""
echo "  (${BETWEEN_SEC}s between actions)"
sleep "$BETWEEN_SEC"

# ── Action 2 — s-1 보충 (1 critical) → single scan ─────────────────────
echo ""
echo "=== Action 2 — 2nd ENTER, s-1 refill 2 boxes (1 critical expiry) ==="
_fire_event PLOTTER_ENTER 1
echo "  (dwell ${DWELL_SEC}s — s-1 refill)"
sleep "$DWELL_SEC"
_fire_event PLOTTER_EXIT 0
sleep 1
_fire_scan "[1]"
echo ""
echo "  (waiting ${SCAN_WAIT_SEC}s — single scan + expiry_critical fanout)"
echo "  watch points:"
echo "    - DCA log: section_id=1 only — TSP skipped (n=1)"
echo "    - DCA log: '[SSS DEMO STUB] section_id=1 count=5 ... +1d'"
echo "    - BE log : s-1 qty 3 to 5 recovered + new batch (qty=1, expiry=today+1d)"
echo "    - BE log : expiry_critical (Tylenol critical box)"
sleep "$SCAN_WAIT_SEC"

echo ""
echo "OK replay done. Verify:"
echo "  bash exec/demo/demo-check-alerts-ec2.sh"
echo ""
