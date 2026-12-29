"""Run Windows log analysis on synthetic collector archives."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]
CHECK = ROOT / 'sd_patch/check-logs.ps1'
AA = """[1.001] TLS up: TLSv1.2 cipher
[6.023] video stats: mode=720p-B fps=25.0 frames=125 rx=125 drops=0 (session 3)
[aa-mix 123.002] navigation mix on sent
"""
HUD = "[aa-hud 123.02] HUD TX mtype=4 m=50 dm=0 ds=0 0115=abcdef(1) 0123=123456(1)\n"


@unittest.skipUnless(shutil.which('pwsh'), 'needs PowerShell')
class AutoCheck(unittest.TestCase):
    def analyze(self, files):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / '모의 기록.zip'
            with zipfile.ZipFile(path, 'w') as z:
                for name, content in files.items():
                    z.writestr(name, content)
            return subprocess.check_output(['pwsh', '-NoProfile', '-File', CHECK, '-Zip', path], text=True)

    def snapshot(self, aa, hud):
        return '--- /rw_data/aahu/aahu.log (tail 150) ---\n' + aa + '--- /rw_data/aahu/hud.log (tail 150) ---\n' + hud

    def test_seen(self):
        report = self.analyze({'DH_LOGS_op-latest.log': self.snapshot(AA, HUD)})
        self.assertEqual(report.count('[SEEN]'), 4)
        self.assertIn('드롭 0', report)

    def test_ignore_other_sources(self):
        report = self.analyze({'diag-logs.txt': '=== snapshot older ===\n' + self.snapshot(AA, HUD) +
                               '=== snapshot newer ===\n--- /rw_data/dhcp/hud.log (tail 160) ---\n' + HUD,
                               'other.log': self.snapshot(AA, HUD)})
        self.assertEqual(report.count('[UNKNOWN]'), 4)

    def test_warn_overrides_seen(self):
        aa = AA + """[7.000] session ended: tls handshake
[8.000] video stats: mode=720p-B fps=1.0 frames=5 rx=17 drops=12 (session 99)
[9.000] voice: no working sink for 500ms -> prompt dropped, speaker mix closed
[9.001] voice streamer pipe stalled >=2s (400B pending), restarting sink
[aa-mix 123.002] mix on failed: dbus
"""
        hud = HUD + HUD.replace("abcdef(1)", "abcdef(0)") + "[aa-hud 124.02] can0 TX 0x115 failed\n"
        report = self.analyze({'DH_LOGS_op-latest.log': self.snapshot(aa, hud)})
        self.assertEqual(report.count('[WARN]'), 4)
        for part in ['협상 실패 1', '드롭 12', '불완전 1', '통신 오류 1', '누락 1 / 출력 오류 1 / 경로 오류 1']:
            self.assertIn(part, report)

    def test_last_install_recovery_and_alsa(self):
        report = self.analyze({
            'cp-appupgrade.log': 'one or more bundles FAILED\nstart (uid=0)\nall bundles installed OK',
            'DH_LOGS_dh-recover.log': 'Recovery COMPLETE\nGenesis DH Factory Stock Recovery started',
            'diag-logs.txt': '--- /tmp/aa-voice-err.log ---\nDevice or resource busy\n',
            'DH_LOGS_op-prev.log': '--- aa-voice-err (previous rotation) ---\nEBUSY\n'})
        for expected in ['[SEEN] 설치', '[UNKNOWN] 순정 복구', '[WARN] 안내음', '[WARN] 이전 안내음']:
            self.assertIn(expected, report)

    def test_missing(self):
        self.assertIn('[UNKNOWN]', self.analyze({'coverage.txt': 'OK'}))

    def test_bundle_b_seen(self):
        aa = AA + """[10.000] video: urgent decoder-lost IDR pulse (bypass cooldown, fail_streak=1)
[10.200] native decoder stall_3s (werr=-2, retry 1/2) -> retrying dh-h264dec once
[10.500] oem-route-active=1 -> yielding stock AppNavi voice (AA guard off)
[15.500] oem-route-active=0 -> AA voice guard enabled
[16.000] audio device belongs to AppVR(123): stock navi voice is not blocked this time (guard retries in 10s)
[26.100] audio device guard retry after 10000ms TTL
[30.000] speaker mix tail = 200ms (AAHU_MIX_TAIL_MS, default 200, clamp 0..1000)
[31.000] speaker mix on (ch5)
[31.450] speaker mix off (ch5)
"""
        ui = ('[dh-ui/aa 1700000001.10] video window disappeared -> holding host for 9.0s decoder-recovery grace\n'
              '[dh-ui/aa 1700000010.20] decoder restart active -> keeping AA session (extend 1/3, grace 9.0s)\n')
        vmd = ('Tue Dec 29 12:00:00 KST 2026 running native (720p): dh-h264dec -w 1280 -h 720 -t 1 -l nonref (nice=0)\n'
               'Tue Dec 29 12:01:40 KST 2026 native blacklist TTL (90s) expired -> retrying dh-h264dec\n')
        hud = HUD + '[aa-hud 124.00] oem-route-active=1 (stock AppNavi guidance/search active: AA voice guard yields)\n'
        snap = ('--- /rw_data/aahu/aahu.log (tail 150) ---\n' + aa +
                '--- /rw_data/aahu/dh-ui.log (tail 100) ---\n' + ui +
                '--- /rw_data/aahu/video-mode.log (tail 100) ---\n' + vmd +
                '--- /rw_data/aahu/hud.log (tail 150) ---\n' + hud)
        report = self.analyze({'DH_LOGS_op-latest.log': snap})
        for part in ['[SEEN] B1 디코더 복구  grace 1 / 연장 1 / 세션드롭 0 / 긴급 IDR 펄스 1',
                     '[SEEN] B2 디코더 폴백  native 기동 1 / TTL 재시도 1 / stall 재시도 1 / 실패 0 / legacy 0 / TTL 차단 0',
                     '[SEEN] B4 OEM 음성 양보  aahu OEM 양보 on/off 1/1 (hud 1/0) / 가드 차단 1 / TTL 재시도 1',
                     '[SEEN] B5 믹스 테일  테일 200ms / 믹스 ON 1 OFF 1 (구간 1 회 평균 450ms 최대 450ms)']:
            self.assertIn(part, report)

    def test_bundle_b_warn(self):
        aa = AA + """[55.000] native decoder disabled for TTL (stall_3s_twice) -> falling back to legacy gst-launch ffdec_h264
"""
        ui = '[dh-ui/aa 1700000020.00] deactivate: AA session dropped\n'
        vmd = 'Tue Dec 29 12:00:05 KST 2026 running legacy SW (720p): ffdec_h264 ! xvimagesink (nice=0, force-aspect-ratio=false)\n'
        snap = ('--- /rw_data/aahu/aahu.log (tail 150) ---\n' + aa +
                '--- /rw_data/aahu/dh-ui.log (tail 100) ---\n' + ui +
                '--- /rw_data/aahu/video-mode.log (tail 100) ---\n' + vmd +
                '--- /rw_data/aahu/hud.log (tail 150) ---\n' + HUD)
        report = self.analyze({'DH_LOGS_op-latest.log': snap})
        self.assertIn('[WARN] B1 디코더 복구  grace 0 / 연장 0 / 세션드롭 1 / 긴급 IDR 펄스 0', report)
        self.assertIn('[WARN] B2 디코더 폴백  native 기동 0 / TTL 재시도 0 / stall 재시도 0 / 실패 0 / legacy 1 / TTL 차단 1', report)
        self.assertEqual(report.count('[UNKNOWN]'), 0)


class Vehicle(unittest.TestCase):
    def test_bundle(self):
        script = (ROOT / 'androidauto/car/start-aa.sh').read_text()
        self.assertNotIn('DH AUTO-CHECK', script)
        self.assertNotIn('dh-oplog', script)
        self.assertEqual(script, (ROOT / 'sd_patch/payload/AA_INSTALL/start-aa.sh').read_text())


if __name__ == '__main__':
    unittest.main()
