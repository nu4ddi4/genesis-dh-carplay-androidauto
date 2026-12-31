$Repo = 'nu4ddi4/genesis-dh-carplay-androidauto'
$ReleaseBase = "https://github.com/$Repo/releases"

function Select-PublishedRelease($Items) {
    $Items | Where-Object {
        !$_.draft -and $_.published_at -and $_.tag_name -cmatch '\A[Rr]?\d+\.\d+\.\d+(?:-[a-zA-Z0-9.-]+)?\z' -and $_.tag_name.Length -le 60
    } | Sort-Object { [datetime]$_.published_at } -Descending | Select-Object -First 1
}

function Get-DHRelease {
    $url = "https://api.github.com/repos/$Repo/releases?per_page=10"
    try {
        $curl = Get-Command curl.exe -CommandType Application -ErrorAction SilentlyContinue
        if ($curl) {
            $raw = & $curl.Source -q -fsS --max-time 2.5 -A DH-Patcher/1 -H 'Accept: application/vnd.github+json' $url 2>$null
            if ($LASTEXITCODE -ne 0) { return }
            $json = $raw -join "`n"
        } else {
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            $client = New-Object Net.WebClient
            try {
                $client.Headers['User-Agent'] = 'DH-Patcher/1'
                $client.Headers['Accept'] = 'application/vnd.github+json'
                $task = $client.DownloadStringTaskAsync([uri]$url)
                if (!$task.Wait(2500)) { $client.CancelAsync(); return }
                $json = $task.Result
            } finally { $client.Dispose() }
        }
        Select-PublishedRelease (ConvertFrom-Json -InputObject $json -ErrorAction Stop)
    } catch { return }
}

function Test-NewRelease($LocalTag, $Release) {
    if (!$LocalTag -or !$Release) { return $false }
    $localName = $LocalTag.Trim() -replace '^R',''
    $remoteName = $Release.tag_name -replace '^R',''
    if ($localName -notmatch '^\d+\.\d+\.\d+(-[\w.-]+)?$') { return $false }
    $a = $localName -split '-',2
    $b = $remoteName -split '-',2
    if ([version]$a[0] -ne [version]$b[0]) { return [version]$b[0] -gt [version]$a[0] }
    if (!$a[1]) { return $false }
    if (!$b[1]) { return $true }
    if ($a[1] -match '^car-test\.(\d+)$') {
        $n = [double]$Matches[1]
        if ($b[1] -match '^car-test\.(\d+)$') { return [double]$Matches[1] -gt $n }
    }
    return $b[1] -ne $a[1]
}
