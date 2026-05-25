# 시연 v3 — local 검증 환경 setup (Windows PowerShell).
#
# v3 narrative (multi-section TSP 가시화):
#   시작: s-1 타이레놀 6/6 normal, s-2 판콜에이 6/6 normal
#   행동: 작업자 plotter zone 1회 ENTER → 두 칸 작업 → EXIT
#         → multi-section scan sections=[1,2] 한 번으로 두 알림 동시 발생
#     s-1 결과: count=3 (3개 꺼냄 시뮬) → stock_warning
#     s-2 결과: count=6 (변화 없음) + 1박스 critical(+1d) → expiry_critical
#
# v2 와 차별점:
#   - section 2 baseline 신규 추가 (판콜에이 tmp-20753000091136)
#   - mock cycle per-section (DCA 측 코드 변경 — 본 setup 시 DCA 재시작 필요 없음)
#   - 한 ENTER 사이클로 두 알림 동시 발생 → TSP planner 가시화
#
# 사용:
#   .\exec\demo\v3-setup-local.ps1
#
# 사전 조건:
#   - infra/docker-compose.local.yml 의 컨테이너 (aura-local-mongo/mysql/redis) up
#   - DCA uvicorn (localhost:8801) up — per-section mock cycle 코드 적용된 build
#   - backend uvicorn (localhost:8000) up
#
# 멱등: 같은 값으로 두 번 돌려도 결과 동일.

$ErrorActionPreference = 'Continue'

$DcaUrl    = if ($env:DCA_URL)    { $env:DCA_URL }    else { 'http://localhost:8801' }
$MysqlCtn  = if ($env:MYSQL_CTN)  { $env:MYSQL_CTN }  else { 'aura-local-mysql' }
$MongoCtn  = if ($env:MONGO_CTN)  { $env:MONGO_CTN }  else { 'aura-local-mongo' }
$RedisCtn  = if ($env:REDIS_CTN)  { $env:REDIS_CTN }  else { 'aura-local-redis' }
$MysqlPass = if ($env:MYSQL_PASS) { $env:MYSQL_PASS } else { 'local_dev_pw' }
$MongoPass = if ($env:MONGO_PASS) { $env:MONGO_PASS } else { 'local_dev_pw' }

$SiteId    = 'site-001'
$AdminUser = 'user-001'   # 02_data.sql 의 admin user

# section 1 — 타이레놀
$Sku1      = 'tmp-20763000001136'
$Barcode1  = '20763000001136'
$Section1  = 1
# section 2 — 판콜에이
$Sku2      = 'tmp-20753000091136'
$Barcode2  = '20753000091136'
$Section2  = 2

$StandardQty = 6
$TotalQty1   = 6   # s-1 타이레놀: baseline 6/6 normal (Action 1 에 3개 꺼내짐)
$TotalQty2   = 5   # s-2 판콜에이: baseline 5/6 (Action 1 에 1개 입고 → 6/6).
                   # standard_qty=6 일 때 5/6=83% 는 watch 범위지만, baseline 은 scan 전
                   # 이라 알림 미발화. Action 1 scan 후 6/6 normal 로 reconcile.

Write-Host ''
Write-Host '> 시연 v3 local setup (s-1 타이레놀 + s-2 판콜에이 6/6 baseline)' -ForegroundColor Cyan
Write-Host "   DCA       = $DcaUrl"
Write-Host "   mysql ctn = $MysqlCtn"
Write-Host "   mongo ctn = $MongoCtn"
Write-Host "   redis ctn = $RedisCtn"
Write-Host ''

# ── 1. MySQL: skus + capacity_settings UPSERT (s-1, s-2 동시) + sections 좌표 ──
# sections 좌표는 TSP planner 활성화 필수 — NULL 이면 _resolve_scan_order 가 skip.
# plotter XY 한계 430×620mm 기준으로 s-1 (100,200), s-2 (300,200) 배치 — 직선 거리 200mm.
Write-Host '[1/5] MySQL skus + capacity_settings + sections coords ...' -ForegroundColor Yellow
$mysqlScript = @"
INSERT IGNORE INTO skus
  (sku_id, site_id, sku_code, sku_name, sku_name_en, category, unit, barcode, safety_stock, is_active, is_temp)
VALUES
  ('$Sku1', '$SiteId', 'TYL-500', '타이레놀 500mg', 'Tylenol 500mg', NULL, NULL, '$Barcode1', 0, 1, 0),
  ('$Sku2', '$SiteId', 'PAN-A',   '판콜에이',       'Pankol-A',      NULL, NULL, '$Barcode2', 0, 1, 0);

INSERT INTO capacity_settings (site_id, sku_id, section_id, standard_qty, updated_by, created_at, updated_at)
VALUES
  ('$SiteId', '$Sku1', $Section1, $StandardQty, '$AdminUser', NOW(), NOW()),
  ('$SiteId', '$Sku2', $Section2, $StandardQty, '$AdminUser', NOW(), NOW())
ON DUPLICATE KEY UPDATE
  standard_qty = VALUES(standard_qty),
  updated_at   = NOW();

UPDATE sections SET x_mm = 100.0, y_mm = 200.0 WHERE section_id = $Section1 AND (x_mm IS NULL OR y_mm IS NULL);
UPDATE sections SET x_mm = 300.0, y_mm = 200.0 WHERE section_id = $Section2 AND (x_mm IS NULL OR y_mm IS NULL);

SELECT site_id, sku_id, section_id, standard_qty
  FROM capacity_settings
 WHERE site_id='$SiteId' AND sku_id IN ('$Sku1','$Sku2')
 ORDER BY section_id;

SELECT section_id, section_code, x_mm, y_mm FROM sections WHERE section_id IN ($Section1, $Section2);
"@
docker exec -i $MysqlCtn mysql --default-character-set=utf8mb4 -uroot -p"$MysqlPass" aura -e $mysqlScript
if ($LASTEXITCODE -eq 0) { Write-Host '  v capacity_settings updated' -ForegroundColor Green }
else { Write-Host '  ! MySQL 실패 (컨테이너/패스워드 확인)' -ForegroundColor Red }

# ── 2. Mongo batches UPSERT — s-1 baseline 6/6, s-2 baseline 5/6 ───────
Write-Host "[2/5] Mongo batches baseline (s-1 total_qty=$TotalQty1, s-2 total_qty=$TotalQty2) ..." -ForegroundColor Yellow
$batchesScript = @"
const today = new Date();

[
  {sku: '$Sku1', section: $Section1, qty: $TotalQty1, source: 'demo-v3-s1-baseline'},
  {sku: '$Sku2', section: $Section2, qty: $TotalQty2, source: 'demo-v3-s2-baseline'},
].forEach(function(b) {
  db.batches.updateOne(
    {site_id: '$SiteId', sku_id: b.sku},
    {`$set: {
      site_id:    '$SiteId',
      zone_id:    'zone-A',
      section_id: b.section,
      sku_id:     b.sku,
      total_qty:  b.qty,
      fefo_status: 'compliant',
      last_updated_at: today,
      batches: [{
        batch_id: 'batch-v3-' + b.sku,
        expiry_date: '2026-12-31',
        qty: b.qty,
        registered_at: today,
        source: b.source,
      }],
    }},
    {upsert: true}
  );
});

db.batches.find(
  {site_id: '$SiteId', sku_id: {`$in: ['$Sku1', '$Sku2']}},
  {sku_id: 1, section_id: 1, total_qty: 1, _id: 0}
).forEach(function(d) { print('  ' + JSON.stringify(d)); });
"@
docker exec -i $MongoCtn mongosh aura --quiet -u admin -p $MongoPass --authenticationDatabase admin --eval $batchesScript
if ($LASTEXITCODE -eq 0) { Write-Host '  v batches baseline set' -ForegroundColor Green }
else { Write-Host '  ! Mongo 실패' -ForegroundColor Red }

# ── 3. alerts pending → completed close (이전 시연 잔여 정리) ───────────
Write-Host '[3/5] alerts pending close ...' -ForegroundColor Yellow
$alertsScript = "const r = db.alerts.updateMany({status:'pending'},{`$set:{status:'completed',completed_at:new Date()}}); print('  closed=' + r.modifiedCount);"
docker exec $MongoCtn mongosh aura --quiet -u admin -p $MongoPass --authenticationDatabase admin --eval $alertsScript
if ($LASTEXITCODE -eq 0) { Write-Host '  v alerts closed' -ForegroundColor Green }

# ── 4. redis stock_status:* / expiry_status:* 삭제 (재발생 보장) ────────
Write-Host '[4/5] redis stock_status:* / expiry_status:* 삭제 ...' -ForegroundColor Yellow
$redisCmd = "redis-cli --scan --pattern 'stock_status:*' | xargs -r redis-cli DEL; redis-cli --scan --pattern 'expiry_status:*' | xargs -r redis-cli DEL"
docker exec $RedisCtn sh -c $redisCmd 2>&1 | Out-Null
if ($LASTEXITCODE -eq 0) { Write-Host '  v redis status 키 삭제' -ForegroundColor Green }
else { Write-Host '  ! redis 실패' -ForegroundColor Red }

# ── 5. DCA mock cycle reset (s-1, s-2 모두 index 0 부터) ────────────────
Write-Host '[5/5] DCA mock cycle reset (all sections) ...' -ForegroundColor Yellow
try {
    $resp = Invoke-RestMethod -Method POST -Uri "$DcaUrl/debug/sss-mock/reset" -ErrorAction Stop
    Write-Host "  v reset done — next: section=1 count=$($resp.next_count) barcode=$($resp.next_barcode)" -ForegroundColor Green
    $respAll = Invoke-RestMethod -Method GET -Uri "$DcaUrl/debug/sss-mock/state-all" -ErrorAction Stop
    foreach ($sid in $respAll.sections.PSObject.Properties.Name) {
        $s = $respAll.sections.$sid
        Write-Host ("     section={0} next_count={1} next_barcode={2}" -f $sid, $s.next_count, $s.next_barcode)
    }
} catch {
    Write-Host "  ! DCA 응답 실패: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host '     DCA uvicorn 떠있는지 확인 (port 8801) / per-section mock 적용된 build 인지 확인'
}

Write-Host ''
Write-Host 'v v3 setup 완료.' -ForegroundColor Cyan
Write-Host '   다음: .\exec\demo\narrative-v3-replay-local.ps1' -ForegroundColor Cyan
Write-Host ''