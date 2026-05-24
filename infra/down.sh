#!/usr/bin/env bash
# 로컬 인프라 정지. -v 옵션으로 volume 까지 삭제 (재시드).
# 사용: ./infra/down.sh        (정지만, 데이터 유지)
#       ./infra/down.sh -v     (volume 삭제 — 다음 부팅 시 init 스크립트 재실행)
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
docker compose -f infra/docker-compose.local.yml down "$@"
