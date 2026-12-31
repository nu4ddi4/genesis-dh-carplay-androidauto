function Get-Asset($Release, $Name, $Dir) {
    $assets = @($Release.assets | Where-Object { $_.name -ceq $Name })
    $url = "$ReleaseBase/download/$($Release.tag_name)/$Name"
    if ($assets.Count -ne 1 -or $assets[0].browser_download_url -cne $url) {
        throw "Missing or invalid asset: $Name"
    }
    Write-Host "Downloading $Name"
    $file = Join-Path $Dir $Name
    if (Get-Command curl.exe -CommandType Application -ErrorAction SilentlyContinue) {
        & curl.exe -q -fL --proto '=https' --max-time 120 -o $file $url
        if ($LASTEXITCODE) { throw 'Download failed' }
    } else {
        Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $file -TimeoutSec 120
    }
}

function Get-PackageHash($Path) {
    # Windows PowerShell may inherit a PSModulePath without Get-FileHash.
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        $stream = [IO.File]::OpenRead($Path)
        try { return [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-', '') }
        finally { $stream.Dispose() }
    } finally { $sha.Dispose() }
}

function Confirm-Package($Dir, $Name) {
    $pattern = '^([a-fA-F0-9]{64})  ' + [regex]::Escape($Name) + '$'
    $lines = @(Get-Content -LiteralPath "$Dir/SHA256SUMS.txt" | Where-Object { $_ -cmatch $pattern })
    if ($lines.Count -ne 1 -or (Get-PackageHash "$Dir/$Name") -ne $lines[0].Substring(0,64)) {
        throw 'SHA-256 mismatch. Refusing to run.'
    }
}

function Start-Online {
    $ErrorActionPreference = 'Stop'
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $rel = Get-DHRelease
    if (!$rel) { throw 'GitHub unavailable. Use the offline ZIP instead.' }
    $name = "Genesis_DH_CarPlay_AA_$($rel.tag_name).zip"
    $dir = Join-Path ([IO.Path]::GetTempPath()) ("DH-Patcher-" + [guid]::NewGuid().ToString('N'))
    $null = New-Item -ItemType Directory -Path $dir
    $keep = $false
    try {
        Get-Asset $rel $name $dir
        Get-Asset $rel 'SHA256SUMS.txt' $dir
        Confirm-Package $dir $name
        $app = Join-Path $dir app
        Expand-Archive -LiteralPath "$dir/$name" -DestinationPath $app
        foreach ($item in 'DH-Patcher.cmd','tools/dh-patcher.ps1','VERSION') {
            if (!(Test-Path -LiteralPath "$app/$item" -PathType Leaf)) { throw "Missing $item" }
        }
        if ((Get-Content -LiteralPath "$app/VERSION" -First 1) -cne $rel.tag_name) { throw 'Version mismatch' }
        & powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File "$app/tools/dh-patcher.ps1" -NoUpdateCheck
        $rc = $LASTEXITCODE
        $keep = (Read-Host "Keep temporary patcher in $dir ? [y/N]") -eq 'y'
        if ($rc) { throw "Patcher exited with code $rc" }
    } finally {
        if (!$keep) { Remove-Item -LiteralPath $dir -Recurse -Force }
    }
}
