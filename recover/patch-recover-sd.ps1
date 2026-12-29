# Genesis DH 9.2" - Install Factory Stock Recovery AppUpgrade onto Navigation SD Card
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$src = Join-Path $here 'AppUpgrade'

function Test-IsElf([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return $false }
    $fs = [System.IO.File]::OpenRead($Path)
    try {
        if ($fs.Length -lt 4) { return $false }
        $buf = New-Object byte[] 4
        $null = $fs.Read($buf, 0, 4)
        return ($buf[0] -eq 0x7F -and $buf[1] -eq 0x45 -and $buf[2] -eq 0x4C -and $buf[3] -eq 0x46)
    } finally {
        $fs.Dispose()
    }
}

function Get-Md5Lower([string]$Path) {
    return (Get-FileHash -LiteralPath $Path -Algorithm MD5).Hash.ToLowerInvariant()
}

function Restore-PendingAppUpgrade([string]$Destination) {
    $previous = "$Destination.previous"
    foreach ($path in @($Destination, $previous)) {
        if ((Test-Path -LiteralPath $path) -and -not (Test-Path -LiteralPath $path -PathType Leaf)) {
            throw "AppUpgrade 경로가 파일이 아닙니다: $path"
        }
    }
    if (Test-Path -LiteralPath $previous -PathType Leaf) {
        if (Test-Path -LiteralPath $Destination -PathType Leaf) {
            Remove-Item -LiteralPath $previous -Force
        } else {
            Move-Item -LiteralPath $previous -Destination $Destination
        }
    }
}

function Remove-AppUpgradeResidue([string]$Destination) {
    # L4: remove stale residue left next to AppUpgrade by an interrupted PC copy
    # (AppUpgrade.previous, AppUpgrade.new-<guid>). Restore-PendingAppUpgrade has already
    # rolled .previous back, so anything matched here is junk. Regular files only.
    $root = Split-Path -Parent $Destination
    $leaf = Split-Path -Leaf $Destination
    $items = @(Get-ChildItem -LiteralPath $root -Force -File -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -eq ($leaf + '.previous') -or $_.Name -like ($leaf + '.new-*') })
    foreach ($item in $items) {
        try {
            Remove-Item -LiteralPath $item.FullName -Force -ErrorAction Stop
        } catch {
            Write-Host "  [경고] AppUpgrade 잔여 파일을 제거하지 못했습니다: $($item.Name) ($($_.Exception.Message))" -ForegroundColor Yellow
            continue
        }
        if (Test-Path -LiteralPath $item.FullName) {
            Write-Host "  [경고] 제거 후에도 남아 있습니다: $($item.FullName)" -ForegroundColor Yellow
            continue
        }
        Write-Host "  제거됨: $($item.Name)"
    }
}

function Publish-AppUpgrade([string]$Source, [string]$Destination, [string]$ExpectedHash) {
    Restore-PendingAppUpgrade $Destination
    $previous = "$Destination.previous"
    $stage = "$Destination.new-$([Guid]::NewGuid().ToString('N'))"
    try {
        Copy-Item -LiteralPath $Source -Destination $stage
        if ((Get-Md5Lower $stage) -ne $ExpectedHash) { throw "AppUpgrade 복사본 MD5 불일치" }
        if (Test-Path -LiteralPath $Destination -PathType Leaf) {
            Move-Item -LiteralPath $Destination -Destination $previous
        }
        try {
            Move-Item -LiteralPath $stage -Destination $Destination
        } catch {
            if (Test-Path -LiteralPath $previous -PathType Leaf) {
                # Do not overwrite a destination created by another process.
                if (-not (Test-Path -LiteralPath $Destination)) {
                    Move-Item -LiteralPath $previous -Destination $Destination
                }
            }
            throw
        }
        if (Test-Path -LiteralPath $previous -PathType Leaf) {
            Remove-Item -LiteralPath $previous -Force
        }
    } finally {
        if (Test-Path -LiteralPath $stage -PathType Leaf) {
            Remove-Item -LiteralPath $stage -Force -ErrorAction SilentlyContinue
        }
    }
}

function Test-IsNaviTarget([string]$Root) {
    return (Test-Path -LiteralPath (Join-Path $Root '.lge.upgrade.xml')) -or
           (Test-Path -LiteralPath (Join-Path $Root 'GENESIS_DH_2014_DIS_Bluelink.ver')) -or
           (Test-Path -LiteralPath (Join-Path $Root 'Bin\AppNavi'))
}

function Get-TargetDriveType([string]$Root) {
    # Works without elevation; used to hard-block confirmed internal (Fixed) drives when storage cmdlets cannot query.
    if ($Root -notmatch '^[A-Za-z]:\\$') { return 'Path' }
    try {
        $di = New-Object System.IO.DriveInfo($Root)
        return [string]$di.DriveType
    } catch {
        return 'Unknown'
    }
}

function Test-DrivePartition([string]$Root) {
    if ($Root -notmatch '^[A-Za-z]:\\$') { return $true }
    $dl = $Root.Substring(0, 1)
    try {
        $part = Get-Partition -DriveLetter $dl -ErrorAction Stop
        $disk = Get-Disk -Number $part.DiskNumber -ErrorAction Stop
        if ($disk.PartitionStyle -ne 'MBR') {
            Write-Host "  [경고] 파티션 형식이 $($disk.PartitionStyle) 입니다. 제네시스 DH 차량은 MBR(FAT32)만 인식합니다." -ForegroundColor Yellow
            return $false
        }
        if ($part.Offset -eq 0) {
            Write-Host "  [경고] Superfloppy 상태(Offset=0) -> 차량이 SD카드를 인식하지 못할 수 있습니다. Compare-Fix-SD 로 재구성 후 다시 시도하세요." -ForegroundColor Yellow
            return $false
        }
        if ($part.MbrType -notin @(11, 12)) {
            Write-Host "  [경고] MBR 파티션 타입이 잘못되었습니다: MbrType=$($part.MbrType) ($($part.Type)) -> 차량 인식 불가 가능." -ForegroundColor Yellow
            return $false
        }
        Write-Host "  [OK]   파티션 형식 정상: MBR / Offset=$($part.Offset/1024)KB / MbrType=$($part.MbrType)" -ForegroundColor Green
        return $true
    } catch {
        # Storage cmdlets need elevation (CIM AccessDenied) or may be unavailable: unverified, not bad. Continue.
        $ex = $_.Exception
        $msg = $ex.Message
        $dtype = Get-TargetDriveType $Root
        if ($dtype -eq 'Fixed') {
            Write-Host "  [ERROR] 고정 디스크(Fixed: $Root)에는 작업할 수 없습니다." -ForegroundColor Red
            return $false
        }
        $noAccess = ($ex -is [System.UnauthorizedAccessException]) -or
                    ($ex -is [System.Management.Automation.CommandNotFoundException]) -or
                    ($ex.GetType().Name -eq 'CimException') -or
                    ($msg -match '(?i)access|denied|cim|permission|not available|권한|액세스|not recognized|찾을 수 없습니다|not found')
        if ($noAccess) {
            Write-Host "  [경고] 비관리자 권한이라 파티션 검사 건너뜀 (관리자 PowerShell이면 MBR/Offset/MbrType까지 확인합니다)." -ForegroundColor Yellow
            Write-Host "  [경고] 파티션 조회 오류: $msg" -ForegroundColor Yellow
        } else {
            Write-Host "  [경고] 파티션 형식을 확인하지 못했습니다 - 파티션 검사 건너뜀: $msg" -ForegroundColor Yellow
        }
        if ($dtype -eq 'Removable') {
            Write-Host "  [OK]   대상 확인: 이동식 드라이브($Root) - 복원 SD 준비를 계속합니다." -ForegroundColor Green
        }
        return $true
    }
}

if (-not (Test-Path -LiteralPath $src -PathType Leaf)) {
    Write-Host "[ERROR] AppUpgrade 파일이 없습니다: $src" -ForegroundColor Red
    exit 1
}
if (Test-IsElf $src) {
    Write-Host "[ERROR] recover/AppUpgrade 가 순정 복원 스크립트가 아닌 ELF 바이너리입니다." -ForegroundColor Red
    exit 1
}
if (([System.IO.File]::ReadAllBytes($src)) -contains 13) {
    Write-Host "[ERROR] recover/AppUpgrade 에 CRLF가 포함되어 있습니다 (차량에서 실행 불가). LF 파일이 필요합니다." -ForegroundColor Red
    exit 1
}
$srcHash = Get-Md5Lower $src

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  제네시스 DH 완전 순정 복원 (Recover) SD카드 준비 도구" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "차량 내비게이션 SD카드를 PC에 꽂아 주세요."
Write-Host ""

$cands = @()
Get-PSDrive -PSProvider FileSystem | ForEach-Object {
    $root = $_.Root
    if ($root -ne 'C:\' -and (Test-IsNaviTarget $root)) {
        $cands += $root
    }
}

$target = ""
if ($cands.Count -eq 1) {
    $target = $cands[0]
    Write-Host "순정 내비 SD카드 자동 감지: $target" -ForegroundColor Green
} elseif ($cands.Count -gt 1) {
    Write-Host "감지된 SD카드 목록: $($cands -join ', ')" -ForegroundColor Yellow
}

$inp = Read-Host "대상 SD카드 드라이브 문자를 입력하세요 (예: E) [기본: $($target.TrimEnd('\'))]"
if ([string]::IsNullOrWhiteSpace($inp)) {
    if ([string]::IsNullOrWhiteSpace($target)) {
        Write-Host "[ERROR] 드라이브를 지정하지 않았습니다." -ForegroundColor Red
        exit 1
    }
} else {
    $drv = $inp.Trim().TrimEnd(':','\').ToUpper()
    if ($drv -notmatch '^[A-Za-z]$') {
        Write-Host "[ERROR] 드라이브 문자 1개(예: E)만 입력하세요: $inp" -ForegroundColor Red
        exit 1
    }
    $target = "${drv}:\"
}

if (-not (Test-Path -LiteralPath $target -PathType Container)) {
    Write-Host "[ERROR] 드라이브를 찾을 수 없습니다: $target" -ForegroundColor Red
    exit 1
}
if ($target -match '^[Cc]:\\$') {
    Write-Host "[ERROR] C:\ 드라이브는 선택할 수 없습니다." -ForegroundColor Red
    exit 1
}
if ((Test-Path -LiteralPath $target -PathType Container) -and (Get-TargetDriveType $target) -eq 'Fixed') {
    Write-Host "[ERROR] $target 는 고정 디스크(Fixed)입니다. 내비게이션 SD카드(이동식 드라이브)만 대상으로 합니다." -ForegroundColor Red
    exit 1
}

# SD 식별/안전 검사 (patch-sd.ps1 수준)
$idOk = Test-IsNaviTarget $target
if ($idOk) {
    Write-Host "  [OK]   내비 SD 식별 파일 확인 (.lge.upgrade.xml / .ver / Bin\AppNavi)" -ForegroundColor Green
} else {
    Write-Host "  [경고] $target 에서 .lge.upgrade.xml, GENESIS_DH_2014_DIS_Bluelink.ver, Bin\AppNavi 를 찾지 못했습니다." -ForegroundColor Yellow
    Write-Host "         제네시스 DH 순정 내비 SD카드가 맞는지 꼭 확인하세요. 잘못된 드라이브는 폴더가 삭제될 수 있습니다." -ForegroundColor Yellow
}
$partOk = Test-DrivePartition $target

Write-Host ""
Write-Host "대상: $target" -ForegroundColor Yellow
Write-Host "작업: 기존 패치 폴더(AA_INSTALL/CP_INSTALL/IM_INSTALL)를 제거하고"
Write-Host "      완전 순정 복원용 AppUpgrade를 SD카드 루트에 복사합니다."
Write-Host "      (순정 지도/파일, DH_LOGS, AppUpgrade.stock.bak 은 건드리지 않습니다)"
$ok = Read-Host "진행할까요? (Y/N)"
if ($ok -notmatch '^[Yy]') {
    Write-Host "취소되었습니다."
    exit 0
}
if ((-not $idOk) -or (-not $partOk)) {
    $yes = Read-Host "SD카드 확인에 경고가 있었습니다. 그래도 진행하려면 대문자 YES 를 입력하세요"
    if ($yes -cne 'YES') {
        Write-Host "[취소] 확인되지 않았습니다. 아무것도 변경하지 않았습니다." -ForegroundColor Yellow
        exit 1
    }
}

$lockPath = Join-Path $target '.dh-sd-write.lock'
try {
    $lock = [System.IO.File]::Open($lockPath, 'OpenOrCreate', 'ReadWrite', 'None')
} catch {
    Write-Host "  [실패] SD 작업 잠금 획득 실패: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

try {
    $failed = 0
    $dst = Join-Path $target 'AppUpgrade'
    try {
        Publish-AppUpgrade $src $dst $srcHash
        Remove-AppUpgradeResidue $dst
        Write-Host "  복사됨: $dst ($srcHash)" -ForegroundColor Green
    } catch {
        Write-Host "  [실패] AppUpgrade 복사/검증 실패: $($_.Exception.Message)" -ForegroundColor Red
        exit 1
    }

    foreach ($d in @('AA_INSTALL', 'CP_INSTALL', 'IM_INSTALL')) {
        $p = Join-Path $target $d
        if (Test-Path -LiteralPath $p) {
            try {
                Remove-Item -LiteralPath $p -Recurse -Force -ErrorAction Stop
                if (Test-Path -LiteralPath $p) { throw "제거 후에도 남아 있습니다." }
                Write-Host "  제거됨: $p"
            } catch {
                $failed++
                Write-Host "  [실패] 제거하지 못했습니다: $p ($($_.Exception.Message))" -ForegroundColor Red
            }
        }
    }
} finally {
    $lock.Dispose()
    try {
        if (Test-Path -LiteralPath $lockPath -PathType Leaf) {
            Remove-Item -LiteralPath $lockPath -Force -ErrorAction Stop
            Write-Host "  제거됨: $lockPath"
        }
    } catch {
        Write-Host "  [경고] 잠금 파일을 제거하지 못했습니다: $lockPath ($($_.Exception.Message))" -ForegroundColor Yellow
    }
}

Write-Host ""
if ($failed -gt 0) {
    Write-Host "==========================================================" -ForegroundColor Red
    Write-Host "  [FAIL] 순정 복원 SD 준비 실패 (실패 $failed 건)" -ForegroundColor Red
    Write-Host "==========================================================" -ForegroundColor Red
    Write-Host "  위의 실패 항목을 확인하세요. SD카드 잠금 스위치(쓰기 금지), 불량 섹터," -ForegroundColor Yellow
    Write-Host "  다른 프로그램의 폴더 점유 여부를 확인한 뒤 다시 실행하세요." -ForegroundColor Yellow
    exit 1
}

Write-Host "==========================================================" -ForegroundColor Green
Write-Host "  [PASS] 순정 복원 SD카드 준비 완료!" -ForegroundColor Green
Write-Host "==========================================================" -ForegroundColor Green
Write-Host "1. PC에서 SD카드를 안전하게 제거한 뒤 차량에 꽂으세요."
Write-Host "2. 차량 화면에서 [홈] -> [설정] -> [시스템 정보] -> [업데이트] 를 1회 누르세요."
Write-Host "3. 초록색 'DH FACTORY STOCK RESTORED OK!' 표시 후 재부팅하면"
Write-Host "   차량 내부 패치와 SD카드 패치 파일/AppUpgrade 까지 모두 제거되어 100% 순정으로 돌아갑니다."
Write-Host "   (차량 내부 또는 SD 정리가 실패하면 빨간 'STOCK RESTORE PARTIAL' 배너가 뜹니다)"
