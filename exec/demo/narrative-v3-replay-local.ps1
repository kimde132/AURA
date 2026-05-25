# 시연 v3 narrative 자동 replay (로컬 검증, PowerShell).
#
# v3 = v2 + section 2 추가 + multi-section scan 한 번으로 두 알림 동시.
#
# 시퀀스:
#   [Action 1] PLOTTER_ENTER → dwell (작업자가 s-1, s-2 둘 다 방문) → PLOTTER_EXIT
#              → POST /scan-queue sections=[1,2] (multi-section)
#              → TSP planner 가 순서 결정 → s-1, s-2 순차 scan
#              → s-1 mock: count=3 → 6→3 reconcile → stock_warning
#              → s-2 mock: count=6 (+1d 1박스) → expiry_critical
#
# 전제:
#   - DCA uvicorn (localhost:8801) up, per-section mock cycle 적용된 build
#   - backend uvicorn (localhost:8000) up
#   - 직전에 .\exec\demo\v3-setup-local.ps1 실행 (둘 다 6/6 baseline + cycle index 0)
#
# 사용:
#   .\exec\demo\narrative-v3-replay-local.ps1
#
# 종료 후: backend 로그 + mongo alerts 확인.

$ErrorActionPreference = 'Continue'

$DcaUrl    = if ($env:DCA_URL)    { $env:DCA_URL }    else { 'http://localhost:8801' }
$PlotterId = if ($env:PLOTTER_ID) { $env:PLOTTER_ID } else { 'plotter-001' }
$CameraId  = if ($env:CAMERA_ID)  { $env:CAMERA_ID }  else { 'camera-001' }

# action timing — v3 는 single ENTER 사이클이지만 두 section 작업이므로 dwell 길게.
$DwellSec    = if ($env:DWELL_SEC)     { [int]$env:DWELL_SEC }     else { 8 }
$ScanWaitSec = if ($env:SCAN_WAIT_SEC) { [int]$env:SCAN_WAIT_SEC } else { 90 }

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
        Write-Host "  ! POST /scan-queue 실패: $($_.Exception.Message)" -ForegroundColor Red
    }
}

Write-Host ''
Write-Host "> v3 narrative replay (DCA=$DcaUrl plotter=$PlotterId)" -ForegroundColor Cyan
Write-Host ''

# DCA quick check (cold start 첫 요청은 DNS resolution + import lazy load 로 느릴 수 있어 5s)
try {
    Invoke-WebRequest -Uri "$DcaUrl/" -TimeoutSec 5 -UseBasicParsing -ErrorAction Stop | Out-Null
} catch {
    Write-Host "x DCA 응답 안 함 ($DcaUrl) - 실행 중인지 확인" -ForegroundColor Red
    exit 1
}

Write-Host '=== Action 1 — 작업자 plotter zone 1회 진입, s-1 + s-2 모두 작업 ===' -ForegroundColor Yellow
Fire-Event 'PLOTTER_ENTER' 1
Write-Host "  (dwell ${DwellSec}s — 작업자가 s-1 에서 3개 꺼내고 s-2 점검 시뮬)"
Start-Sleep -Seconds $DwellSec
Fire-Event 'PLOTTER_EXIT' 0
Start-Sleep -Seconds 1
Fire-Scan -Sections @(1, 2)
Write-Host ''
Write-Host "  (${ScanWaitSec}s 대기 — DCA TSP planner + s-1 scan + s-2 scan + BE reconcile + alert fanout)"
Write-Host "  관전 포인트:" -ForegroundColor DarkGray
Write-Host "    - DCA 로그: 'plan_path: n=2 sections=[1, 2]' 또는 '[run_scan] TSP planner: ...'" -ForegroundColor DarkGray
Write-Host "    - DCA 로그: '[SSS DEMO STUB] overview section_id=1 ... count=3 barcode=20763000001136'" -ForegroundColor DarkGray
Write-Host "    - DCA 로그: '[SSS DEMO STUB] overview section_id=2 ... count=6 barcode=20753000091136'" -ForegroundColor DarkGray
Write-Host "    - BE  로그: stock_warning (s-1 타이레놀) + expiry_critical (s-2 판콜에이)" -ForegroundColor DarkGray
Start-Sleep -Seconds $ScanWaitSec

Write-Host ''
Write-Host 'v replay 완료. 결과 검증:' -ForegroundColor Cyan
Write-Host '   - mongo alerts pending 확인 (stock_warning + expiry_critical 각 1개씩 권장)'
Write-Host '   - DCA 로그에 TSP planner + section=2 mock 호출 모두 보이는지'
Write-Host ''