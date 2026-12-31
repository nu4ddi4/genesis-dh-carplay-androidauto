param($Dir)
$ErrorActionPreference = 'Stop'
foreach ($script in Get-ChildItem -Path $PSScriptRoot -Filter *.ps1) {
    $errors = $null
    [void][Management.Automation.Language.Parser]::ParseFile($script.FullName, [ref]$null, [ref]$errors)
    if ($errors) { throw "$errors" }
}
. "$PSScriptRoot/update-check.ps1"
. "$PSScriptRoot/online.ps1"
$items = @(
    @{tag_name='R1.1.3-car-test.2'; published_at='2026-12-31'; prerelease=$true}
    @{tag_name='R1.1.4'; published_at='2027-01-01'; draft=$true}
    @{tag_name='R1.1.2'; published_at='2026-12-30'}
)
$rel = Select-PublishedRelease $items
if (!$rel.prerelease -or !(Test-NewRelease 'R1.1.3-car-test.1' $rel)) { throw 'Missing prerelease' }
foreach ($tag in 'R1.1.3-car-test.2','R1.1.3-car-test.10','R1.1.3','R2.0.0') {
    if (Test-NewRelease $tag $rel) { throw "Unexpected update for $tag" }
}
$src = [IO.File]::ReadAllText("$Dir/DH-Patcher-Online.cmd")
[void][scriptblock]::Create(($src -split '(?m)^# ONLINE_BODY\r?$',2)[1])
$zip = Get-ChildItem -LiteralPath $Dir -Filter *.zip | Select-Object -First 1
Confirm-Package $Dir $zip.Name
[IO.File]::AppendAllText($zip.FullName, 'x')
try { Confirm-Package $Dir $zip.Name; throw 'Accepted modified archive' }
catch { if ($_.Exception.Message -notlike 'SHA-256 mismatch*') { throw } }
