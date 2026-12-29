#Requires -Version 5.1
<#
.SYNOPSIS
  제네시스 DH CarPlay / Android Auto 진단 로그 원클릭 수집기
.DESCRIPTION
  차량 내비 SD카드에서 진단 로그만 안전하게 모아 바탕화면에 ZIP 1개로 저장합니다.
  개인정보 보호를 위해 SerialNumber/bt addr/MAC/IP/이메일/휴대폰 번호/토큰 패턴은 자동 마스킹하지만,
  목적지·도로명·곡명 메타데이터, myip.sh 내용, ps 목록 등은 남으므로 공개 전 ZIP 내용을 확인하세요.
#>
param(
    [string]$Target = ""
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  제네시스 DH CarPlay + Android Auto 로그 수집기" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

function Find-NaviSD {
    $found = @()
    foreach ($d in [System.IO.DriveInfo]::GetDrives()) {
        if ($d.DriveType -eq 'Removable' -and $d.IsReady) {
            $root = $d.RootDirectory.FullName
            if ((Test-Path (Join-Path $root "DH_LOGS")) -or
                (Test-Path (Join-Path $root "cp-appupgrade.log")) -or
                (Test-Path (Join-Path $root "AA_INSTALL")) -or
                (Test-Path (Join-Path $root "GENESIS_DH_2014_DIS_Bluelink.ver"))) {
                $found += $root
            }
        }
    }
    return $found
}

$sdRoot = ""
if ($Target) {
    $t = $Target.Trim()
    if ($t -match '^[a-z]:?$') { $t = $t.TrimEnd(':') + ":\" }
    if (-not (Test-Path -LiteralPath $t -PathType Container)) {
        Write-Host "  [오류] 지정한 드라이브($t)를 찾을 수 없습니다." -ForegroundColor Red
        exit 1
    }
    $sdRoot = (Get-Item -LiteralPath $t).FullName
} else {
    $cands = @(Find-NaviSD)
    if ($cands.Count -eq 0) {
        Write-Host "  [오류] 내비게이션 SD카드를 찾지 못했습니다." -ForegroundColor Red
        Write-Host "  SD카드를 PC에 꽂은 뒤 다시 실행해 주세요." -ForegroundColor Yellow
        exit 1
    } elseif ($cands.Count -eq 1) {
        $sdRoot = $cands[0]
    } else {
        Write-Host "  여러 개의 SD카드가 발견되었습니다:" -ForegroundColor Yellow
        for ($i = 0; $i -lt $cands.Count; $i++) {
            Write-Host ("  [{0}] {1}" -f ($i + 1), $cands[$i])
        }
        $sel = Read-Host "  번호를 입력하세요"
        $idx = 0
        if ([int]::TryParse($sel, [ref]$idx) -and $idx -ge 1 -and $idx -le $cands.Count) {
            $sdRoot = $cands[$idx - 1]
        } else {
            Write-Host "  [취소] 잘못된 번호입니다." -ForegroundColor Red
            exit 1
        }
    }
}

Write-Host "  [확인] 내비 SD카드 감지: $sdRoot" -ForegroundColor Green

$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$stage = Join-Path $env:TEMP ("DH_Logs_" + [guid]::NewGuid().ToString("N"))

# 동적 바탕화면 경로 조회 (OneDrive 리디렉션 / D: 이동 / 한글 계정 모두 자동 대응; 쓰기 불가 시 현재 폴더로 폴백)
$outDir = ""
foreach ($cand in @(
    [Environment]::GetFolderPath("Desktop"),
    $PSScriptRoot,
    $env:USERPROFILE,
    $env:TEMP
)) {
    if ($cand -and (Test-Path $cand)) {
        try {
            $probe = Join-Path $cand (".dh_log_probe_" + $PID)
            [System.IO.File]::WriteAllText($probe, "ok")
            Remove-Item -Path $probe -Force -ErrorAction SilentlyContinue
            $outDir = $cand
            break
        } catch {}
    }
}
$zipPath = Join-Path $outDir ("DH_Logs_" + $stamp + ".zip")

New-Item -ItemType Directory -Path $stage -Force | Out-Null

$candidates = @(
    "DH_LOGS\dh-recover.log",
    "DH_LOGS\op-latest.log.pre-recover",
    "DH_LOGS\op-prev.log.pre-recover",
    "DH_LOGS\bus-diag-aahu.log.pre-recover",
    "DH_LOGS\bus-diag-dhcp.log.pre-recover",
    "DH_LOGS\cp-appupgrade.log.pre-recover",
    "DH_LOGS\boot-snapshot.log",
    "DH_LOGS\op-latest.log",
    "DH_LOGS\op-prev.log",
    "DH_LOGS\bus-diag-aahu.log",
    "DH_LOGS\bus-diag-dhcp.log",
    "cp-appupgrade.log",
    "dh-hwinfo.log",
    "diag-logs.txt",
    "diag-logs.txt.old",
    "AA_INSTALL\VERSION",
    "CP_INSTALL\VERSION",
    "IM_INSTALL\VERSION",
    "GENESIS_DH_2014_DIS_Bluelink.ver"
)

$copied = 0
$logCount = 0
$coverage = @("SD timestamps do not establish session time. Snapshots may overlap. Check the snapshot headers.",
              "OK = file copied, not a health verdict. Last snapshot per file. Missing optional files are expected.",
              "Status | SD path | SD modified UTC | AA sections with data")
$headers = [ordered]@{
    'AA' = '/rw_data/aahu/aahu[.]log'
    'HUD' = '/rw_data/aahu/hud[.]log'
    'UI' = '/rw_data/aahu/dh-ui[.]log'
    'VIDEO' = '/rw_data/aahu/video-mode[.]log'
    'MIC' = '(?:/rw_data/aahu/)?mic-diag[.]log'
    'MIC-ERR' = '(?:/tmp/aa-mic-err[.]log|aa-mic-err)'
    'VOICE-ERR' = '(?:/tmp/aa-voice-err[.]log|aa-voice-err [(]filtered[)])'
    'VOICE-PREV' = '(?:/tmp/aa-voice-err[.]tail|aa-voice-err [(]previous rotation[)])'
}
foreach ($rel in $candidates) {
    $src = Join-Path $sdRoot $rel
    if (Test-Path -LiteralPath $src -PathType Leaf) {
        $safeName = $rel -replace '\\', '_'
        $dst = Join-Path $stage $safeName
        try {
            $metadata = $rel -match '(VERSION|[.]ver)$'
            if ($rel -like '*.ver') {
                $raw = [string](Get-Content -LiteralPath $src -TotalCount 1)
                $dst = Join-Path $stage 'navi_version.txt'
            } else {
                $raw = [System.IO.File]::ReadAllText($src, [System.Text.Encoding]::UTF8)
            }
            if ([string]::IsNullOrWhiteSpace($raw)) {
                $coverage += "EMPTY | $rel"
                continue
            }
            $modified = (Get-Item -LiteralPath $src).LastWriteTimeUtc.ToString('u')
            # 개인정보 보호(자동 마스킹): 시리얼번호 / 블루투스·MAC 주소 / IPv4 / 이메일 / 휴대폰 번호 / 토큰·비밀값
            # 주의: 자동 마스킹은 완전하지 않습니다. 목적지·도로명·곡명 메타데이터, myip.sh 내용, ps 목록 등은 남습니다.
            $raw = [regex]::Replace($raw, '(?im)(SerialNumber:\s*)([A-Za-z0-9_-]{5,})', '${1}[REDACTED]')
            $raw = [regex]::Replace($raw, '(?im)(bt addr:\s*)([0-9A-Fa-f:-]{11,})', '${1}[REDACTED]')
            $raw = [regex]::Replace($raw, '(?<![0-9A-Fa-f:])[0-9A-Fa-f]{2}(?::[0-9A-Fa-f]{2}){5}(?![0-9A-Fa-f:])', '[REDACTED-MAC]')
            $raw = [regex]::Replace($raw, '\b(?:(?:25[0-5]|2[0-4][0-9]|1?[0-9]{1,2})\.){3}(?:25[0-5]|2[0-4][0-9]|1?[0-9]{1,2})\b', '[REDACTED-IP]')
            $raw = [regex]::Replace($raw, '(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b', '[REDACTED-EMAIL]')
            $raw = [regex]::Replace($raw, '(?<![0-9])01[016789][-\s.]?[0-9]{3,4}[-\s.]?[0-9]{4}(?![0-9])', '[REDACTED-PHONE]')
            $raw = [regex]::Replace($raw, '(?im)(\b(?:token|secret|password|passwd|passcode|apikey|api_key|authorization|bearer|cookie)\b\s*[:=]\s*["'']?(?:bearer\s+)?)([A-Za-z0-9._~+/=-]{6,})', '${1}[REDACTED]')
            [System.IO.File]::WriteAllText($dst, $raw, (New-Object System.Text.UTF8Encoding($false)))
            $sz = (Get-Item -LiteralPath $dst).Length
            Write-Host ("  [수집] {0} ({1:N0} bytes)" -f $rel, $sz) -ForegroundColor Gray
            $copied++
            if (-not $metadata) { $logCount++ }
            $sections = @()
            $snapshot = $raw
            if ($rel -like 'diag-logs.txt*') {
                # AppUpgrade appends; never attribute a previous snapshot to the last one.
                $marker = [regex]::Match($raw, '(?m)^=== snapshot .*? ===\r?$', 'RightToLeft')
                if ($marker.Success) { $snapshot = $raw.Substring($marker.Index) }
            }
            foreach ($name in $headers.Keys) {
                $pattern = '(?m)^--- ' + $headers[$name] + '(?: [(](?:tail [0-9]+|filtered)[)])? ---\r?\n(?!--- |=== )[^\r\n]+'
                if ($snapshot -match $pattern) { $sections += $name }
            }
            $coverage += "OK | $rel | $modified | $($sections -join ', ')"
        } catch {
            $coverage += "ERROR | $rel"
            Write-Host ("  [건너뜀] {0}: {1}" -f $rel, $_.Exception.Message) -ForegroundColor Yellow
        }
    } else {
        $coverage += "MISSING | $rel"
    }
}

if ($logCount -eq 0) {
    Remove-Item -LiteralPath $stage -Recurse -Force -ErrorAction SilentlyContinue
    Write-Host ""
    Write-Host "  [안내] SD카드에 수집할 차량 로그가 아직 없습니다." -ForegroundColor Yellow
    Write-Host "  차량에 SD카드를 꽂아 한 번 주행(또는 업데이트)한 뒤 다시 실행해 주세요." -ForegroundColor Yellow
    exit 1
}

# Preserve the collected ZIP even if the optional analyzer is missing or fails.
try {
    $report = & (Join-Path $PSScriptRoot 'check-logs.ps1') -Stage $stage
    $report | Set-Content -LiteralPath (Join-Path $stage 'diagnostics.txt') -Encoding UTF8
    $report | ForEach-Object { Write-Host $_ }
} catch {
    Write-Warning "자동 분석 실패. 수집한 로그는 보존합니다. $($_.Exception.Message)"
}
$coverage | Set-Content -LiteralPath (Join-Path $stage 'coverage.txt') -Encoding UTF8
if (Test-Path -LiteralPath $zipPath) {
    $zipPath = Join-Path $outDir ("DH_Logs_" + $stamp + "_" + [guid]::NewGuid().ToString("N") + ".zip")
}
try {
    $files = @(Get-ChildItem -LiteralPath $stage -File | ForEach-Object { $_.FullName })
    Compress-Archive -LiteralPath $files -DestinationPath $zipPath
} finally {
    Remove-Item -LiteralPath $stage -Recurse -Force -ErrorAction SilentlyContinue
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Green
Write-Host "  로그 수집 완료! (로그 $logCount 개, 버전 포함 $copied 개 파일, 시리얼·MAC·IP·이메일·전화·토큰 자동 가림)" -ForegroundColor Green
Write-Host "  ZIP의 coverage.txt에서 파일별 수집 상태와 마지막 스냅샷의 AA 로그 범위를 확인하세요."
Write-Host "  저장 위치: $zipPath" -ForegroundColor White
Write-Host "============================================================" -ForegroundColor Green
Write-Host ""
Write-Host "  [주의] 자동 가림은 완전하지 않습니다." -ForegroundColor Yellow
Write-Host "  로그에는 목적지·도로명·곡명 같은 사용 정보, myip.sh 내용, 실행 중인 앱(ps) 목록," -ForegroundColor Yellow
Write-Host "  차량/기기 식별 정보가 일부 남아 있을 수 있습니다." -ForegroundColor Yellow
Write-Host "  공개 이슈에 올리기 전 ZIP을 열어 개인정보가 없는지 꼭 확인하세요." -ForegroundColor Yellow
Write-Host ""
Write-Host "  [제출 방법]" -ForegroundColor Cyan
Write-Host "  1) GitHub 페이지 -> [Issues] -> [New issue] -> [버그 제보 / 로그 제출]"
Write-Host "  2) 자동으로 열린 폴더의 ZIP 파일 1개를 글쓰기 창에 마우스로 끌어다 놓으세요!"
Write-Host ""
try { Start-Process explorer.exe -ArgumentList "/select,`"$zipPath`"" } catch {}
