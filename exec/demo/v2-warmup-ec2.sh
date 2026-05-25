#!/usr/bin/env bash
# 시연 v2 — SSS mock cycle warm-up (DCA /debug/sss-mock/* 사용).
#
# v2 시연 흐름:
#   시작 qty=6 (v2-setup-ec2.sh 로 total_qty=6 세팅)
#   [Action 1] 사람이 박스 3개 꺼냄 → mock detected=3 반환 → reconcile 6→3 (stock_warning)
#   [Action 2] 사람이 박스 2개 보충 + access event → mock detected=5 반환
#              → 박스 5개 중 1개가 today+1d expiry → 새 batch (qty=1) 자동 등록
#              → reconcile total_qty=5 + expiry_critical 신규
#
# mock cycle = _DEMO_SCENARIO_CYCLE = [(3,[180,180,180]), (5,[180,180,180,1,180]) × 3]
# (count + per-box expiry delta in days). reset 만 하고 advance 안 함.
# 첫 scan = index 0 (count 3, expiry [+180d]×3),
# 두 번째 scan = index 1 (count 5, expiry [+180,+180,+180,+1d,+180] — critical 1개 포함).
#
# 사용 (EC2):
#   bash exec/demo/v2-warmup-ec2.sh
#
# 옵션:
#   DCA_URL  — default http://localhost:8001
#   ADVANCE  — default 0 (reset 만, advance 안 함). 다른 narrative 면 override.

set -e

DCA_URL="${DCA_URL:-http://localhost:8001}"
ADVANCE="${ADVANCE:-0}"

echo "▶ SSS mock cycle warm-up"
echo "   DCA = $DCA_URL"
echo "   advance n = $ADVANCE"
echo ""

# 1. 현재 상태 확인 (stub 가 켜져 있는지 검증)
state=$(curl -s "$DCA_URL/debug/sss-mock/state")
echo "현재: $state"

stub_enabled=$(echo "$state" | python3 -c "import sys, json; print(json.load(sys.stdin)['stub_enabled'])")
if [ "$stub_enabled" != "True" ]; then
    echo ""
    echo "⚠️  SSS_DEMO_STUB=false — mock cycle 없음. warm-up 불필요." >&2
    echo "    real SSS 모드면 이 스크립트 건너뛰세요." >&2
    exit 0
fi

# 2. 리셋 — 매 시연 시작 시 cycle index 가 0 부터.
echo ""
echo "→ reset"
curl -s -X POST "$DCA_URL/debug/sss-mock/reset" > /dev/null

# 3. (옵션) advance — ADVANCE >= 1 일 때만. 0 이면 reset 직후 그대로.
if [ "$ADVANCE" -gt 0 ]; then
    echo "→ advance n=$ADVANCE"
    after=$(curl -s -X POST "$DCA_URL/debug/sss-mock/advance?n=$ADVANCE")
else
    echo "→ advance skip (reset 직후 cycle 첫 인덱스)"
    after=$(curl -s "$DCA_URL/debug/sss-mock/state")
fi
echo ""
echo "완료: $after"
echo ""
echo "✓ 다음 라이브 scan 의 detected count = $(echo "$after" | python3 -c "import sys, json; print(json.load(sys.stdin)['next_count'])")"
