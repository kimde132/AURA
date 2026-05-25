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
        Write-Host "  ! POST /scan-queue 실패: $($_.Exception.Message)" -ForegroundColor Red
    }
}

Write-Host ''
Write-Host "> v3 narrative replay (DCA=$DcaUrl plotter=$PlotterId)" -ForegroundColor Cyan
Write-Host ''

# DCA quick check
try {
    Invoke-WebRequest -Uri "$DcaUrl/" -TimeoutSec 5 -UseBasicParsing -ErrorAction Stop | Out-Null
} catch {
    Write-Host "x DCA 응답 안 함 ($DcaUrl) - 실행 중인지 확인" -ForegroundColor Red
    exit 1
}

# ─── Action 1 — s-1 꺼냄 + s-2 점검 + multi-section scan ─────────────────
Write-Host '=== Action 1 — 사람 1차 ENTER, s-1 박스 3개 꺼냄 + s-2 박스 1개 입고 ===' -ForegroundColor Yellow
Fire-Event 'PLOTTER_ENTER' 1
Write-Host "  (dwell ${DwellSec}s — s-1 상단 박스 픽업 + s-2 하단 박스 1개 입고 시뮬)"
Start-Sleep -Seconds $DwellSec
Fire-Event 'PLOTTER_EXIT' 0
Start-Sleep -Seconds 1
Fire-Scan -Sections @(1, 2)
Write-Host ''
Write-Host "  (${ScanWaitSec}s 대기 — multi-section scan + TSP planner + reconcile + alert fanout)"
Write-Host "  관전 포인트:" -ForegroundColor DarkGray
Write-Host "    - DCA: 'plan_path: n=2 sections=[1, 2]' (TSP 활성, --log-level info 시 가시)" -ForegroundColor DarkGray
Write-Host "    - DCA: '[SSS DEMO STUB] section_id=1 ... count=3 barcode=20763000001136'" -ForegroundColor DarkGray
Write-Host "    - DCA: '[SSS DEMO STUB] section_id=2 ... count=6 barcode=20753000091136'" -ForegroundColor DarkGray
Write-Host "    - BE : s-1 stock_warning (타이레놀 6→3), s-2 reconcile 5→6 (판콜에이 입고 인식, 알림 없음)" -ForegroundColor DarkGray
Start-Sleep -Seconds $ScanWaitSec

# ─── Action 1 ↔ Action 2 사이 텀 ────────────────────────────────────────
Write-Host ''
Write-Host "  (${BetweenActSec}s 액션 간 대기 — 운영자가 보충 결정 / 작업자 보충 박스 준비)" -ForegroundColor DarkGray
Start-Sleep -Seconds $BetweenActSec

# ─── Action 2 — s-1 보충 (1개 critical 포함) → single-section scan ──────
Write-Host ''
Write-Host '=== Action 2 — 사람 2차 ENTER, s-1 보충 2개 (1개 critical expiry) ===' -ForegroundColor Yellow
Fire-Event 'PLOTTER_ENTER' 1
Write-Host "  (dwell ${DwellSec}s — 작업자 s-1 에 박스 2개 보충 시뮬)"
Start-Sleep -Seconds $DwellSec
Fire-Event 'PLOTTER_EXIT' 0
Start-Sleep -Seconds 1
Fire-Scan -Sections @(1)
Write-Host ''
Write-Host "  (${ScanWaitSec}s 대기 — single-section scan + reconcile + expiry_critical fanout)"
Write-Host "  관전 포인트:" -ForegroundColor DarkGray
Write-Host "    - DCA: section_id=1 only — TSP 안 돔 (n=1)" -ForegroundColor DarkGray
Write-Host "    - DCA: '[SSS DEMO STUB] section_id=1 ... count=5 barcode=20763000001136'" -ForegroundColor DarkGray
Write-Host "    - BE : s-1 qty 3→5 회복 + 새 batch(qty=1, expiry=오늘+1d) 등록" -ForegroundColor DarkGray
Write-Host "    - BE : expiry_critical (타이레놀 critical 박스) 발화" -ForegroundColor DarkGray
Write-Host "    - 주의: 현재 시스템은 보충 후에도 stock_warning pending 유지 (수동 close 필요)" -ForegroundColor DarkGray
Write-Host "      향후 자동 close 기능 별도 작업 — project_alert_auto_resolve.md 참조" -ForegroundColor DarkGray
Start-Sleep -Seconds $ScanWaitSec

Write-Host ''
Write-Host 'v replay 완료. 결과 검증:' -ForegroundColor Cyan
Write-Host '  - mongo alerts: stock_warning (Action 1) + expiry_critical (Action 2) 각 1건 pending 권장'
Write-Host '  - mongo batches: s-1 total_qty=5 + 새 batch expiry=오늘+1일, s-2 total_qty=6 변화 없음'
Write-Host ''
