#!/usr/bin/env bash
# 로컬 인프라 (mongo·mysql·redis·mosquitto) 띄우기 + Mongo replica set·시드 idempotent 초기화.
# 사용: ./infra/up.sh   또는  bash infra/up.sh
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

# ── 사전 점검 ─────────────────────────────────────────────────
if [ ! -f "$ROOT/infra/.env.local" ]; then
    echo "❌ infra/.env.local 없음."
    echo "   먼저: cp infra/.env.local.example infra/.env.local"
    exit 1
fi
if [ ! -f "$ROOT/infra/mongodb/keyfile.local" ]; then
    echo "❌ infra/mongodb/keyfile.local 없음."
    echo "   먼저: openssl rand -base64 756 > infra/mongodb/keyfile.local"
    exit 1
fi

cd "$ROOT"

# ── 컨테이너 4개 띄우기 ────────────────────────────────────────
docker compose -f infra/docker-compose.local.yml up -d
docker compose -f infra/docker-compose.local.yml ps

# ── Mongo replica set + 시드 (idempotent) ─────────────────────
#
# mongo:6 image 의 docker-entrypoint-initdb.d/ 자동 실행은 standalone 모드에서 일어나서
# rs.initiate() 가 fail. 진짜 --replSet 모드 mongod 가 healthy 된 뒤 명시적 호출 필요.

echo ""
echo "Mongo replica set + 시드 초기화 중..."

MPASS=$(grep '^MONGO_INITDB_ROOT_PASSWORD=' infra/.env.local | cut -d= -f2)
MONGO_AUTH=(-u admin -p "$MPASS" --authenticationDatabase admin)

# ping wait
for _ in $(seq 1 30); do
    if docker exec aura-local-mongo mongosh --quiet "${MONGO_AUTH[@]}" \
            --eval 'db.adminCommand({ping:1}).ok' >/dev/null 2>&1; then
        break
    fi
    sleep 2
done

# rs.initiate (idempotent — rs.status() 성공이면 skip)
docker exec aura-local-mongo mongosh --quiet "${MONGO_AUTH[@]}" --eval '
    try {
        rs.status();
        print("✓ replica set 이미 초기화됨");
    } catch (e) {
        const r = rs.initiate({_id: "rs0", members: [{_id: 0, host: "localhost:27017"}]});
        print("✓ rs.initiate() ok=" + r.ok);
    }
' || echo "⚠️ rs.initiate fail (이미 다른 host 로 init된 경우일 수 있음)"

# primary 될 때까지 대기
for _ in $(seq 1 15); do
    state=$(docker exec aura-local-mongo mongosh --quiet "${MONGO_AUTH[@]}" \
            --eval 'rs.status().myState' 2>/dev/null | tail -1 | tr -d '\r')
    if [ "$state" = "1" ]; then
        echo "✓ Mongo primary 준비 (state=1)"
        break
    fi
    sleep 2
done

# 시드 (idempotent — init-data.js 가 drop + insertMany 라 매번 실행해도 OK 하지만, 이미 있으면 skip)
count=$(docker exec aura-local-mongo mongosh aura --quiet "${MONGO_AUTH[@]}" \
        --eval 'db.batches.countDocuments()' 2>/dev/null | tail -1 | tr -d '\r')
if [ "$count" = "18" ]; then
    echo "✓ 시드 이미 적재됨 (batches=18). skip."
else
    echo "  시드 적재 중..."
    docker exec -i aura-local-mongo mongosh aura --quiet "${MONGO_AUTH[@]}" \
        < infra/mongodb/init-data.js >/dev/null
    new_count=$(docker exec aura-local-mongo mongosh aura --quiet "${MONGO_AUTH[@]}" \
        --eval 'db.batches.countDocuments()' 2>/dev/null | tail -1 | tr -d '\r')
    echo "✓ 시드 적재 완료 (batches=$new_count)"
fi

echo ""
echo "✓ 인프라 + Mongo 준비 완료. backend/DCA/frontend 띄우면 됨."
