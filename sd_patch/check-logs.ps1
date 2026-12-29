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
    $mix = $lost = $sink = $route = $alsa = $prior = 0
    foreach ($line in ($Text -split '\r?\n')) {
        if ($line.StartsWith('--- ') -or $line.StartsWith('=== ')) {
            $src = switch -Regex ($line) {
                '^--- /rw_data/aahu/aahu\.log (?:\(tail \d+\) )?---$' { 'aa' }
                '^--- /rw_data/aahu/hud\.log (?:\(tail \d+\) )?---$' { 'hud' }
                '^--- (?:/tmp/aa-voice-err\.log|aa-voice-err \(filtered\)) ---$' { 'voice' }
                '^--- (?:/tmp/aa-voice-err\.tail|aa-voice-err \(previous rotation\)) ---$' { 'prior' }
                default { '' }
            }
            continue
        }
        if ($src -eq 'aa' -and $line -match '^\[\d+\.\d+\] (.*)$') {
            $msg = $Matches[1]
            if ($msg -match '^TLS up:') { $tls++ }
            if ($msg -match '^session ended: tls handshake') { $failed++ }
            if ($msg -match '^FATAL\b') { $fatal++ }
            if ($msg -match '^video stats:') {
                if ($msg -match '\bframes=[1-9]\d*') { $frames++ }
                if ($msg -match '\bdrops=(\d{1,10})\b') { $drops += [long]$Matches[1] }
            }
            if ($msg -match '^voice: no working sink .*prompt dropped') { $lost++ }
            if ($msg -match '^voice streamer (pipe stalled|write broken|spawn failed|sink closed)') { $sink++ }
        } elseif ($src -eq 'aa' -and $line -match '^\[aa-mix [\d.]+\] ') {
            if ($line -match 'navigation mix on sent') { $mix++ }
            if ($line -match 'mix (on|off) failed:|no micom on the session bus|amixer cset .* failed') { $route++ }
        } elseif ($src -eq 'hud' -and $line -match '^\[aa-hud [\d.]+\] ') {
            if ($line -match 'HUD TX mtype=') {
                if ($line -match '0115=[a-f0-9]+\(1\) 0123=[a-f0-9]+\(1\)') { $pair++ } else { $partial++ }
            }
            if ($line -match 'HUD CLEAR \(') { $clear++ }
            if ($line -match 'can0 TX .* failed|can0 unavailable|CANTP key=.* failed|micom D-Bus unavailable') { $hudErr++ }
        } elseif ($src -in 'voice','prior' -and $line -match 'busy|EBUSY|underrun|broken pipe|error|failed|cannot open') {
            if ($src -eq 'prior') { $prior++ } else { $alsa++ }
        }
    }
    Format-Result 'AA' ($failed+$fatal) $tls "TLS 연결 $tls / 협상 실패 $failed / 치명 오류 $fatal"
    Format-Result '영상' $drops $frames "프레임 수신 구간 $frames / 드롭 $drops"
    Format-Result 'HUD' ($partial+$hudErr) $pair "두 메시지 처리 $pair / 불완전 $partial / 해제 $clear / 통신 오류 $hudErr"
    Format-Result '안내음' ($lost+$sink+$route+$alsa) $mix "믹스 요청 $mix / 누락 $lost / 출력 오류 $sink / 경로 오류 $route / ALSA 오류 줄 $alsa"
    if ($prior) { "  [WARN] 이전 안내음 로그의 ALSA 오류 줄 $prior (현재 집계 제외)" }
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
    if (!$found) { $report += '[UNKNOWN] 분석 가능한 로그가 없습니다. Collect-Logs.cmd로 생성한 ZIP인지 확인하세요.' }
    $report
} finally {
    if ($archive) { $archive.Dispose() }
}
