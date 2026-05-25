#!/usr/bin/env bash
# v2 narrative 자동 replay — vision 카메라 없이 curl 로 시퀀스 발사.
#
# vision pipeline (AI 카메라 + person detection) 없이 사람 행동 + scan trigger 를
# DCA endpoint 호출로 흉내낸다. 시연 reproduce, 신규 환경 검증, race case test 등 활용.
#
# 시퀀스 (demo_scenario_v2.md narrative 와 정합):
#   [Action 1] PLOTTER_ENTER → dwell 3s (사람이 박스 3개 꺼냄) → PLOTTER_EXIT → /scan-queue
#              → SSS mock(count=3) → BE reconcile 6→3 → stock_warning
#   [10s 대기 — SSS + BE + alert]
#   [Action 2] PLOTTER_ENTER → dwell 3s (사람이 박스 2개 보충) → PLOTTER_EXIT → /scan-queue
#              → SSS mock(count=5, expiry=[+180,+180,+180,+1d,+180]) → BE reconcile + expiry_critical
#
# 전제:
#   - DCA 가 떠 있음 (default localhost:8001, 로컬은 localhost:8801)
#   - SSS_DEMO_STUB=true (mock cycle 사용)
#   - 직전에 v2-setup-ec2.sh + v2-warmup-ec2.sh 실행 (baseline 6/6 + cycle index 0)
#
# 사용:
#   bash v2-replay-ec2.sh                       # 운영 EC2 기본 (localhost:8001)
#   DCA_URL=http://localhost:8801 bash v2-replay-ec2.sh   # 로컬 검증
#   SECTION_ID=2 PLOTTER_ID=plotter-002 bash ...      # 다른 plotter/section
#
# 종료 후:
#   bash demo-check-alerts-ec2.sh   # mongo batches + alerts 빠른 검증

set -e

DCA_URL="${DCA_URL:-http://localhost:8001}"
PLOTTER_ID="${PLOTTER_ID:-plotter-001}"
CAMERA_ID="${CAMERA_ID:-camera-001}"
SECTION_ID="${SECTION_ID:-1}"

# action 사이 timing — narrative v2 의 사람 행동 시간 모사
DWELL_SEC="${DWELL_SEC:-3}"       # ENTER → EXIT 사이 (사람 zone 안 머무름)
# scan-queue 발사 후 다음 Action 의 ENTER 까지 대기. 실 scan 시간 (goto_sec + XY_SETTLE
# + snap + analyze + home + retry 등) 이 15~25s 이므로 1분 이상 넉넉하게 권장. 짧으면
# 다음 Action 의 ENTER 가 in-flight scan 중에 도착해서 emergency stop abort trigger →
# Action 2 도 어디서 시작 안 되는 알려진 issue (backlog).
# 실 vision pipeline 환경에선 사람 ENTER 사이 자연 텀이 길어 race 발생 안 함 — 본 값은
# replay script 시각화만 의도.
SCAN_WAIT_SEC="${SCAN_WAIT_SEC:-60}"

_now_utc() {
    date -u +%Y-%m-%dT%H:%M:%SZ
}

_fire_event() {
    local type=$1 count=$2
    local resp
    resp=$(curl -s -o /dev/null -w "%{http_code}" -X POST "$DCA_URL/event/access" \
        -H "Content-Type: application/json" \
        -d "{\"event_type\":\"$type\",\"camera_id\":\"$CAMERA_ID\",\"plotter_id\":\"$PLOTTER_ID\",\"current_person_count\":$count,\"timestamp\":\"$(_now_utc)\"}")
    echo "  → POST /event/access $type (count=$count) [$resp]"
}

_fire_scan() {
    local resp
    resp=$(curl -s -X POST "$DCA_URL/scan-queue" \
        -H "Content-Type: application/json" \
        -d "{\"sections\":[$SECTION_ID],\"plotter_id\":\"$PLOTTER_ID\",\"trigger_source\":\"access\"}")
    echo "  → POST /scan-queue sections=[$SECTION_ID] — $resp"
}

echo "▶ v2 narrative replay (DCA=$DCA_URL plotter=$PLOTTER_ID section=$SECTION_ID)"
echo ""

# DCA 응답 가능한지 quick check
if ! curl -s -o /dev/null --max-time 2 "$DCA_URL/"; then
    echo "✗ DCA 응답 안 함 ($DCA_URL) — 실행 중인지 확인"
    exit 1
fi

echo "=== Action 1 — 박스 3개 꺼냄 ==="
_fire_event PLOTTER_ENTER 1
echo "  (dwell ${DWELL_SEC}s — 사람 박스 픽업 시뮬)"
sleep "$DWELL_SEC"
_fire_event PLOTTER_EXIT 0
sleep 1
_fire_scan
echo "  (${SCAN_WAIT_SEC}s 대기 — DCA scan + SSS + BE reconcile + alert fanout)"
sleep "$SCAN_WAIT_SEC"

echo ""
echo "=== Action 2 — 박스 2개 보충 ==="
_fire_event PLOTTER_ENTER 1
echo "  (dwell ${DWELL_SEC}s — 사람 보충 시뮬)"
sleep "$DWELL_SEC"
_fire_event PLOTTER_EXIT 0
sleep 1
_fire_scan
echo "  (${SCAN_WAIT_SEC}s 대기 — reconcile + expiry_critical fanout)"
sleep "$SCAN_WAIT_SEC"

echo ""
echo "✓ replay 완료. 결과 검증:"
echo "    bash $(dirname "$0")/demo-check-alerts-ec2.sh"