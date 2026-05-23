#!/usr/bin/env bash
# 시연 v2 — SSS mock cycle warm-up (DCA /debug/sss-mock/* 사용).
#
# v2 시연 흐름:
#   [Action 1] 라이브 박스 꺼냄 → 시스템이 detected=3 받아서 4→3 reconcile.
# 그러나 mock cycle = [4, 3, 2, 4] 가 index 0 부터 시작하므로
# 첫 SSS 호출은 4 를 반환 → reconcile 4→4 (변화 없음 ✗).
#
# 이 스크립트는 cycle 을 index 1 (다음 호출이 3 반환) 로 정렬.
# 박스를 물리적으로 꺼냈다 넣는 hack 없이 즉시 시연 가능.
#
# 사용 (EC2):
#   bash exec/demo/v2-mock-warmup.sh
#
# 옵션:
#   DCA_URL  — default http://localhost:8001  (EC2 docker network 외부 노출 port)
#   ADVANCE  — default 1  (cycle 진행 칸 수)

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
