#!/usr/bin/env bash
# 시연 v2 — SSS mock cycle warm-up (DCA /debug/sss-mock/* 사용).
#
# v2 시연 흐름:
#   시작 qty=6 (v2-setup.sh)
#   [Action 1] 라이브 박스 *3개* 꺼냄 → mock detected=3 반환 → reconcile 6→3 ✓
#
# mock cycle = [4, 3, 2, 4]. index 1 = 3 이 필요 → reset + advance n=1.
# 박스 물리적으로 꺼냈다 넣는 hack 없이 cycle 정렬.
#
# 사용 (EC2):
#   bash exec/demo/v2-mock-warmup.sh
#
# 옵션:
#   DCA_URL  — default http://localhost:8001
#   ADVANCE  — default 1 (cycle index 1 → detected=3 반환)

set -e

DCA_URL="${DCA_URL:-http://localhost:8001}"
ADVANCE="${ADVANCE:-1}"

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

# 2. 리셋 후 advance — 매 시연 시작 시 cycle index 가 잡혀 있도록.
echo ""
echo "→ reset"
curl -s -X POST "$DCA_URL/debug/sss-mock/reset" > /dev/null

echo "→ advance n=$ADVANCE"
after=$(curl -s -X POST "$DCA_URL/debug/sss-mock/advance?n=$ADVANCE")
echo ""
echo "완료: $after"
echo ""
echo "✓ 다음 라이브 scan 의 detected count = $(echo "$after" | python3 -c "import sys, json; print(json.load(sys.stdin)['next_count'])")"
