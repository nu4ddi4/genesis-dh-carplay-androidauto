param([switch]$NoUpdateCheck)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
. "$PSScriptRoot/update-check.ps1"
$root = Split-Path -Parent $PSScriptRoot
$sd = Join-Path $root 'sd_patch'
$versionFile = Join-Path $root VERSION
$tag = Get-Content -LiteralPath $versionFile -First 1 -ErrorAction SilentlyContinue
$display = $tag
if (!$display) { $display = Get-Content "$sd/payload/AA_INSTALL/VERSION" -First 1 -ErrorAction SilentlyContinue }
$new = $false
if (!$NoUpdateCheck -and $env:DH_NO_UPDATE_CHECK -ne '1' -and !(Test-Path -LiteralPath "$root/no-update-check")) {
    try {
        $release = Get-DHRelease
        $new = Test-NewRelease $tag $release
    } catch { $new = $false }
}
Write-Host "Genesis DH CarPlay + Android Auto   $display"
if ($new) {
    $label = if ($release.prerelease) { ' (프리릴리즈)' } else { '' }
    Write-Host "새 버전 $($release.tag_name)$label · [9] 릴리즈 페이지 열기" -ForegroundColor Cyan
}
Write-Host @'
[1] 패치 적용
[2] 상태·무결성 점검
[3] 로그 수집 + 즉시 판정
[4] 완전 순정 복원 (차량에서 업데이트 1회 필요)
[0] 종료
'@
$choice = Read-Host '선택'
switch ($choice) {
    '1' { & "$sd/patch-sd.ps1" -Action apply }
    '2' { & "$sd/patch-sd.ps1" -Action verify }
    '3' { & "$sd/collect-logs.ps1" }
    '4' {
        if (!(Test-Path -LiteralPath "$root/recover/AppUpgrade" -PathType Leaf)) {
            throw 'recover/AppUpgrade 파일이 없어 완전 복원을 중단합니다. 전체 ZIP을 다시 풀어 주세요.'
        }
        & "$sd/patch-sd.ps1" -Action restore
    }
    '9' { if ($new) { Start-Process "$ReleaseBase/tag/$($release.tag_name)" } }
    '0' { return }
    default { throw '표시된 메뉴 번호를 입력해 주세요.' }
}
