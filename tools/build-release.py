"""Build the two release assets outside the source tree, without publishing."""
from pathlib import Path
import hashlib
import re
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def build(out):
    tag = (ROOT / 'VERSION').read_text().strip()
    if not re.fullmatch(r'R\d+\.\d+\.\d+(-[A-Za-z0-9.-]+)?', tag):
        raise ValueError('Invalid VERSION')
    if ROOT == out or ROOT in out.parents:
        raise ValueError('Use an output directory outside the repository')
    out.mkdir(parents=True, exist_ok=True)
    package = out / ('Genesis_DH_CarPlay_AA_' + tag + '.zip')
    files = ['DH-Patcher.cmd', 'VERSION', 'README.txt', 'tools/dh-patcher.ps1', 'tools/update-check.ps1']
    # A local SD backup or log in the checkout must never enter a release.
    tracked = subprocess.check_output(
        ['git', 'ls-files', '-z', '--', 'sd_patch', 'recover'], cwd=ROOT)
    files.extend(n for n in tracked.decode('utf-8').split('\0') if n)
    with zipfile.ZipFile(package, 'w', zipfile.ZIP_DEFLATED) as z:
        for name in sorted(files):
            data = (ROOT / name).read_bytes()
            if name.endswith(('.ps1', '.cmd')):
                data = data.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
            z.writestr(name, data)
    header = r"""@echo off
setlocal
set "DH_BOOT=%~f0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "$src = [IO.File]::ReadAllText($env:DH_BOOT); & ([scriptblock]::Create(($src -split '(?m)^# ONLINE_BODY\r?$',2)[1]))"
set "rc=%errorlevel%"
pause
exit /b %rc%
# ONLINE_BODY
"""
    body = '\n'.join((ROOT / 'tools' / name).read_text(encoding='utf-8-sig')
                     for name in ('update-check.ps1', 'online.ps1'))
    online = out / 'DH-Patcher-Online.cmd'
    online.write_bytes((header + body + '\ntry { Start-Online } catch { Write-Error $_; exit 1 }\n')
                       .replace('\n', '\r\n').encode('ascii'))
    (out / 'SHA256SUMS.txt').write_bytes(''.join(
        hashlib.sha256(p.read_bytes()).hexdigest() + '  ' + p.name + '\n'
        for p in (package, online)).encode('ascii'))


if __name__ == '__main__':
    build(Path(sys.argv[1]).resolve())
