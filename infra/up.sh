#!/usr/bin/env bash
# 로컬 인프라 (mongo·mysql·redis·mosquitto) 띄우기.
# 사용: ./infra/up.sh   또는  bash infra/up.sh
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

# 사전 점검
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
docker compose -f infra/docker-compose.local.yml up -d
docker compose -f infra/docker-compose.local.yml ps
