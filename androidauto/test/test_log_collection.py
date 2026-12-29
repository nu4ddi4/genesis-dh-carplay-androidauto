"""Run the SD log collector on synthetic files using PowerShell Core on Linux."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]
COLLECT = ROOT / 'sd_patch/collect-logs.ps1'
SUPERVISOR = (ROOT / 'androidauto/car/start-aa.sh').read_text()


@unittest.skipUnless(shutil.which('pwsh') and os.name == 'posix', 'needs pwsh on Unix')
class LogCollection(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)
        self.sd = self.work / '모의 SD'
        self.write('AA_INSTALL/VERSION', 'R1.1.1')
        self.write('GENESIS_DH_2014_DIS_Bluelink.ver', 'SW1\nPRIVATE_LINE')
        # Keep output inside the fixture and suppress the Explorer launch.
        script = COLLECT.read_text(encoding='utf-8-sig')
        script = script.replace('[Environment]::GetFolderPath("Desktop")', '$PSScriptRoot')
        script = script.replace('try { Start-Process explorer.exe', '# try { Start-Process explorer.exe')
        self.script = self.work / COLLECT.name
        self.script.write_text(script)
        shutil.copy(COLLECT.with_name("check-logs.ps1"), self.work)

    def write(self, name, data):
        p = self.sd / name
        p.parent.mkdir(exist_ok=True, parents=True)
        p.write_text(data)

    def collect(self, *args, code=0):
        result = subprocess.run(['pwsh', '-NoProfile', '-File', self.script, *args],
                                env=dict(os.environ, TEMP=str(self.work), HOME=str(self.work)),
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return list(self.work.glob('*.zip'))

    def test_no_data(self):
        self.write('DH_LOGS/op-latest.log', '  \n')
        self.assertEqual(self.collect('-Target', self.sd, code=1), [])

    def test_mix_config_outside_all_three_tails(self):
        source = self.work / 'rw_data/aahu/aahu.log'
        source.parent.mkdir(parents=True)
        source.write_text('[0.100] speaker mix tail = 200ms\n'
                          '[0.200] speaker mix tail = 20ms action=clamp applied_ms=20 voice_tail_chunks=1 raw="0" truncated=0\n'
                          + '[1.000] video stats: frames=5 drops=0\n' * 180
                          + '[2.000] speaker mix on (ch5)\n[2.100] speaker mix off (ch5)\n')
        export = (ROOT / 'sd_patch/payload/AppUpgrade').read_text()
        for script, dest, count in [(SUPERVISOR, 'DH_LOGS/op-latest.log', 150),
                                    (SUPERVISOR, 'DH_LOGS/boot-snapshot.log', 100),
                                    (export, 'diag-logs.txt', 160)]:
            end = script.index(' (tail %d) ---' % count)
            start = script.rindex('echo "--- AA mix config (latest) ---"', 0, end)
            loop = script[start:script.index('done', end) + 4]
            loop = loop.replace('/rw_data/', './rw_data/').replace('/tmp/', './tmp/')
            snapshot = subprocess.check_output(['dash', '-c', loop], cwd=self.work, text=True)
            self.assertEqual(snapshot.count('speaker mix tail'), 1)
            self.assertIn('action=clamp', snapshot)
            self.write(dest, snapshot.replace('./rw_data/', '/rw_data/'))
        [archive] = self.collect('-Target', self.sd)
        with zipfile.ZipFile(archive) as z:
            report = z.read('diagnostics.txt').decode('utf-8-sig')
        self.assertEqual(report.count('voice_tail_chunks=1 / 무효 0 오버플로 0 클램프 1'), 3)
        self.assertEqual(report.count('테일 20ms / 믹스 ON 1 OFF 1'), 3)
        self.assertNotIn('구버전', report)

    def test_rotation_and_scope(self):
        source = self.work / 'aa-voice-err.log'
        source.write_text('x' * 33000 + '\n' + ''.join('err%d\n' % i for i in range(45)))
        cap = SUPERVISOR.split('cap_voice_err() {')[1].split('\n}')[0]
        subprocess.run(['dash', '-c', cap.replace('/tmp/', str(self.work) + '/')], check=True)
        self.assertEqual(source.read_bytes(), b'')
        tail = (self.work / 'aa-voice-err.tail').read_text()
        self.assertEqual(tail.splitlines(), ['err%d' % i for i in range(5, 45)])
        self.write('DH_LOGS/op-latest.log', '--- aa-voice-err (previous rotation) ---\n' + tail +
                   '--- /rw_data/aahu/aahu.log (tail 150) ---\n[1.123] TLS up: test\n'
                   '--- /rw_data/aahu/hud.log (tail 150) ---\n--- /rw_data/dhcp/hud.log (tail 150) ---\nCP only\n')
        # Exercise the actual one-time vehicle export loop against only temporary paths.
        export = (ROOT / 'sd_patch/payload/AppUpgrade').read_text()
        loop = export[export.index('    for tf in /rw_data/aahu/video-mode.log'):].split('    done', 1)[0]
        loop = loop.replace('/tmp/', './').replace('/rw_data/', './rw_data/') + '    done'
        loop = loop.replace('echo "--- $tf ---"', 'echo "--- /tmp/${tf#./} ---"')
        captured = subprocess.check_output(['dash', '-c', loop], cwd=self.work, text=True)
        self.assertIn('err44', captured)
        self.write('diag-logs.txt', '=== snapshot older ===\n--- /rw_data/aahu/hud.log (tail 160) ---\nold HUD\n'
                   '=== snapshot newer ===\n' + captured)
        self.write('diag-logs.txt.old', '--- /rw_data/aahu/hud.log (tail 160) ---\nHUD TX\n')
        self.write('DH_LOGS/op-prev.log.pre-recover', 'PREVIOUS')
        self.write('DH_LOGS/dh-recover.log', '=== Factory Stock Recovery PARTIAL - SD ===')
        self.write('DH_LOGS/other.log', 'UNLISTED')
        self.write('cp-appupgrade.log', 'SerialNumber: XYZ12345\n010-1234-5678 10.11.12.13 foo@example.net token=abcdef123')
        [archive] = self.collect('-Target', self.sd)
        with zipfile.ZipFile(archive) as z:
            data = {name: z.read(name).decode('utf-8-sig') for name in z.namelist()}
        self.assertIn('err44', data['DH_LOGS_op-latest.log'])
        self.assertIn('PREVIOUS', data['DH_LOGS_op-prev.log.pre-recover'])
        self.assertIn('PARTIAL', data['DH_LOGS_dh-recover.log'])
        self.assertIn('HUD TX', data['diag-logs.txt.old'])
        report = data['diagnostics.txt']
        self.assertIn('[SEEN] AA', report)
        self.assertIn('[UNKNOWN] HUD', report)
        self.assertIn('[WARN] 순정 복구', report)
        replay = subprocess.check_output(['pwsh', '-NoProfile', '-File', self.work / 'check-logs.ps1',
                                          '-Zip', archive], text=True)
        self.assertEqual(report.splitlines(), replay.splitlines())
        coverage = data['coverage.txt']
        self.assertRegex(coverage, r'op-latest[.]log [^\n]+ AA, VOICE-PREV\r?\n')
        self.assertRegex(coverage, r'diag-logs[.]txt [^\n]+[|] VOICE-PREV\r?\n')
        self.assertRegex(coverage, r'diag-logs[.]txt[.]old [^\n]+ HUD')
        for secret in ['XYZ12345','010-1234-5678','10.11.12.13','foo@example.net','abcdef123','PRIVATE_LINE','UNLISTED']:
            self.assertNotIn(secret, ''.join(data.values()))

    def test_one_detected_card(self):
        self.write('diag-logs.txt', 'test')
        s = self.script.read_text()
        self.script.write_text(s[:s.index('function Find-NaviSD')] +
                               'function Find-NaviSD { return @("' + str(self.sd) + '") }\n' +
                               s[s.index('$sdRoot = ""'):])
        self.assertEqual(len(self.collect()), 1)


if __name__ == '__main__':
    unittest.main()
