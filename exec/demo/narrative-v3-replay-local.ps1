# 시연 v3 narrative 자동 replay (로컬 검증, PowerShell).
#
# v3 = v2 + multi-section TSP planner 가시화 (Action 1).
# 알림 발화는 v2 와 유사하게 두 단계로 분리 (stock_warning Action 1, expiry_critical Action 2).
#
# 시퀀스:
#   [Action 1] PLOTTER_ENTER → dwell (s-1 박스 3개 꺼냄 + s-2 박스 1개 입고) → PLOTTER_EXIT
#              → POST /scan-queue sections=[1,2] (multi-section, TSP planner 활성)
#              → s-1 SSS=3 → BE reconcile 6→3 → stock_warning (타이레놀)
#              → s-2 SSS=6 → BE reconcile 5→6 (1박스 입고 확정, 판콜에이 normal, 알림 없음)
#
#   [Action 2] PLOTTER_ENTER → dwell (s-1 박스 2개 보충, 1개 critical) → PLOTTER_EXIT
#              → POST /scan-queue sections=[1] (single — s-1 만 보충 확인)
#              → s-1 SSS=5 (1박스 +1d) → BE reconcile 3→5 + 새 batch 등록
#              → expiry_critical (타이레놀 critical 박스)
#              → stock_warning 은 현재 시스템에선 수동 close 필요 (향후 자동 close [[project-alert-auto-resolve]])
#
# 전제:
#   - DCA uvicorn (localhost:8801) up, per-section mock cycle 적용된 build
#   - backend uvicorn (localhost:8000) up
#   - 직전에 .\exec\demo\v3-setup-local.ps1 실행 (s-1 + s-2 6/6 baseline, cycle index 0)
#
# 사용:
#   .\exec\demo\narrative-v3-replay-local.ps1
#
# 종료 후: backend 로그 + mongo alerts 확인.

$ErrorActionPreference = 'Continue'

$DcaUrl    = if ($env:DCA_URL)    { $env:DCA_URL }    else { 'http://localhost:8801' }
$PlotterId = if ($env:PLOTTER_ID) { $env:PLOTTER_ID } else { 'plotter-001' }
$CameraId  = if ($env:CAMERA_ID)  { $env:CAMERA_ID }  else { 'camera-001' }

# action timing
$DwellSec     = if ($env:DWELL_SEC)      { [int]$env:DWELL_SEC }      else { 6 }
$ScanWaitSec  = if ($env:SCAN_WAIT_SEC)  { [int]$env:SCAN_WAIT_SEC }  else { 90 }
$BetweenActSec = if ($env:BETWEEN_SEC)   { [int]$env:BETWEEN_SEC }    else { 5 }

function Get-NowUtc { (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ') }

function Fire-Event {
    param([string]$EventType, [int]$Count)
    $body = @{
        event_type            = $EventType
        camera_id             = $CameraId
        plotter_id            = $PlotterId
        current_person_count  = $Count
        timestamp             = (Get-NowUtc)
    } | ConvertTo-Json -Compress
    try {
        $resp = Invoke-WebRequest -Method POST -Uri "$DcaUrl/event/access" `
                  -ContentType 'application/json' -Body $body -UseBasicParsing -ErrorAction Stop
        Write-Host "  -> POST /event/access $EventType (count=$Count) [$($resp.StatusCode)]"
    } catch {
        Write-Host "  ! POST /event/access $EventType 실패: $($_.Exception.Message)" -ForegroundColor Red
    }
}

function Fire-Scan {
    param([int[]]$Sections)
    $body = @{
        sections       = $Sections
        plotter_id     = $PlotterId
        trigger_source = 'access'
    } | ConvertTo-Json -Compress
    try {
        $resp = Invoke-RestMethod -Method POST -Uri "$DcaUrl/scan-queue" `
                  -ContentType 'application/json' -Body $body -ErrorAction Stop
        $secStr = $Sections -join ','
        Write-Host "  -> POST /scan-queue sections=[$secStr] -> scan_id=$($resp.scan_id) status=$($resp.status)"
    } catch {
        Write-Host "  FAIL POST /scan-queue: $($_.Exception.Message)" -ForegroundColor Red
    }
}

Write-Host ''
Write-Host "> v3 narrative replay (DCA=$DcaUrl plotter=$PlotterId)" -ForegroundColor Cyan
Write-Host ''

# DCA quick check
try {
    Invoke-WebRequest -Uri "$DcaUrl/" -TimeoutSec 5 -UseBasicParsing -ErrorAction Stop | Out-Null
} catch {
    Write-Host "FAIL DCA not responding ($DcaUrl) - check it is running" -ForegroundColor Red
    exit 1
}

# ─── Action 1 — s-1 take + s-2 input + multi-section scan ───────────────
Write-Host '=== Action 1 — 1st ENTER, s-1 take 3 boxes + s-2 input 1 box ===' -ForegroundColor Yellow
Fire-Event 'PLOTTER_ENTER' 1
Write-Host "  (dwell ${DwellSec}s — s-1 take + s-2 input simulation)"
Start-Sleep -Seconds $DwellSec
Fire-Event 'PLOTTER_EXIT' 0
Start-Sleep -Seconds 1
Fire-Scan -Sections @(1, 2)
Write-Host ''
Write-Host "  (waiting ${ScanWaitSec}s — multi-section scan + TSP planner + reconcile + alert fanout)"
Write-Host "  watch points:" -ForegroundColor DarkGray
Write-Host "    - DCA: 'plan_path: n=2 sections=[1, 2]' (TSP active, visible with --log-level info)" -ForegroundColor DarkGray
Write-Host "    - DCA: '[SSS DEMO STUB] section_id=1 ... count=3 barcode=20763000001136'" -ForegroundColor DarkGray
Write-Host "    - DCA: '[SSS DEMO STUB] section_id=2 ... count=6 barcode=20753000091136'" -ForegroundColor DarkGray
Write-Host "    - BE : s-1 stock_warning (Tylenol 6 to 3), s-2 reconcile 5 to 6 (Pankol-A input, no alert)" -ForegroundColor DarkGray
Start-Sleep -Seconds $ScanWaitSec

# ─── pause between Action 1 and Action 2 ────────────────────────────────
Write-Host ''
Write-Host "  (${BetweenActSec}s between actions — operator decision lag)" -ForegroundColor DarkGray
Start-Sleep -Seconds $BetweenActSec

# ─── Action 2 — s-1 refill (1 critical expiry) → single-section scan ────
Write-Host ''
Write-Host '=== Action 2 — 2nd ENTER, s-1 refill 2 boxes (1 critical expiry) ===' -ForegroundColor Yellow
Fire-Event 'PLOTTER_ENTER' 1
Write-Host "  (dwell ${DwellSec}s — s-1 refill simulation)"
Start-Sleep -Seconds $DwellSec
Fire-Event 'PLOTTER_EXIT' 0
Start-Sleep -Seconds 1
Fire-Scan -Sections @(1)
Write-Host ''
Write-Host "  (waiting ${ScanWaitSec}s — single-section scan + reconcile + expiry_critical fanout)"
Write-Host "  watch points:" -ForegroundColor DarkGray
Write-Host "    - DCA: section_id=1 only — TSP skipped (n=1)" -ForegroundColor DarkGray
Write-Host "    - DCA: '[SSS DEMO STUB] section_id=1 ... count=5 barcode=20763000001136'" -ForegroundColor DarkGray
Write-Host "    - BE : s-1 qty 3 to 5 recovered + new batch (qty=1, expiry=today+1d)" -ForegroundColor DarkGray
Write-Host "    - BE : expiry_critical (Tylenol critical box) fired" -ForegroundColor DarkGray
Write-Host "    - NOTE: stock_warning stays pending until manual close (current system)" -ForegroundColor DarkGray
Write-Host "      future auto-close — see project_alert_auto_resolve.md" -ForegroundColor DarkGray
Start-Sleep -Seconds $ScanWaitSec

Write-Host ''
Write-Host 'OK replay done. Verify:' -ForegroundColor Cyan
Write-Host '  - mongo alerts: 1x stock_warning (Action 1) + 1x expiry_critical (Action 2) pending'
Write-Host '  - mongo batches: s-1 total_qty=5 + new batch expiry=today+1d, s-2 total_qty=6'
Write-Host ''
