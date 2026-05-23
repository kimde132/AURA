#!/usr/bin/env bash
# 로컬 인프라 사전 준비 (한 번만 실행).
# - infra/.env.local 작성 (없으면 example 복사)
# - infra/mongodb/keyfile.local 생성 (없으면 openssl rand)
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [ -f infra/.env.local ]; then
    echo "✓ infra/.env.local 이미 존재 (그대로 사용)"
else
    cp infra/.env.local.example infra/.env.local
    echo "✓ infra/.env.local 생성 (example 그대로 사용 — 비밀번호 'local_dev_pw')"
fi

if [ -f infra/mongodb/keyfile.local ]; then
    echo "✓ infra/mongodb/keyfile.local 이미 존재 (그대로 사용)"
else
    openssl rand -base64 756 > infra/mongodb/keyfile.local
    chmod 400 infra/mongodb/keyfile.local 2>/dev/null || true
    echo "✓ infra/mongodb/keyfile.local 생성 ($(wc -c < infra/mongodb/keyfile.local) bytes)"
fi

echo ""
echo "다음 단계: ./infra/up.sh"
