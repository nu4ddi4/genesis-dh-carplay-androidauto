"""Run Windows log analysis on synthetic collector archives."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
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

    def test_idle_voice(self):
        log = self.snapshot(AA, HUD) + ('--- aa-voice-err (filtered) ---\n'
              'underrun!!! (at least 125048.084 ms long)\naplay: playback:2510: read error\n')
        report = self.analyze({'DH_LOGS_op-latest.log': log})
        self.assertIn('ALSA 오류 줄 0', report)
        self.assertIn('underrun/read error) 2', report)
        report = self.analyze({'DH_LOGS_op-latest.log': log + 'cannot open: EBUSY\n'})
        self.assertIn('[WARN] 안내음', report)
        self.assertIn('ALSA 오류 줄 1', report)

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

    def test_fatal_warn_lines_are_not_counted_as_fatal(self):
        # aahu.c logs 'FATAL-WARN: ...' when a worker thread cannot start; only die() writes 'FATAL <reason>'.
        aa = AA + ('[7.000] FATAL-WARN: vwr_thread creation failed\n'
                   '[7.100] FATAL-WARN: voice_thread creation failed\n')
        report = self.analyze({'DH_LOGS_op-latest.log': self.snapshot(aa, HUD)})
        self.assertIn('[SEEN] AA  TLS 연결 1 / 협상 실패 0 / 치명 오류 0', report)
        self.assertNotIn('[WARN] AA', report)
        aa += '[8.000] FATAL oom\n'
        report = self.analyze({'DH_LOGS_op-latest.log': self.snapshot(aa, HUD)})
        self.assertIn('[WARN] AA  TLS 연결 1 / 협상 실패 0 / 치명 오류 1', report)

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

    def test_diagnostic_events(self):
        aa = """[1.010] idr_block gate_ms=2000 fail_streak=1
[1.020] idr_block gate_ms=5000
[1.030] video: decoder restart -> pulsing VideoFocus for a fresh IDR
[1.040] decoder_recovered frames=10 broken_streak=2
[1.050] native_reset reason=frames150 native_fail_cnt=1 native_rc31_cnt=1
[1.060] native_reset reason=ttl native_fail_cnt=2 native_rc31_cnt=0
[1.070] native transient stream restart (rc=31, 1/6) -> keeping dh-h264dec active
[1.080] oem_route_ignore reason=stale now=99 mtime=10
[1.090] oem_route_ignore reason=future now=99 mtime=100
[1.100] oem_route_init reason=no_helper result=absent
[1.110] speaker mix tail = 200ms action=invalid applied_ms=200 voice_tail_chunks=10 raw="x" truncated=0
[1.120] speaker mix tail = 200ms action=overflow applied_ms=200 voice_tail_chunks=10 raw="99999999999" truncated=0
"""
        cfg = '[1.130] speaker mix tail = 20ms action=clamp applied_ms=20 voice_tail_chunks=1 raw="0" truncated=0\n'
        hud = '[aa-hud 123.00] oem_route_init reason=can0_failed result=failed\n'
        snap = ('--- AA mix config (latest) ---\n' + cfg + self.snapshot(aa + cfg, hud) +
                '--- /rw_data/aahu/video-mode.log ---\n'
                'date native_ttl_expired reason=clock_rollback now=50 ts=100\n'
                'date dh-h264dec transient restart (rc=31) -> keeping native enabled\n')
        report = self.analyze({'DH_LOGS_op-latest.log': snap})
        for item in ['VideoFocus 펄스 1 / 차단 2초 1 5초 1', '10프레임 해제 1 / 150프레임 초기화 1',
                     'TTL 카운터 초기화 1 / 시계 역행 1 / rc=31 aahu 1 영상 1',
                     '만료 무시 1 / 미래 무시 1 / 비활성 초기화 1 / can0 실패 1 / 정리 실패 1',
                     'voice_tail_chunks=1 / 무효 1 오버플로 1 클램프 1']:
            self.assertIn(item, report)

    def test_truncated_config(self):
        tail = self.snapshot('[1.000] speaker mix on (ch5)\n[1.200] speaker mix off (ch5)\n', '')
        report = self.analyze({'DH_LOGS_op-latest.log': tail})
        self.assertNotIn('구버전', report)
        self.assertIn('설정 미확인', report)
        backup = '--- AA mix config (latest) ---\n[0.001] speaker mix tail = 80ms (old)\n'
        report = self.analyze({'DH_LOGS_op-latest.log': backup + tail})
        self.assertIn('테일 80ms', report)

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

    def test_oplog_real_headers_version_and_skip_warning(self):
        # Shape written by start-aa.sh dump_oplog(): version block, per-file video-mode header, tail'd logs.
        snap = ('=== DH OP-LOG SNAPSHOT Tue Dec 29 13:00:00 KST 2026 up=100 ===\n'
                '--- version ---\n'
                'aahu 2026-12-29 R1.1.2 (v8.4)\n'
                'dhcp 2026-12-25 R1.1.1 (v8.3)\n'
                'imirror 2026-12-23 v1.5\n'
                '--- res/im status ---\nactive-res=720p active-dec=native\n'
                '--- video mode log (Xv candidates + per-file tail 120) ---\n'
                '--- /rw_data/aahu/video-mode.log ---\n'
                'Tue Dec 29 12:00:00 KST 2026 running native (720p): dh-h264dec -w 1280 -h 720\n'
                'Tue Dec 29 12:01:40 KST 2026 native blacklist TTL (90s) expired -> retrying dh-h264dec\n'
                '--- /rw_data/dhcp/video-mode.log ---\n'
                'Tue Dec 29 12:02:00 KST 2026 running native (720p): dh-h264dec\n'
                '--- /rw_data/aahu/aahu.log (tail 150) ---\n'
                '[1.001] TLS up: TLSv1.2 cipher\n'
                'Tue Dec 29 13:15:39 KST 2026 start-aa: SD bundle (unknown) older/invalid vs installed (unknown), skipping auto-sync\n'
                '--- /rw_data/aahu/hud.log (tail 150) ---\n' + HUD)
        report = self.analyze({'DH_LOGS_op-latest.log': snap})
        self.assertIn('[SEEN] VERSION  aahu 2026-12-29 R1.1.2 (v8.4) | dhcp 2026-12-25 R1.1.1 (v8.3) | imirror 2026-12-23 v1.5', report)
        self.assertIn('[WARN] SD 자동 동기화 건너뜀 1 회', report)
        # only the AA video-mode section is parsed (dhcp/imirror headers reset the source)
        self.assertIn('[SEEN] B2 디코더 폴백  native 기동 1 / TTL 재시도 1 / stall 재시도 0 / 실패 0 / legacy 0 / TTL 차단 0', report)

    def test_body_line_starting_with_arrow_is_not_a_section_header(self):
        # Legacy tail headers are whole "==> file <==" lines only. A log body line that merely starts
        # with "==> " must not reset the current section (the rest of aahu.log would be dropped).
        aa = ('[1.001] TLS up: TLSv1.2 cipher\n'
              '==> not a header\n'
              '[6.023] video stats: mode=720p-B fps=25.0 frames=125 rx=125 drops=0 (session 3)\n'
              '[aa-mix 123.002] navigation mix on sent\n')
        report = self.analyze({'DH_LOGS_op-latest.log': self.snapshot(aa, HUD)})
        self.assertEqual(report.count('[SEEN]'), 4)
        self.assertIn('프레임 수신 구간 1 / 드롭 0', report)
        self.assertIn('믹스 요청 1', report)

    def test_legacy_video_mode_tail_header_still_parsed(self):
        snap = ('--- video mode log (Xv candidates + tail 40) ---\n'
                '==> /rw_data/aahu/video-mode.log <==\n'
                'Tue Dec 29 12:00:05 KST 2026 running legacy SW (720p): ffdec_h264 ! xvimagesink\n'
                '==> /tmp/aa-video-mode.log <==\n'
                'Tue Dec 29 12:01:40 KST 2026 native blacklist TTL (90s) expired -> retrying dh-h264dec\n'
                '--- /rw_data/aahu/aahu.log (tail 150) ---\n' + AA +
                '--- /rw_data/aahu/hud.log (tail 150) ---\n' + HUD)
        report = self.analyze({'DH_LOGS_op-prev.log': snap})
        self.assertIn('[WARN] B2 디코더 폴백  native 기동 0 / TTL 재시도 1 / stall 재시도 0 / 실패 0 / legacy 1 / TTL 차단 0', report)

    def test_b5_missing_off_is_warn(self):
        aa = ('[30.000] speaker mix tail = 200ms (AAHU_MIX_TAIL_MS, default 200, clamp 20..1000)\n'
              '[31.000] speaker mix on (ch5)\n'
              '[32.000] speaker mix on (ch5)\n'
              '[32.450] speaker mix off (ch5)\n')
        report = self.analyze({'DH_LOGS_op-latest.log': self.snapshot(aa, HUD)})
        self.assertIn('[WARN] B5 믹스 테일  테일 200ms / 믹스 ON 2 OFF 1 (구간 1 회 평균 450ms 최대 450ms) / OFF 누락 1회(믹스 고착 의심)', report)

    def test_b5_off_lead_from_truncated_tail_stays_seen(self):
        aa = ('[30.000] speaker mix tail = 200ms (AAHU_MIX_TAIL_MS, default 200, clamp 20..1000)\n'
              '[30.100] speaker mix off (ch5)\n'
              '[31.000] speaker mix on (ch5)\n'
              '[31.450] speaker mix off (ch5)\n')
        report = self.analyze({'DH_LOGS_op-latest.log': self.snapshot(aa, HUD)})
        self.assertIn('[SEEN] B5 믹스 테일  테일 200ms / 믹스 ON 1 OFF 2 (구간 1 회 평균 450ms 최대 450ms)', report)


@unittest.skipUnless(os.name == 'posix' and shutil.which('dash'), 'needs POSIX dash shell')
class SafetyHardening(unittest.TestCase):
    """H1 VERSION guard, M2 failed-bundle launch gate and the real op-latest video-mode header."""

    def test_payload_version_parses_with_ver_num(self):
        script = (ROOT / 'sd_patch/payload/AA_INSTALL/start-aa.sh').read_text()
        fn = script[script.index('ver_num() {'):script.index('if [ -z "${AAHU_SELF_UPDATED:-}" ]')]

        def ver_num(text):
            with tempfile.TemporaryDirectory() as tmp:
                f = Path(tmp) / 'VERSION'
                f.write_text(text + '\n')
                return subprocess.check_output(['dash', '-c', fn + '\nver_num "$1"', 'x', str(f)], text=True).strip()

        aa = (ROOT / 'sd_patch/payload/AA_INSTALL/VERSION').read_text().strip()
        cp = (ROOT / 'sd_patch/payload/CP_INSTALL/VERSION').read_text().strip()
        self.assertEqual(aa, 'aahu 2026-12-29 R1.1.2 (v8.4)')
        self.assertEqual(ver_num(aa), '1010102')
        self.assertEqual(ver_num(cp), '1010101')
        # the old bare src-<hash> format parsed to an empty version (H1)
        self.assertEqual(ver_num('aahu 2026-12-29 src-bb6e1ab7'), '')
        # make-bundle.sh emits an R#.#.# token on future rebuilds
        for path, var in (('androidauto/car/make-bundle.sh', 'AA_RELEASE'),
                          ('carplay/car/make-bundle.sh', 'CP_RELEASE')):
            mb = (ROOT / path).read_text()
            self.assertIn('${%s:-R1.1.2}' % var, mb)
            self.assertIn('$OUT/VERSION', mb)

    def _run_autosync(self, rel, name, prefix, inst_ver, sd_ver):
        src = (ROOT / rel).read_text()
        block = src[src.index('ver_num() {'):src.index('echo "$(date) start-%s: ready' % prefix.lower())]
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            sd = t / 'sdin'
            navi = t / 'navi'
            inst = t / 'inst'
            for d in (sd, navi, inst):
                d.mkdir()
            (inst / 'VERSION').write_text(inst_ver + '\n')
            (inst / 'MD5SUMS').write_text(
                hashlib.md5((inst / 'VERSION').read_bytes()).hexdigest() + '  VERSION\n')
            starter = inst / ('start-%s.sh' % ('aa' if prefix == 'AA' else 'cp'))
            starter.write_text('#!/bin/sh\necho RELAUNCHED >> "%s"\nexit 0\n' % (t / 'log'))
            starter.chmod(0o755)
            (sd / 'VERSION').write_text(sd_ver + '\n')
            (sd / 'install.sh').write_text('#!/bin/sh\necho INSTALLED >> "%s"\nexit 0\n' % (t / 'log'))
            (sd / 'MD5SUMS').write_text(''.join(
                hashlib.md5((sd / f).read_bytes()).hexdigest() + '  ' + f + '\n'
                for f in ('VERSION', 'install.sh')))
            code = block.replace('/navi/' + name, '@SD@').replace('/navi', '@NAVI@')
            code = code.replace('@SD@', str(sd)).replace('@NAVI@', str(navi))
            head = 'LOG="%s"\nD="%s"\nunset %sHU_SELF_UPDATED\n' % (t / 'log', inst, prefix)
            r = subprocess.run(['dash', '-c', head + code], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            return (t / 'log').read_text() if (t / 'log').exists() else ''

    def test_h1_unknown_installed_version_never_autosyncs(self):
        for rel, name, prefix in (('sd_patch/payload/AA_INSTALL/start-aa.sh', 'AA_INSTALL', 'AA'),
                                  ('sd_patch/payload/CP_INSTALL/start-cp.sh', 'CP_INSTALL', 'CP')):
            with self.subTest(prefix=prefix):
                # installed VERSION unparseable + numeric SD bundle -> skip (never a downgrade)
                log = self._run_autosync(rel, name, prefix,
                                         'aahu 2026-12-29 src-bb6e1ab7', 'aahu 2026-12-26 R1.1.1 (v8.3)')
                self.assertIn('skipping auto-sync', log)
                self.assertNotIn('INSTALLED', log)
                self.assertNotIn('RELAUNCHED', log)
                # older numeric SD bundle -> skip
                log = self._run_autosync(rel, name, prefix,
                                         'aahu 2026-12-25 R1.1.1 (v8.3)', 'aahu 2026-12-26 R1.1.0 (v8.0)')
                self.assertIn('skipping auto-sync', log)
                self.assertNotIn('INSTALLED', log)
                # unparseable SD VERSION -> skip
                log = self._run_autosync(rel, name, prefix,
                                         'aahu 2026-12-25 R1.1.1 (v8.3)', 'aahu 2026-12-29 src-bb6e1ab7')
                self.assertIn('skipping auto-sync', log)
                self.assertNotIn('INSTALLED', log)
                # newer numeric SD bundle -> still accepted
                log = self._run_autosync(rel, name, prefix,
                                         'aahu 2026-12-25 R1.1.1 (v8.3)', 'aahu 2026-12-29 R1.1.2 (v8.4)')
                self.assertIn('auto-updating', log)
                self.assertIn('INSTALLED', log)
                self.assertIn('RELAUNCHED', log)

    def test_m2_failed_bundle_supervisor_not_launched(self):
        src = (ROOT / 'sd_patch/payload/AppUpgrade').read_text()
        block = src[src.index('INSTALLED=0\nFAIL=0\n'):
                    src.index('\nstop_progress\nif ')]

        def run(ok_cp, ok_aa):
            with tempfile.TemporaryDirectory() as tmp:
                t = Path(tmp)
                sd = t / 'sd'
                sd.mkdir()
                for name, ok in (('CP_INSTALL', ok_cp), ('AA_INSTALL', ok_aa)):
                    d = sd / name
                    d.mkdir()
                    (d / 'install.sh').write_text('#!/bin/sh\nexit %d\n' % (0 if ok else 1))
                    (d / 'payload.bin').write_text('x')
                    (d / 'MD5SUMS').write_text(''.join(
                        hashlib.md5((d / f).read_bytes()).hexdigest() + '  ' + f + '\n'
                        for f in ('install.sh', 'payload.bin')))
                rw = t / 'rw_data'
                for sub, starter, key in (('dhcp', 'start-cp.sh', 'cp'), ('aahu', 'start-aa.sh', 'aa')):
                    (rw / sub).mkdir(parents=True)
                    p = rw / sub / starter
                    p.write_text('#!/bin/sh\necho ran > "%s"\n' % (t / ('ran-' + key)))
                    p.chmod(0o755)
                (t / 'log').write_text('')
                code = block.replace('/rw_data/', str(rw) + '/')
                head = ('SDROOT="%s"\nlog() { echo "$*" >> "%s/log"; }\n'
                        'log_raw() { echo "$*" >> "%s/log"; }\nrestore_sd_ro() { :; }\n'
                        % (sd, t, t))
                r = subprocess.run(['dash', '-c', head + code], capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)
                for _ in range(40):
                    if (t / 'ran-cp').exists() or (t / 'ran-aa').exists():
                        break
                    time.sleep(0.05)
                time.sleep(0.2)
                return (t / 'ran-cp').exists(), (t / 'ran-aa').exists(), (t / 'log').read_text()

        cp, aa, log = run(True, False)
        self.assertEqual((cp, aa), (True, False))
        self.assertIn('AA_INSTALL failed - supervisor not launched', log)
        cp, aa, log = run(False, True)
        self.assertEqual((cp, aa), (False, True))
        self.assertIn('CP_INSTALL failed - supervisor not launched', log)
        cp, aa, log = run(True, True)
        self.assertEqual((cp, aa), (True, True))

    def test_l2_restore_sd_ro_logs_sync_failure_without_aborting(self):
        payload = (ROOT / 'sd_patch/payload/AppUpgrade').read_bytes()
        self.assertEqual(payload, (ROOT / 'carplay/car/AppUpgrade').read_bytes())
        src = payload.decode()
        fn = src[src.index('restore_sd_ro() {'):src.index("trap 'stop_progress; restore_sd_ro'")]
        self.assertNotIn('\n  sync\n', fn)  # the bare 'sync' whose result was ignored is gone
        for sync_rc, was_ro in ((1, 0), (0, 0), (1, 1)):
            with self.subTest(sync_rc=sync_rc, was_ro=was_ro), tempfile.TemporaryDirectory() as tmp:
                logp = Path(tmp) / 'cp-appupgrade.log'
                code = ('LOGSD=""\nRESTORE_RO_DONE=0\nWAS_RO=%d\nSDROOT=/nonexistent-sd-card\n'
                        'sync() { return %d; }\n'
                        'mount() { return 1; }\n'
                        'awk() { echo 1; }\n' % (was_ro, sync_rc)
                        + fn.replace('/rw_data/cp-appupgrade.log', str(logp))
                        + 'restore_sd_ro; echo "rc=$?"\nrestore_sd_ro; echo "rc2=$?"\n')
                r = subprocess.run(['dash', '-c', code], capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)
                # a failed sync is only a warning: the install result and exit path stay non-fatal
                self.assertEqual(r.stdout.strip().splitlines(), ['rc=0', 'rc2=0'])
                text = logp.read_text() if logp.exists() else ''
                if sync_rc != 0:
                    self.assertEqual(text.count('WARN: sync failed (rc=1)'), 1)  # logged once per exit
                    self.assertIn('before restoring /nonexistent-sd-card mount state', text)
                else:
                    self.assertNotIn('sync failed', text)
                if was_ro == 1:
                    self.assertEqual(text.count('remained rw after remount,ro'), 1)
                else:
                    self.assertNotIn('remained rw', text)

    def test_oplog_video_mode_header_matches_check_logs(self):
        script = (ROOT / 'sd_patch/payload/AA_INSTALL/start-aa.sh').read_text()
        start = script.index('        echo "--- video mode log (Xv candidates')
        end = script.index('        echo "--- audio now (live) ---"')
        snippet = script[start:end]
        self.assertNotIn('tail -n 40 /rw_data/aahu/video-mode.log', snippet)
        self.assertIn('echo "--- $vf ---"', snippet)
        # Run the exact shell snippet the vehicle executes, against temporary paths.
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            for rel in ('rw_data/aahu/video-mode.log', 'rw_data/dhcp/video-mode.log', 'tmp/aa-video-mode.log'):
                p = t / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text('Tue Dec 29 12:00:00 KST 2026 running native (720p): dh-h264dec\n'
                             'Tue Dec 29 12:01:40 KST 2026 native blacklist TTL (90s) expired -> retrying dh-h264dec\n')
            code = snippet.replace('/rw_data/', './rw_data/').replace('/tmp/', './tmp/')
            out = subprocess.check_output(['dash', '-c', code], cwd=t, text=True)
        self.assertIn('--- ./rw_data/aahu/video-mode.log ---', out)
        self.assertIn('--- ./rw_data/dhcp/video-mode.log ---', out)
        self.assertNotIn('==> ', out)  # old multi-file tail "==> file <==" header is gone
        # check-logs.ps1 header patterns accept the new --- header and the legacy ==> header.
        ps = (ROOT / 'sd_patch/check-logs.ps1').read_text(encoding='utf-8-sig')
        patterns = [line.split("'")[1] for line in ps.splitlines() if 'video-mode' in line and '{' in line]
        self.assertGreaterEqual(len(patterns), 2, patterns)
        compiled = [re.compile(p) for p in patterns]
        self.assertTrue(any(r.match('--- /rw_data/aahu/video-mode.log ---') for r in compiled), patterns)
        self.assertTrue(any(r.match('--- /rw_data/aahu/video-mode.log (tail 100) ---') for r in compiled), patterns)
        self.assertTrue(any(r.match('==> /rw_data/aahu/video-mode.log <==') for r in compiled), patterns)


class Vehicle(unittest.TestCase):
    def test_bundle(self):
        script = (ROOT / 'androidauto/car/start-aa.sh').read_text()
        self.assertNotIn('DH AUTO-CHECK', script)
        self.assertNotIn('dh-oplog', script)
        self.assertEqual(script, (ROOT / 'sd_patch/payload/AA_INSTALL/start-aa.sh').read_text())
        # source folders stay byte-identical to the payload bundles they produce
        for src, payload in (('androidauto/car/start-aa.sh', 'sd_patch/payload/AA_INSTALL/start-aa.sh'),
                             ('androidauto/car/install.sh', 'sd_patch/payload/AA_INSTALL/install.sh'),
                             ('carplay/car/start-cp.sh', 'sd_patch/payload/CP_INSTALL/start-cp.sh'),
                             ('carplay/car/install.sh', 'sd_patch/payload/CP_INSTALL/install.sh'),
                             ('carplay/car/AppUpgrade', 'sd_patch/payload/AppUpgrade')):
            self.assertEqual((ROOT / src).read_bytes(), (ROOT / payload).read_bytes(), src)


class CleanupRegressions(unittest.TestCase):
    """L4 / L6 / M7 static checks (run on Linux and Windows without PowerShell or dash)."""

    def test_l4_patch_sd_cleans_stale_appupgrade_residue(self):
        ps = (ROOT / 'sd_patch/patch-sd.ps1').read_text(encoding='utf-8-sig')
        self.assertIn('function Remove-AppUpgradeResidue([string]$Destination)', ps)
        self.assertGreaterEqual(ps.count('Remove-AppUpgradeResidue $appDst'), 2)  # apply + restore
        self.assertIn("($leaf + '.previous')", ps)
        self.assertIn("($leaf + '.new-*')", ps)
        rec = (ROOT / 'recover/patch-recover-sd.ps1').read_text(encoding='utf-8-sig')
        self.assertIn('Remove-AppUpgradeResidue $dst', rec)
        # the on-vehicle recovery SD cleanup removes the same residue
        sh = (ROOT / 'recover/AppUpgrade').read_text()
        self.assertIn('AppUpgrade.previous', sh)
        self.assertIn('"$SDROOT"/AppUpgrade.new-*', sh)

    def test_l6_readme_latest_version_matches_payload_versions(self):
        readme = (ROOT / 'README.md').read_text()
        latest = [l for l in readme.splitlines() if '최신 버전' in l]
        self.assertEqual(len(latest), 1)
        for rel in ('AA_INSTALL', 'CP_INSTALL', 'IM_INSTALL'):
            ver = (ROOT / 'sd_patch/payload' / rel / 'VERSION').read_text().strip()
            self.assertIn(ver, latest[0])

    def test_m7_dist_deprecation_notes_stay_outside_bundles(self):
        for dist in ('androidauto/car/dist', 'carplay/car/dist'):
            note = (ROOT / dist / 'DEPRECATED.txt').read_text()
            self.assertIn('DEPRECATED', note)
            self.assertIn('sd_patch/payload/', note)
            self.assertIn('sole authoritative bundle', note)
            for bundle in ('AA_INSTALL', 'CP_INSTALL'):
                self.assertFalse((ROOT / dist / bundle / 'DEPRECATED.txt').exists())


class PatcherChecks(unittest.TestCase):
    def test_launcher(self):
        self.assertEqual([p.name for p in ROOT.glob('*.cmd')], ['DH-Patcher.cmd'])
        (ROOT / 'DH-Patcher.cmd').read_bytes().decode('ascii')
        self.assertTrue((ROOT / 'VERSION').is_file())
        script = (ROOT / 'tools/dh-patcher.ps1').read_text(encoding='utf-8-sig')
        for action in ('apply', 'verify', 'restore'):
            self.assertIn('-Action ' + action, script)
        self.assertIn('collect-logs.ps1', script)
        self.assertNotIn('releases/latest', (ROOT / 'tools/update-check.ps1').read_text(encoding='utf-8-sig'))
        app = (ROOT / 'carplay/car/AppUpgrade').read_text()
        self.assertEqual(re.findall(r'^  log_step (\d)', app, re.M), list('12345'))
        self.assertIn('logsave done files=', app)
        self.assertIn('no-logsave-banner', app)

    @unittest.skipUnless(shutil.which('pwsh') or shutil.which('powershell.exe'), 'needs PowerShell')
    def test_release_tools(self):
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([sys.executable, ROOT / 'tools/build-release.py', tmp], check=True)
            folder = Path(tmp)
            with zipfile.ZipFile(next(folder.glob('*.zip'))) as z:
                self.assertEqual([n for n in z.namelist() if '/' not in n and n.endswith('.cmd')], ['DH-Patcher.cmd'])
                for name in ('recover/AppUpgrade', 'sd_patch/payload/AppUpgrade', 'tools/dh-patcher.ps1'):
                    self.assertIn(name, z.namelist())
                self.assertNotIn('DH-Patcher-Online.cmd', z.namelist())
            shell = shutil.which('powershell.exe') or shutil.which('pwsh')
            subprocess.run([shell, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                            ROOT / 'tools/test-patcher.ps1', tmp], check=True)


if __name__ == '__main__':
    unittest.main()
