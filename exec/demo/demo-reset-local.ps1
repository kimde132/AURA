# 시연 v2 — local 검증 환경 reset 스크립트 (Windows PowerShell).
#
# 매 시연 사이 깨끗한 상태로 돌리기:
#   1. DCA mock SSS cycle reset → 다음 scan = cycle[0] = 3 부터
#   2. mongo batches 재시드 → total_qty=6, single batch baseline
#   3. alerts pending → completed close
#   4. redis stock_status:* / expiry_status:* 키 삭제 (alert 재발생 보장)
#
# 사용:
#   .\exec\demo\demo-reset-local.ps1
#
# 사전 조건:
#   - infra/docker-compose.local.yml 의 컨테이너 (aura-local-mongo/mysql/redis) up
#   - DCA uvicorn (localhost:8801) up
#   - PowerShell 실행 정책 허용 (필요 시: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`)
#
# default 값 (infra/.env.local.example 기준).
# 다르게 설정했으면 환경변수로 override:
#   $env:MONGO_PASS = 'your_pw'; .\exec\demo\demo-reset-local.ps1

$ErrorActionPreference = 'Continue'   # 개별 명령 실패해도 다음 진행

$DcaUrl    = if ($env:DCA_URL)    { $env:DCA_URL }    else { 'http://localhost:8801' }
$MongoCtn  = if ($env:MONGO_CTN)  { $env:MONGO_CTN }  else { 'aura-local-mongo' }
$RedisCtn  = if ($env:REDIS_CTN)  { $env:REDIS_CTN }  else { 'aura-local-redis' }
$MongoPass = if ($env:MONGO_PASS) { $env:MONGO_PASS } else { 'local_dev_pw' }
$SiteId    = 'site-001'
$SkuId     = '20763000001136'   # 타이레놀 500mg
$SectionId = 1

Write-Host ''
Write-Host '▶ 시연 v2 local reset' -ForegroundColor Cyan
Write-Host "   DCA       = $DcaUrl"
Write-Host "   mongo ctn = $MongoCtn"
Write-Host "   redis ctn = $RedisCtn"
Write-Host ''

# ── 1. DCA mock SSS cycle reset ──────────────────────────────────────
Write-Host '[1/4] DCA mock SSS cycle reset ...' -ForegroundColor Yellow
try {
    $resp = Invoke-RestMethod -Method POST -Uri "$DcaUrl/debug/sss-mock/reset" -ErrorAction Stop
    Write-Host "  ✓ next_count=$($resp.next_count) (cycle[$($resp.next_index)])" -ForegroundColor Green
} catch {
    Write-Host "  ⚠️ DCA 응답 실패: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host '     DCA uvicorn 떠있는지 확인 (port 8801).'
}

# ── 2. mongo batches 재시드 (qty=6, single baseline batch) ───────────
Write-Host '[2/4] mongo batches 재시드 (total_qty=6) ...' -ForegroundColor Yellow
$batchesScript = @"
db.batches.updateOne(
  {site_id:'$SiteId', sku_id:'$SkuId'},
  {`$set: {
    site_id:    '$SiteId',
    zone_id:    'zone-A',
    section_id: $SectionId,
    sku_id:     '$SkuId',
    total_qty:  6,
    fefo_status: 'compliant',
    last_updated_at: new Date(),
    batches: [{
      batch_id: 'batch-v2-baseline',
      expiry_date: '2026-12-31',
      qty: 6,
      registered_at: new Date(),
      source: 'demo-v2-baseline',
    }],
  }},
  {upsert: true}
);
print('  modified=' + db.batches.findOne({site_id:'$SiteId',sku_id:'$SkuId'},{total_qty:1}).total_qty);
"@
docker exec $MongoCtn mongosh aura --quiet -u admin -p $MongoPass --authenticationDatabase admin --eval $batchesScript
if ($LASTEXITCODE -eq 0) { Write-Host '  ✓ batches reset' -ForegroundColor Green }
else { Write-Host '  ⚠️ mongo 명령 실패 (컨테이너 / password 확인)' -ForegroundColor Red }

# ── 3. alerts pending → completed close ──────────────────────────────
Write-Host '[3/4] alerts pending close ...' -ForegroundColor Yellow
$alertsScript = "const r = db.alerts.updateMany({status:'pending'},{`$set:{status:'completed',completed_at:new Date()}}); print('  closed=' + r.modifiedCount);"
docker exec $MongoCtn mongosh aura --quiet -u admin -p $MongoPass --authenticationDatabase admin --eval $alertsScript
if ($LASTEXITCODE -eq 0) { Write-Host '  ✓ alerts closed' -ForegroundColor Green }

# ── 4. redis status 캐시 정리 (alert state machine prev 잔존 제거) ────
Write-Host '[4/4] redis stock_status:* / expiry_status:* 삭제 ...' -ForegroundColor Yellow
$redisCmd = "redis-cli --scan --pattern 'stock_status:*' | xargs -r redis-cli DEL; redis-cli --scan --pattern 'expiry_status:*' | xargs -r redis-cli DEL"
docker exec $RedisCtn sh -c $redisCmd 2>&1 | Out-Null
if ($LASTEXITCODE -eq 0) { Write-Host '  ✓ redis status 키 삭제' -ForegroundColor Green }
else { Write-Host '  ⚠️ redis 명령 실패' -ForegroundColor Red }

Write-Host ''
Write-Host '✓ 시연 reset 완료. FE 새로고침 후 #/sim 에서 ▶ 재생.' -ForegroundColor Cyan
Write-Host ''
