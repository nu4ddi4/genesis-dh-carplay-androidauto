#Requires -Version 5.1
[CmdletBinding(DefaultParameterSetName='Zip')]
param(
    [Parameter(Position=0,ParameterSetName='Zip')][string]$Zip,
    [Parameter(Mandatory,ParameterSetName='Collect')][string]$Stage
)
$ErrorActionPreference = 'Stop'

function Format-Result($Label, $Errors, $Observed, $Detail) {
    $status = if ($Errors) { 'WARN' } elseif ($Observed) { 'SEEN' } else { 'UNKNOWN' }
    "  [$status] $Label  $Detail"
}

function Get-SnapshotReport([string]$Text) {
    $src = ''
    $tls = $failed = $fatal = $frames = $drops = $pair = $partial = $clear = $hudErr = 0
    $idleVoice = $mix = $lost = $sink = $route = $alsa = $prior = 0
    # Bundle B signals: B1 decoder recovery grace/drop/urgent pulse, B2 native TTL retry/legacy fallback,
    # B4 OEM route yield + guard TTL retry, B5 AAHU_MIX_TAIL_MS config + speaker mix on->off duration.
    $b1grace = $b1extend = $b1drop = $b1pulse = 0
    $b2ttlretry = $b2legacy = $b2native = $b2natdisabled = $b2stallretry = $b2nativefail = 0
    $b4oemOn = $b4oemOff = $b4guardBlocked = $b4guardRetry = $b4hudOn = $b4hudOff = 0
    $b5cfg = 0; $b5tail = 200; $b5on = $b5off = $b5durCnt = 0
    $b5durSum = 0.0; $b5durMax = 0.0; $b5onTs = -1.0
    $block2 = $block5 = $pulseSent = $stable10 = $stable150 = 0
    $ttlReset = $rollback = $rc31 = $rc31Video = 0
    $ignoredStale = $ignoredFuture = $initDisabled = $initCan = $initFailed = 0
    $cfgBackup = $cfgLast = ''
    $adjust = @{invalid=0; overflow=0; clamp=0}
    $verLines = @()
    $skipAutoSync = 0
    foreach ($line in ($Text -split '\r?\n')) {
        # A legacy tail header is a whole line ("==> file <=="); a log body line that merely starts
        # with "==> " is NOT a section boundary and must stay in the current section.
        if ($line.StartsWith('--- ') -or $line.StartsWith('=== ') -or ($line -match '^==> .+ <==\s*$')) {
            $src = switch -Regex ($line) {
                '^--- /rw_data/aahu/aahu\.log (?:\(tail \d+\) )?---$' { 'aa' }
                '^--- /rw_data/aahu/hud\.log (?:\(tail \d+\) )?---$' { 'hud' }
                '^--- /rw_data/aahu/dh-ui\.log (?:\(tail \d+\) )?---$' { 'ui' }
                '^--- /rw_data/aahu/video-mode\.log (?:\(tail \d+\) )?---$' { 'vmd' }
                '^--- (?:/tmp/aa-voice-err\.log|aa-voice-err \(filtered\)) ---$' { 'voice' }
                '^--- (?:/tmp/aa-voice-err\.tail|aa-voice-err \(previous rotation\)) ---$' { 'prior' }
                '^--- AA mix config [(]latest[)] ---$' { 'config' }
                '^--- version ---$' { 'ver' }
                '^==> (?:/rw_data/aahu/video-mode|/tmp/aa-video-mode)\.log <==\s*$' { 'vmd' }
                default { '' }
            }
            continue
        }
        # A startup record may already have fallen outside the normal log tail.
        if ($src -eq 'config' -and $line -match '^\[\d+\.\d+\] (speaker mix tail = \d+ms.*)$') {
            $cfgBackup = $Matches[1]
        }
        # start-aa/start-cp date-prefixed lines (not [sec]-prefixed): SD auto-sync skipped / VERSION mismatch
        if ($src -eq 'aa' -and $line -match '(?:start-aa|start-cp): SD bundle .* skipping auto-sync') { $skipAutoSync++ }
        if ($src -in 'aa','hud' -and $line -match '^\[(?:aa-hud )?[\d.]+\] oem_route_init reason=(\w+) result=(\w+)') {
            if ($Matches[1] -eq 'can0_failed') { $initCan++ } else { $initDisabled++ }
            if ($Matches[2] -eq 'failed') { $initFailed++ }
        }
        if ($src -eq 'aa' -and $line -match '^\[(\d+\.\d+)\] (.*)$') {
            $aats = [double]$Matches[1]
            $msg = $Matches[2]
            if ($msg -match '^TLS up:') { $tls++ }
            if ($msg -match '^session ended: tls handshake') { $failed++ }
            # 'FATAL-WARN: ...' (thread creation) is not fatal; aahu die() logs 'FATAL <reason>'.
            if ($msg -match '^FATAL ') { $fatal++ }
            if ($msg -match '^video stats:') {
                if ($msg -match '\bframes=[1-9]\d*') { $frames++ }
                if ($msg -match '\bdrops=(\d{1,10})\b') { $drops += [long]$Matches[1] }
            }
            if ($msg -match '^voice: no working sink .*prompt dropped') { $lost++ }
            if ($msg -match '^voice streamer (pipe stalled|write broken|spawn failed|sink closed)') { $sink++ }
            # B1: immediate VideoFocus pulse after decoder loss
            if ($msg -match '^video: urgent decoder-lost IDR pulse') { $b1pulse++ }
            if ($msg -match '^video: .* -> pulsing VideoFocus for a fresh IDR') { $pulseSent++ }
            if ($msg -match '^idr_block gate_ms=2000\b') { $block2++ }
            if ($msg -match '^idr_block gate_ms=5000\b') { $block5++ }
            if ($msg -match '^decoder_recovered frames=10\b') { $stable10++ }
            if ($msg -match '^native_reset reason=frames150\b') { $stable150++ }
            if ($msg -match '^native_reset reason=ttl\b') { $ttlReset++ }
            if ($msg -match '^native transient stream restart \(rc=31\b') { $rc31++ }
            if ($msg -match '^oem_route_ignore reason=stale\b') { $ignoredStale++ }
            if ($msg -match '^oem_route_ignore reason=future\b') { $ignoredFuture++ }
            # B2: native decoder retry after a stall and TTL blacklist arming
            if ($msg -match '^native decoder .*retrying dh-h264dec once') { $b2stallretry++ }
            if ($msg -match '^native decoder disabled for TTL') { $b2natdisabled++ }
            # B4: OEM route yield and guarded-device retry
            if ($msg -match '^oem-route-active=1\b') { $b4oemOn++ }
            if ($msg -match '^oem-route-active=0\b') { $b4oemOff++ }
            if ($msg -match '^audio device belongs to.*guard retries in') { $b4guardBlocked++ }
            if ($msg -match '^audio device guard retry after \d+ms TTL') { $b4guardRetry++ }
            # B5: AAHU_MIX_TAIL_MS config line and speaker mix on->off durations
            if ($msg -match '^speaker mix tail = \d+ms') {
                $cfgLast = $msg
                if ($msg -match '^speaker mix tail = \d+ms action=(invalid|overflow|clamp)\b') { $adjust[$Matches[1]]++ }
            }
            if ($msg -match '^speaker mix on \(ch\d+\)') { $b5on++; $b5onTs = $aats }
            if ($msg -match '^speaker mix off \(ch\d+\)') {
                $b5off++
                if ($b5onTs -ge 0.0) {
                    $dur = ($aats - $b5onTs) * 1000.0
                    if ($dur -lt 0.0) { $dur += 1000000.0 }
                    $b5durCnt++; $b5durSum += $dur
                    if ($dur -gt $b5durMax) { $b5durMax = $dur }
                    $b5onTs = -1.0
                }
            }
        } elseif ($src -eq 'aa' -and $line -match '^\[aa-mix [\d.]+\] ') {
            if ($line -match 'navigation mix on sent') { $mix++ }
            if ($line -match 'mix (on|off) failed:|no micom on the session bus|amixer cset .* failed') { $route++ }
        } elseif ($src -eq 'ui' -and $line -match '^\[dh-ui/\w+ [\d.]+\] (.*)$') {
            $msg = $Matches[1]
            if ($msg -match '^video window disappeared -> holding host for [\d.]+s decoder-recovery grace') { $b1grace++ }
            if ($msg -match '^decoder restart active -> keeping .* session \(extend ') { $b1extend++ }
            if ($msg -match '^deactivate: .* session dropped') { $b1drop++ }
        } elseif ($src -eq 'ver') {
            if ($line -match '^(aahu|dhcp|imirror) \S') { $verLines += $line.Trim() }
        } elseif ($src -eq 'vmd') {
            if ($line -match 'native blacklist TTL \(\d+s\) expired -> retrying dh-h264dec') { $b2ttlretry++ }
            if ($line -match 'native_ttl_expired reason=clock_rollback\b') { $rollback++ }
            if ($line -match 'dh-h264dec transient restart \(rc=31\)') { $rc31Video++ }
            if ($line -match 'running legacy SW') { $b2legacy++ }
            if ($line -match 'running native \(') { $b2native++ }
            if ($line -match 'dh-h264dec (failed \(rc=|transient rc=\d+ twice)') { $b2nativefail++ }
        } elseif ($src -eq 'hud' -and $line -match '^\[aa-hud [\d.]+\] ') {
            if ($line -match 'HUD TX mtype=') {
                if ($line -match '0115=[a-f0-9]+\(1\) 0123=[a-f0-9]+\(1\)') { $pair++ } else { $partial++ }
            }
            if ($line -match 'HUD CLEAR \(') { $clear++ }
            if ($line -match 'can0 TX .* failed|can0 unavailable|CANTP key=.* failed|micom D-Bus unavailable') { $hudErr++ }
            if ($line -match 'oem-route-active=1\b') { $b4hudOn++ }
            if ($line -match 'oem-route-active=0\b') { $b4hudOff++ }
        } elseif ($src -eq 'voice' -and $line -match '^\s*(?:underrun!!!(?: \(at least [\d.]+ ms long\))?|aplay: playback:\d+: read error)\s*$') {
            $idleVoice++
        } elseif ($src -in 'voice','prior' -and $line -match 'busy|EBUSY|underrun|broken pipe|error|failed|cannot open') {
            if ($src -eq 'prior') { $prior++ } else { $alsa++ }
        }
    }
    Format-Result 'AA' ($failed+$fatal) $tls "TLS 연결 $tls / 협상 실패 $failed / 치명 오류 $fatal"
    Format-Result '영상' $drops $frames "프레임 수신 구간 $frames / 드롭 $drops"
    Format-Result 'HUD' ($partial+$hudErr) $pair "두 메시지 처리 $pair / 불완전 $partial / 해제 $clear / 통신 오류 $hudErr"
    if ($idleVoice) { "[SEEN] 안내음 대기 추정 (underrun/read error) $idleVoice 줄" }
    Format-Result '안내음' ($lost+$sink+$route+$alsa) $mix "믹스 요청 $mix / 누락 $lost / 출력 오류 $sink / 경로 오류 $route / ALSA 오류 줄 $alsa"
    if ($prior) { "  [WARN] 이전 안내음 로그의 ALSA 오류 줄 $prior (현재 집계 제외)" }
    # Bundle B lines are only emitted when the collected logs contain Bundle B signals.
    if (($b1grace + $b1extend + $b1drop + $b1pulse) -gt 0) {
        Format-Result 'B1 디코더 복구' $b1drop ($b1grace + $b1extend + $b1pulse) "grace $b1grace / 연장 $b1extend / 세션드롭 $b1drop / 긴급 IDR 펄스 $b1pulse"
    }
    if (($b2ttlretry + $b2legacy + $b2native + $b2natdisabled + $b2stallretry + $b2nativefail) -gt 0) {
        Format-Result 'B2 디코더 폴백' ($b2legacy + $b2natdisabled) ($b2ttlretry + $b2native + $b2stallretry + $b2nativefail) "native 기동 $b2native / TTL 재시도 $b2ttlretry / stall 재시도 $b2stallretry / 실패 $b2nativefail / legacy $b2legacy / TTL 차단 $b2natdisabled"
    }
    if (($b4oemOn + $b4oemOff + $b4guardBlocked + $b4guardRetry + $b4hudOn + $b4hudOff) -gt 0) {
        Format-Result 'B4 OEM 음성 양보' 0 ($b4oemOn + $b4oemOff + $b4guardBlocked + $b4guardRetry + $b4hudOn + $b4hudOff) "aahu OEM 양보 on/off $b4oemOn/$b4oemOff (hud $b4hudOn/$b4hudOff) / 가드 차단 $b4guardBlocked / TTL 재시도 $b4guardRetry"
    }
    if ($block2 + $block5 + $pulseSent + $stable10 + $stable150) {
        Format-Result 'B1 IDR' 0 1 "VideoFocus 펄스 $pulseSent / 차단 2초 $block2 5초 $block5 / 연속 10프레임 해제 $stable10 / 150프레임 초기화 $stable150"
    }
    if ($ttlReset + $rollback + $rc31 + $rc31Video) {
        Format-Result 'B2 재시도' $rollback 1 "TTL 카운터 초기화 $ttlReset / 시계 역행 $rollback / rc=31 aahu $rc31 영상 $rc31Video"
    }
    if ($ignoredStale + $ignoredFuture + $initDisabled + $initCan + $initFailed) {
        Format-Result 'B4 경로 플래그' ($ignoredStale + $ignoredFuture + $initCan + $initFailed) 1 "만료 무시 $ignoredStale / 미래 무시 $ignoredFuture / 비활성 초기화 $initDisabled / can0 실패 $initCan / 정리 실패 $initFailed"
    }
    # The dedicated copy and the tail can contain the very same startup line.
    if (!$cfgLast) {
        $cfgLast = $cfgBackup
        if ($cfgLast -match '^speaker mix tail = \d+ms action=(invalid|overflow|clamp)\b') { $adjust[$Matches[1]]++ }
    }
    if ($cfgLast -match '^speaker mix tail = (\d{1,5})ms\b') {
        $b5cfg = 1
        $b5tail = [int]$Matches[1]
    }
    if ($b5cfg -gt 0 -or ($b5on + $b5off) -gt 0) {
        $avg = 0
        if ($b5durCnt -gt 0) { $avg = [math]::Round($b5durSum / $b5durCnt) }
        $cfgTxt = '설정 미확인(수집 구간에 없음)'
        if ($b5cfg -gt 0) { $cfgTxt = "테일 ${b5tail}ms" }
        if ($cfgLast -match '^speaker mix tail = \d+ms action=(\w+) applied_ms=\d+ voice_tail_chunks=(\d+)') {
            $action = $Matches[1]
            $chunks = $Matches[2]
            Format-Result 'B5 설정' ($adjust.invalid + $adjust.overflow + $adjust.clamp) 1 "처리 $action / 적용 ${b5tail}ms / voice_tail_chunks=$chunks / 무효 $($adjust.invalid) 오버플로 $($adjust.overflow) 클램프 $($adjust.clamp)"
        }
        $b5note = ''
        if ($b5on -gt $b5off) { $b5note = " / OFF 누락 $($b5on - $b5off)회(믹스 고착 의심)" }
        Format-Result 'B5 믹스 테일' ($b5on -gt $b5off) ($b5cfg + $b5on + $b5off) "$cfgTxt / 믹스 ON $b5on OFF $b5off (구간 $b5durCnt 회 평균 ${avg}ms 최대 $([math]::Round($b5durMax))ms)$b5note"
    }
    if ($verLines.Count -gt 0) {
        Format-Result 'VERSION' 0 1 ($verLines -join ' | ')
    }
    if ($skipAutoSync -gt 0) {
        "  [WARN] SD 자동 동기화 건너뜀 $skipAutoSync 회 (SD VERSION이 비숫자·더 오래됨이거나 설치본 VERSION이 비숫자 - 위 VERSION 줄 확인)"
    }
}

function Get-LogReport($Name, [string]$Text) {
    if ($Name -like '*dh-recover.log') {
        $last = ($Text -split 'Genesis DH Factory Stock Recovery started')[-1]
        Format-Result '순정 복구' ($last -match 'Recovery PARTIAL|ERROR:|WARNING:') ($last -match 'Recovery COMPLETE') '마지막 복구 기록 기준'
    } elseif ($Name -like '*cp-appupgrade.log*') {
        $last = ($Text -split 'start \(uid=')[-1]
        Format-Result '설치' ($last -match 'one or more bundles FAILED|AA_INSTALL .*FAIL') ($last -match 'all bundles installed OK') '마지막 설치 기록 기준'
    } else {
        $last = ($Text -split '(?m)^=== snapshot [^\r\n]* ===\r?$')[-1]
        Get-SnapshotReport $last
    }
}

# Read only known collector output. Never extract or execute archive contents.
$names = @('DH_LOGS_op-latest.log','diag-logs.txt','cp-appupgrade.log','DH_LOGS_dh-recover.log',
           'DH_LOGS_boot-snapshot.log','DH_LOGS_op-prev.log','diag-logs.txt.old',
           'DH_LOGS_op-latest.log.pre-recover','DH_LOGS_op-prev.log.pre-recover',
           'DH_LOGS_cp-appupgrade.log.pre-recover')
$archive = $null
if (!$Stage) {
    if (!$Zip) {
        Add-Type -AssemblyName System.Windows.Forms
        $dialog = New-Object System.Windows.Forms.OpenFileDialog
        $dialog.Filter = 'DH Logs (*.zip)|*.zip'
        try {
            if ($dialog.ShowDialog() -ne 'OK') { return }
            $Zip = $dialog.FileName
        } finally { $dialog.Dispose() }
    }
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $archive = [IO.Compression.ZipFile]::OpenRead((Get-Item -LiteralPath $Zip).FullName)
}
try {
    $report = @(
        'DH Windows 진단 | 파일별 마지막 스냅샷'
        'WARN 오류 또는 불완전한 기록 / SEEN 동작 기록 / UNKNOWN 근거 부족'
        '파일별 시점이 다르고 기록이 겹칠 수 있습니다. 실제 HUD 표시와 스피커 출력은 별도 확인하세요.'
    )
    $found = 0
    foreach ($name in $names) {
        if ($archive) {
            $entry = $archive.GetEntry($name)
            if (!$entry) { continue }
            if ($entry.Length -gt 8MB) { $report += "[UNKNOWN] $name 8MB 초과"; continue }
            $reader = [IO.StreamReader]::new($entry.Open(), [Text.Encoding]::UTF8)
            try { $text = $reader.ReadToEnd() } finally { $reader.Dispose() }
        } else {
            $path = Join-Path $Stage $name
            if (!(Test-Path -LiteralPath $path -PathType Leaf)) { continue }
            if ((Get-Item -LiteralPath $path).Length -gt 8MB) { $report += "[UNKNOWN] $name 8MB 초과"; continue }
            $text = [IO.File]::ReadAllText($path)
        }
        if ([string]::IsNullOrWhiteSpace($text)) { continue }
        $found++
        $report += ''
        $report += "[$name]"
        $report += Get-LogReport $name $text
    }
    if (!$found) { $report += '[UNKNOWN] 분석 가능한 로그가 없습니다. DH-Patcher.cmd [3]로 생성한 ZIP인지 확인하세요.' }
    $report
} finally {
    if ($archive) { $archive.Dispose() }
}
