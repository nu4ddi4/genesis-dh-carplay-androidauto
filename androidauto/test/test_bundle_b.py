"""Targeted checks for Bundle B (B1/B2/B4/B5) code paths that can run on Linux without i386 toolchain."""
import hashlib
import os
import shutil
from pathlib import Path
import subprocess
import tempfile
import textwrap
import time
import unittest

ROOT = Path(__file__).resolve().parents[2]
CAR = ROOT / 'androidauto/car'
CP_CAR = ROOT / 'carplay/car'
SRC = ROOT / 'androidauto/src'
AA_PAYLOAD = ROOT / 'sd_patch/payload/AA_INSTALL'
CP_PAYLOAD = ROOT / 'sd_patch/payload/CP_INSTALL'


def extract(text, start, end):
    i = text.index(start)
    j = text.index(end, i + len(start))
    return text[i:j]


class B1Grace(unittest.TestCase):
    """dh-ui.py decoder-recovery grace and decoder-restart detection."""

    def load(self, mode, marker_files):
        src = (CAR / 'dh-ui.py').read_text()
        block = extract(src, '# B1 decoder-recovery grace', 'def check_not_shown():')
        ns = {'MODE': mode, 'os': os, 'time': time}
        exec(compile(block, 'dh-ui-grace', 'exec'), ns)
        ns['AA_DECODER_MARKER_FILES'] = tuple(marker_files)
        return ns

    def test_grace_values(self):
        self.assertEqual(self.load('aa', [])['VID_LOST_GRACE'], 9.0)
        self.assertEqual(self.load('cp', [])['VID_LOST_GRACE'], 3.0)
        self.assertEqual(self.load('aa', [])['VID_GRACE_MAX_EXTEND'], 3)

    def test_decoder_recently_started(self):
        with tempfile.TemporaryDirectory() as tmp:
            fresh = Path(tmp) / 'aa-active-dec'
            fresh.write_text('native\n')
            old = Path(tmp) / 'aa-nativedec-transient'
            old.write_text('')
            t = time.time() - 120.0
            os.utime(old, (t, t))
            ns = self.load('aa', [str(fresh), str(old)])
            self.assertTrue(ns['_aa_decoder_recently_started']())
            os.utime(fresh, (t, t))
            self.assertFalse(ns['_aa_decoder_recently_started']())
            cp = self.load('cp', [str(Path(tmp) / 'aa-active-dec')])
            self.assertFalse(cp['_aa_decoder_recently_started']())
            missing = self.load('aa', [str(Path(tmp) / 'missing')])
            self.assertFalse(missing['_aa_decoder_recently_started']())

    def test_check_not_shown_uses_extended_grace(self):
        src = (CAR / 'dh-ui.py').read_text()
        self.assertIn('now - _quiet[\'hidden\'] >= VID_LOST_GRACE + 1.0', src)
        self.assertIn('elif now_vl - vid_lost_since >= VID_LOST_GRACE:', src)
        self.assertIn("if vid_grace_extend < VID_GRACE_MAX_EXTEND and _aa_decoder_recently_started():", src)
        self.assertNotIn('>= 3.0:', src.split('elif video_was_live and (not real_video_viewable):', 1)[1].split('if stock_media_up', 1)[0])
        # every source copy stays in sync with the payload bundles
        body = (CAR / 'dh-ui.py').read_bytes()
        self.assertEqual(body, (AA_PAYLOAD / 'dh-ui.py').read_bytes())
        self.assertEqual(body, (CP_PAYLOAD / 'dh-ui.py').read_bytes())
        self.assertEqual((CP_CAR / 'dh-ui.py').read_bytes(), (CP_PAYLOAD / 'dh-ui.py').read_bytes())


class B2NativeTTL(unittest.TestCase):
    """aa-video.sh 90-second native decoder blacklist TTL (dash)."""

    def run_snippet(self, tmp, script):
        src = (CAR / 'aa-video.sh').read_text()
        block = extract(src, 'NATIVEDEC_TTL_S=90', 'if [ -x "$D/dh-h264dec" ]')
        nowf = Path(tmp) / 'now'
        block = block.replace('/tmp/', str(tmp) + '/')
        # deterministic clock: fake date prints the epoch stored in nowf
        harness = ('VLOG="%s/vlog"; date() { if [ "$1" = "+%%s" ]; then cat "%s"; fi; }\n' % (tmp, nowf)) + block + script
        p = subprocess.run(['dash', '-c', harness], capture_output=True, text=True)
        return p

    def test_ttl_states(self):
        with tempfile.TemporaryDirectory() as tmp:
            flag = Path(tmp) / 'aa-nativedec-failed'
            (Path(tmp) / 'now').write_text('1000000\n')
            # no flag -> not blocked
            p = self.run_snippet(tmp, 'nativedec_failed_active && echo ACTIVE || echo INACTIVE')
            self.assertEqual(p.stdout.strip(), 'INACTIVE')
            # armed 89s ago -> still blocked
            flag.write_text('999911 native_rc=21\n')
            p = self.run_snippet(tmp, 'nativedec_failed_active && echo ACTIVE || echo INACTIVE')
            self.assertEqual(p.stdout.strip(), 'ACTIVE')
            # armed 90s ago -> TTL expired -> retry native (stale flag removed)
            flag.write_text('999910 native_rc=21\n')
            p = self.run_snippet(tmp, 'nativedec_failed_active && echo ACTIVE || echo INACTIVE; [ -f ' + str(flag) + ' ] && echo LEFT || echo REMOVED')
            self.assertEqual(p.stdout.strip().splitlines(), ['INACTIVE', 'REMOVED'])
            self.assertIn('native blacklist TTL (90s) expired', (Path(tmp) / 'vlog').read_text())
            (Path(tmp) / 'vlog').write_text('')
            # Future timestamps must not pin the fallback after a clock correction.
            flag.write_text('1000001 stall_3s_twice\n')
            p = self.run_snippet(tmp, 'nativedec_failed_active && echo ACTIVE || echo INACTIVE')
            self.assertEqual(p.stdout.strip(), 'INACTIVE')
            self.assertFalse(flag.exists())
            msg = (Path(tmp) / 'vlog').read_text()
            self.assertIn('reason=clock_rollback now=1000000 ts=1000001', msg)
            self.assertNotIn('TTL (90s) expired', msg)
            # legacy flag without epoch -> treated as expired (retry, never permanent)
            flag.write_text('native_rc=21\n')
            p = self.run_snippet(tmp, 'nativedec_failed_active && echo ACTIVE || echo INACTIVE')
            self.assertEqual(p.stdout.strip(), 'INACTIVE')
            # arm_nativedec_failed stores "<epoch> <reason>" and blocks
            p = self.run_snippet(tmp, 'arm_nativedec_failed native_rc=30; echo "$(cat ' + str(flag) + ')"; nativedec_failed_active && echo ACTIVE || echo INACTIVE')
            self.assertEqual(p.stdout.strip().splitlines(), ['1000000 native_rc=30', 'ACTIVE'])
            # source and payload identical
            self.assertEqual((CAR / 'aa-video.sh').read_bytes(), (AA_PAYLOAD / 'aa-video.sh').read_bytes())

    def test_l7_install_smoke_flag_is_timestamped_for_ttl_reader(self):
        """install.sh's smoke-test failure flag must use the same "<epoch> <reason>" format that
        aa-video.sh nativedec_failed_active() reads (any other first token is discarded as expired)."""
        install = (AA_PAYLOAD / 'install.sh').read_text()
        self.assertEqual(install.encode(), (CAR / 'install.sh').read_bytes())
        # the old bare smoke_rc=<rc> writer (no epoch -> reader drops the flag) is gone
        self.assertNotIn("printf 'smoke_rc=%s\\n' \"$DRC\" > /tmp/aa-nativedec-failed", install)
        block = extract(install, 'if [ -z "$R" ]; then', 'say "파일 복사:')
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            inst = t / 'rw_data/aahu'
            inst.mkdir(parents=True)
            dec = inst / 'dh-h264dec'
            dec.write_text('#!/bin/sh\nexit 126\n')
            dec.chmod(0o755)
            code = ('R=""\nDST="%s"\nsay() { echo "$@"; }\n'
                    'date() { if [ "$1" = "+%%s" ]; then echo 1000000; fi; }\n' % inst)
            code += block.replace('/tmp/', str(t) + '/')
            p = subprocess.run(['dash', '-c', code], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            flag = t / 'aa-nativedec-failed'
            self.assertEqual(flag.read_text(), '1000000 smoke_rc=126\n')
            self.assertFalse((t / 'aa-nativedec-failed.tmp').exists())
            # the aa-video.sh TTL reader accepts the flag written by install.sh as ACTIVE
            (t / 'now').write_text('1000000\n')
            r = self.run_snippet(tmp, 'nativedec_failed_active && echo ACTIVE || echo INACTIVE')
            self.assertEqual(r.stdout.strip(), 'ACTIVE')

    def test_aahu_stall_retry_once_and_timestamped_flag(self):
        c = (SRC / 'aahu.c').read_text()
        self.assertIn('if (nf >= 2) {', c)
        self.assertNotIn('if (werr == -2 || nf >= 2)', c)
        self.assertIn('retrying dh-h264dec once', c)
        arm = extract(c, 'static void arm_nativedec_gst_only(const char *reason)', 'static void write_active_res_file')
        self.assertIn('fprintf(ff, "%ld %s\\n", (long)time(NULL), reason)', arm)
        self.assertNotIn('fprintf(ff, "%s\\n", reason)', arm)


class B4OemRouteFlag(unittest.TestCase):
    """aa-hud.py /tmp/oem-route-active writer and aahu.c reader/guard TTL."""

    def load_writer(self, flag_path):
        src = (CAR / 'aa-hud.py').read_text()
        body = extract(src, '    def _set_oem_route_flag(self, active):', '\n    def can_tx_allowed(self):')
        body = textwrap.dedent(body)
        ns = {'time': time, 'OEM_ROUTE_FLAG_PATH': str(flag_path), 'os': os, 'sys': __import__('sys'), 'log': lambda m: ns['logs'].append(m),
              'logs': []}
        exec(compile(body, 'aa-hud-flag', 'exec'), ns)
        return ns

    def test_flag_written_and_removed(self):
        with tempfile.TemporaryDirectory() as tmp:
            flag = Path(tmp) / 'oem-route-active'
            ns = self.load_writer(flag)

            class Dummy(object):
                oem_route_flag = None
            d = Dummy()
            ns['_set_oem_route_flag'](d, True)
            self.assertEqual(flag.read_text(), '1\n')
            self.assertTrue(any('oem-route-active=1' in m for m in ns['logs']))
            # unchanged state -> no rewrite/log
            mtimes = flag.stat().st_mtime_ns
            nlog = len(ns['logs'])
            ns['_set_oem_route_flag'](d, True)
            self.assertEqual(flag.stat().st_mtime_ns, mtimes)
            self.assertEqual(len(ns['logs']), nlog)
            os.utime(flag, (1, 1))
            d.oem_route_refresh -= 6
            ns['_set_oem_route_flag'](d, True)
            self.assertGreater(flag.stat().st_mtime, 1)
            self.assertEqual(len(ns['logs']), nlog)
            flag.unlink()
            d.oem_route_refresh -= 6
            ns['_set_oem_route_flag'](d, True)
            self.assertTrue(flag.exists())
            ns['_set_oem_route_flag'](d, False)
            self.assertFalse(flag.exists())
            self.assertTrue(any('oem-route-active=0' in m for m in ns['logs']))
            # removing an already-absent flag is harmless
            d2 = Dummy()
            ns['_set_oem_route_flag'](d2, False)
            self.assertFalse(flag.exists())

    def test_disabled_start_and_exceptional_exit(self):
        src = (CAR / 'aa-hud.py').read_text()
        with tempfile.TemporaryDirectory() as tmp:
            flag = Path(tmp) / 'oem-route-active'
            ns = self.load_writer(flag)
            ns.update(hud_disabled=lambda: True, CanRawSocket=lambda name: type('NoCAN', (), {'fd': -1})(),
                      join_ui_session=lambda: None)
            exec(extract(src, 'class HudTransmitter(object):', 'def reset_dist_state'), ns)
            for disabled in (True, False):
                ns['hud_disabled'] = lambda: disabled
                flag.write_text('1\n')
                tx = ns['HudTransmitter']()
                reason = 'disabled' if disabled else 'can0_failed'
                self.assertIn('oem_route_init reason=%s result=removed' % reason, ns['logs'])
                self.assertFalse(flag.exists())
            tx._set_oem_route_flag(True)

            def fail_clear(reason):
                self.assertFalse(flag.exists())
                self.assertTrue(tx.closing)
                raise RuntimeError('clear failure')

            tx.send_clear = fail_clear
            ns['tx'] = tx
            cleanup = extract(src, '        tx.closing = True', "        log('exit')")
            with self.assertRaisesRegex(RuntimeError, 'clear failure'):
                exec(textwrap.dedent(cleanup), ns)
            self.assertFalse(flag.exists())

    def test_aahu_reader_and_ttl(self):
        c = (SRC / 'aahu.c').read_text()
        self.assertIn('fopen("/tmp/oem-route-active", "r")', c)
        self.assertIn("b[0] == '1'", c)
        self.assertIn('#define AA_GUARD_BLOCKED_TTL_MS 10000ULL', c)
        self.assertIn('if (now - aa_guard_blocked_ms >= AA_GUARD_BLOCKED_TTL_MS)', c)
        self.assertIn('aa_guard_blocked_ms = now_g;', c)
        self.assertIn('if (oem) return 0;', c)
        # hud copy stays in sync with both payload bundles
        hud = (CAR / 'aa-hud.py').read_bytes()
        self.assertEqual(hud, (AA_PAYLOAD / 'aa-hud.py').read_bytes())
        self.assertEqual(hud, (CP_PAYLOAD / 'aa-hud.py').read_bytes())
        self.assertEqual((CP_CAR / 'aa-hud.py').read_bytes(), (CP_PAYLOAD / 'aa-hud.py').read_bytes())


class B5MixTail(unittest.TestCase):
    def test_mix_tail_env(self):
        c = (SRC / 'aahu.c').read_text()
        self.assertIn('static int mix_tail_ms = 200;', c)
        self.assertIn('voice_tail_chunks = (mix_tail_ms + 19) / 20;', c)
        self.assertIn('getenv("AAHU_MIX_TAIL_MS")', c)
        self.assertIn('if (v > 1000) v = 1000;', c)
        self.assertIn('if (v < 20) v = 20;', c)
        self.assertIn('if (voice_tail_chunks < 1) voice_tail_chunks = 1;', c)
        self.assertIn('20~1000', (CAR / 'aahu.conf.example').read_text())
        self.assertNotIn('voice_tail_chunks = 30;', c)
        for f in ('run-aahu.sh', 'aahu.conf.example'):
            self.assertEqual((CAR / f).read_bytes(), (AA_PAYLOAD / f).read_bytes())
        r = (CAR / 'run-aahu.sh').read_text()
        self.assertIn('AAHU_MIX_TAIL_MS; do', r)
        self.assertIn('[ -n "${AAHU_MIX_TAIL_MS:-}" ] && export AAHU_MIX_TAIL_MS', r)


@unittest.skipUnless(shutil.which('gcc'), 'requires gcc for isolated C checks')
class BundleCChecks(unittest.TestCase):
    def test_pulse_tail_and_marker_boundaries(self):
        c = (SRC / 'aahu.c').read_text()
        # Compile the production functions without linking USB, TLS or vehicle services.
        code = r"""
#include <assert.h>
#include <errno.h>
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <sys/stat.h>
#include <time.h>
#include <utime.h>
#define lg(...) do { printf(__VA_ARGS__); puts(""); } while (0)
static uint64_t fake_ms = 100;
#define mono_ms() fake_ms
static int v_idr_urgent;
#define time(p) 1000
"""
        code += extract(c, '#define V_PULSE_FIRST_MS', '/* Focus off -> on')
        code += extract(c, 'static int vwr_idr_request_due_locked', '/* The decoder is gone')
        code += extract(c, 'static int oem_route_active(void)', 'static int aa_guard_wanted').replace('/tmp/', './')
        code += 'static int tail(void) { int mix_tail_ms = 200; int voice_tail_chunks;\n'
        code += extract(c, '    { const char *e = getenv("AAHU_MIX_TAIL_MS")', '    if (video_cmd && !vwr_started_thread)')
        code += extract(c, '    voice_tail_chunks = (mix_tail_ms + 19)', '    pthread_mutex_unlock')
        code += r"""
    return voice_tail_chunks;
}
int main(void) {
    const char *values[] = {"", "abc", "20x", "9999999999999999999999999", "0", "-1", "20", "21", "1001"};
    int expected[] = {10, 10, 10, 10, 1, 1, 1, 2, 50};
    for (unsigned i = 0; i < sizeof expected / sizeof *expected; i++) {
        setenv("AAHU_MIX_TAIL_MS", values[i], 1);
        assert(tail() == expected[i]);
    }
    v_idr_urgent = 1;
    assert(vwr_idr_urgent_now_locked(100, 1));
    v_idr_urgent = 1;
    assert(!vwr_idr_urgent_now_locked(2000, 1));
    assert(!vwr_idr_urgent_now_locked(2099, 1));
    assert(vwr_idr_urgent_now_locked(2100, 1));
    v_idr_urgent = 1;
    assert(!vwr_idr_urgent_now_locked(7000, 2));
    assert(!vwr_idr_urgent_now_locked(7099, 2));
    assert(vwr_idr_urgent_now_locked(7100, 2));
    assert(!oem_route_active());
    FILE *f = fopen("oem-route-active", "w");
    assert(f); fputs("1", f); fclose(f);
    for (int t = 969; t <= 1001; t++) {
        struct utimbuf stamp = {t, t};
        assert(utime("oem-route-active", &stamp) == 0);
        assert(oem_route_active() == (t >= 970 && t <= 1000));
        if (t == 969) {
            fake_ms += 59999;
            assert(!oem_route_active());
            fake_ms++;
            assert(!oem_route_active());
        }
    }
}
"""
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(['gcc', '-std=gnu99', '-x', 'c', '-', '-o', 'check'], cwd=tmp,
                           text=True, input=code, check=True)
            logs = subprocess.check_output(['./check'], cwd=tmp, text=True)
            self.assertEqual(logs.count('idr_block gate_ms=2000'), 1)
            self.assertEqual(logs.count('idr_block gate_ms=5000'), 1)
            self.assertEqual(logs.count('oem_route_ignore reason=stale'), 2)
            self.assertEqual(logs.count('oem_route_ignore reason=future'), 1)
            self.assertIn('action=overflow applied_ms=200 voice_tail_chunks=10', logs)
            self.assertIn('action=clamp applied_ms=20 voice_tail_chunks=1 raw="0"', logs)
            self.assertIn('action=invalid applied_ms=200 voice_tail_chunks=10 raw="abc"', logs)


class CSourceBalance(unittest.TestCase):
    """No C compiler/i386 toolchain in this container: lexical balance check on aahu.c (strings/comments aware)."""

    def test_balance(self):
        src = (SRC / 'aahu.c').read_text()
        i, n = 0, len(src)
        stack, pairs = [], {')': '(', '}': '{', ']': '['}
        line = 1
        while i < n:
            ch = src[i]
            if ch == '\n':
                line += 1
                i += 1
                continue
            if ch == '/' and i + 1 < n and src[i + 1] == '/':
                j = src.find('\n', i)
                i = n if j < 0 else j
                continue
            if ch == '/' and i + 1 < n and src[i + 1] == '*':
                j = src.find('*/', i + 2)
                self.assertGreater(j, 0, 'unterminated block comment')
                line += src.count('\n', i, j)
                i = j + 2
                continue
            if ch in ('"', "'"):
                q = ch
                i += 1
                while i < n:
                    if src[i] == '\\':
                        i += 2
                        continue
                    if src[i] == q:
                        i += 1
                        break
                    if src[i] == '\n':
                        line += 1
                    i += 1
                else:
                    self.fail('unterminated literal at line %d' % line)
                continue
            if ch in '({[':
                stack.append((ch, line))
            elif ch in ')}]':
                self.assertTrue(stack and stack[-1][0] == pairs[ch], 'unbalanced %s at line %d' % (ch, line))
                stack.pop()
            i += 1
        self.assertEqual(stack, [], 'unclosed brackets: %r' % stack[:5])


class R117Lite(unittest.TestCase):
    src = (CAR / 'dh-ui.py').read_text()

    def test_button_restored_to_main_original(self):
        self.assertIn('BTN_X, BTN_Y, BTN_W, BTN_H = 152, 8, 135, 76\n', self.src)
        self.assertNotIn('154, 12, 96, 54', self.src)
        self.assertIn("button_label = b'Android Auto' if MODE == 'aa' else b'CarPlay'", self.src)
        self.assertIn("tx = 24 if MODE == 'aa' else 38", self.src)
        self.assertIn('libx.XDrawString(dpy, btn_win, gc, tx, 43, button_label, len(button_label))', self.src)
        self.assertIn('btn_look = set_button_look(dpy, scr, depth, btn_win, MODE, BTN_W, BTN_H)', self.src)
        self.assertNotIn('[ AA ]', self.src)
        self.assertNotIn('tx, ty =', self.src)
        self.assertNotRegex(self.src, r"(?m)^\s*label\s*=\s*['\"]stock cls")

    def test_no_pr4_scan_or_verbose_logs(self):
        for token in ('visible = {}', 'stack = []', 'full_classes', 'stack_history', 'previous_stack',
                      'last_top', 'prev_top', 'describe_window', 'stock switch detail', 'popup small window',
                      'notification context', 'small_visible', 'small_now', 'preserve=True', 'key_trace'):
            self.assertNotIn(token, self.src, token)
        self.assertIn('def x_fetch_name(dpy, w):', self.src)
        self.assertIn('wname = x_fetch_name(dpy, w)', self.src)

    def test_navi_backing_removed(self):
        for token in ('backing_candidate', 'backing_pending', 'backing_cls', 'AA backing', 'navi-backing'):
            self.assertNotIn(token, self.src, token)
        for name in ('README.md', 'README.txt', 'sd_patch/README.txt', 'docs/car-feature-checklist.md'):
            self.assertNotRegex((ROOT / name).read_text(encoding='utf-8'), 'navi-backing|AA backing')

    def test_aa_voice_matches_main_original(self):
        aa = (CAR / 'aa-voice.sh').read_bytes()
        self.assertNotIn(b'log_pcm_owners', aa)
        self.assertNotIn(b'/proc/[0-9]*/fd/*', aa)
        self.assertIn(rb"awk '!/pcm\.c:24/ && !/pcm\.c:67/ && !/Calling My Poll/ && ++n <= 40", aa)
        self.assertEqual(len(aa.splitlines()), 26)
        self.assertEqual(hashlib.md5(aa).hexdigest(), '7a34388e6b29cbd6816a54b5d24b4719')

    def test_vr_raw_trace_removed(self):
        self.assertNotIn('trace_steering', self.src)
        self.assertNotIn('VR/raw', self.src)
        self.assertIn("dlog('VR/Key member=%s path=%s ints=%s hex=%s'", self.src)

    def test_functional_timestamps_kept(self):
        for key in ('phone_call_ts', 'phone_end_hint_ts', 'manual_key_ts', 'last_dis_input_ts', 'vr_return_key_ts'):
            self.assertIn("state['%s'] = ts" % key, self.src)
        self.assertIn("state['return_request'] = (ts, 'key59')", self.src)
        self.assertIn("dis_allowed = (not phone_ep['active'] and now_phone >= phone_until and", self.src)
        block = textwrap.dedent(extract(self.src, '                        if DEBUG_LOG:\n                            key =',
                                        "                        if MODE == 'aa':"))
        for debug in (False, True):
            lines = []
            g = dict(DEBUG_LOG=debug, state={}, ev_name='event1', otype=1, oval=1, log=lines.append)
            if debug:
                g.update(obs_by_code={}, action_logged=set(), DIS_AA_FORWARD={}, DIS_OBS_KEYNAMES={})
            for code in (61, 62, 33, 37):
                g.update(ocode=code, ts=code)
                exec(block, g)
            self.assertEqual(g['state'], dict(phone_call_ts=61, phone_end_hint_ts=62, manual_key_ts=37))
            self.assertEqual(bool(lines), debug)

    def test_keep_features_present(self):
        for token in ("VID_LOST_GRACE = 9.0 if MODE == 'aa' else 3.0", 'def register_dial(fd):',
                      "int(''.join(rel.split()), 16) in (2, 7)", 'def phone_decision(', '/disable-phone-auto-return',
                      "aa_feature('vr-return')", "aa_feature('return-bar')", "state['return_request'] = (now, 'bar')",
                      "show_bar = MODE != 'aa' or (bar_enabled and ready and not user_active)",
                      'def dis_absorbs(cls, have_stock_win):', 'window first seen:', 'len(seen_wins) < 60'):
            self.assertIn(token, self.src, token)

    def test_r117_version_and_sync(self):
        tag = (ROOT / 'VERSION').read_text().strip()
        self.assertEqual(tag, 'R1.1.7-car-test.6')
        self.assertRegex(tag, r'^R\d+\.\d+\.\d+(-[A-Za-z0-9.-]+)?$')
        self.assertEqual((CP_CAR / 'dh-ui.py').read_bytes(), (CAR / 'dh-ui.py').read_bytes())
        for folder in (AA_PAYLOAD, CP_PAYLOAD, CAR / 'dist/AA_INSTALL', CP_CAR / 'dist/CP_INSTALL'):
            sums = (folder / 'MD5SUMS').read_text().splitlines()
            for name in (['dh-ui.py', 'aa-voice.sh'] if folder.name == 'AA_INSTALL' else ['dh-ui.py']):
                data = (folder / name).read_bytes()
                self.assertEqual(data, (CAR / name).read_bytes())
                self.assertIn(hashlib.md5(data).hexdigest() + '  ' + name, sums)

    def test_debug_log_gate_default_off(self):
        from unittest.mock import patch, Mock, MagicMock
        flag = extract(self.src, 'DEBUG_LOG =', "os.environ['AAHU_HUD_MODE']")
        for mode, path, enabled in [('aa', '', False), ('aa', '/navi/AA_INSTALL/enable-debug-log', True),
                                    ('aa', '/rw_data/aahu/enable-debug-log', True),
                                    ('cp', '/rw_data/aahu/enable-debug-log', False)]:
            g = dict(MODE=mode, os=os, _snap_lock=MagicMock(), _snap=dict(run=False), threading=Mock(), _snap_worker=Mock())
            with patch('os.path.exists', side_effect=lambda name: name == path):
                exec(flag, g)
            self.assertEqual(g['DEBUG_LOG'], enabled)
            exec(extract(self.src, 'def log_alsa_snap(', 'def is_usb_connected('), g)
            g['log_alsa_snap']('show')
            self.assertEqual(g['threading'].Thread.called, enabled)
        for token in ('DIS event2 EVIOCGRAB=%d', 'DIS event2 grab failed', 'DIS key grab (X keycode',
                      'DIS conflict:', 'AppCamera entered: armed auto-resume', 'auto-resuming %s after AppCamera exit',
                      'AppNavi throttled', 'AppNavi priority restored', 'VR pressed event1 code=59 val=1',
                      'stock UI switched (cls=%s)', 'activating %s via switch/auto', '%s episode start',
                      '%s episode cancel', 'video unmapped (AA Exit pressed)'):
            self.assertIn(token, self.src, token)

    def test_check_logs_patterns_untouched(self):
        ps = (ROOT / 'sd_patch/check-logs.ps1').read_text(encoding='utf-8-sig')
        for message, pattern in [
                ('video window disappeared -> holding host for %.1fs decoder-recovery grace',
                 r'^video window disappeared -> holding host for [\d.]+s decoder-recovery grace'),
                ('decoder restart active -> keeping %s session (extend %d/%d, grace %.1fs)',
                 r'^decoder restart active -> keeping .* session \(extend '),
                ('%s session dropped', '^deactivate: .* session dropped')]:
            self.assertIn(message, self.src, message)
            self.assertIn(pattern, ps, pattern)
        self.assertIn('deactivate: %s', self.src)


class CarFeedback(unittest.TestCase):
    def test_button_label_after_stock_log(self):
        src = (CAR / 'dh-ui.py').read_text()
        lines = []
        g = dict(MODE='aa', log=lines.append, last_cls='AppNavi', DEBUG_LOG=True,
                 phone_ep=dict(active=True), top_stock_cls='AppBtPhone')
        exec(extract(src, 'button_label =', '    btn_look ='), g)
        for active in (True, False):
            g['user_active'] = active
            exec(textwrap.dedent(extract(src, '                    cls_label =',
                                         '                last_cls = top_stock_cls')), g)
            self.assertEqual(g['button_label'], b'Android Auto')
        self.assertTrue(lines[0].startswith('stock cls:'))
        self.assertTrue(lines[1].startswith('stock cls (idle):'))
        self.assertIn('tx, 43, button_label, len(button_label)', src)
        self.assertIn('btn_look = set_button_look(', src)

    def test_stock_switch_sequence(self):
        from unittest.mock import Mock
        src = (CAR / 'dh-ui.py').read_text()
        g = dict(MODE='aa', pending_stock=None, camera_up=False, standby=False,
                 vr_key=0, vr_map_ts=0, bar_phone_ts=0, state={}, dpy=0, libx=Mock(),
                 real_video=19, real_video_viewable=True, DEBUG_LOG=False,
                 place_marker=lambda w: True, log=lambda msg: None)
        exec(extract(src, 'PHONE_CLASSES =', 'def main():'), g)
        policy = textwrap.dedent(extract(src, "                if MODE == 'aa':\n                    if not stock_changed:",
                                          "                if stock_changed:\n                    if MODE == 'aa':"))
        def scan(now, cls='AppBtPhone', above=True, prev='AppHomeMenu'):
            g.update(now_phone=now, stock_changed=True, top_stock_cls=cls,
                     prev_stock_cls=prev, full_cls=cls, cur_stock_full=[1],
                     cur_set={1}, stock_above_marker=above, real_video_top=not above)
            exec(policy, g)
            return g['stock_changed']
        g.update(vr_key=10, vr_map_ts=10.1)
        self.assertFalse(scan(10.1, 'AppVR'))
        self.assertFalse(scan(12, prev='AppVR'))
        self.assertEqual(g['libx'].XMapRaised.call_count, 2)
        self.assertFalse(scan(15))
        self.assertEqual(len(g['pending_stock']), 4)
        self.assertTrue(scan(15.5, prev='AppBtPhone'))
        self.assertEqual(g['prev_stock_cls'], 'AppHomeMenu')
        g.update(bar_phone_ts=20, pending_stock=None)
        self.assertFalse(scan(20.2, 'AppVR'))
        self.assertFalse(scan(21))
        self.assertEqual(g['libx'].XMapRaised.call_count, 4)
        for override in ('manual_key_ts', 'phone_call_ts'):
            g['state'] = {override: 21}
            self.assertFalse(scan(21.2))
            self.assertTrue(scan(21.7))
            g['pending_stock'] = None
        self.assertFalse(g['overlay_guard']('AppBtPhone', 12, 0, 10.1, 0, 0, 0))
        self.assertFalse(g['overlay_guard']('AppBtPhone', 24, 0, 0, 20, 0, 0))

    def test_stock_geometry_and_camera(self):
        src = (CAR / 'dh-ui.py').read_text()
        g = {}
        exec(extract(src, 'PHONE_CLASSES =', 'def main():'), g)
        decide = g['stock_decision']
        self.assertEqual(decide(False, False, False, '', 1), 'background')
        self.assertEqual(decide(False, False, True, '', .25), 'wait')
        self.assertEqual(decide(False, False, True, '', .41), 'yield')
        self.assertEqual(decide(True, False, False, 'VR-chain', 0), 'yield')
        self.assertEqual(decide(False, True, True, 'direct-phone', 0), 'yield')
        self.assertNotIn('or stock_above_marker or bool(popup_cls)', src)

    def test_phone_and_grace(self):
        source = (CAR / 'dh-ui.py').read_text()
        g = {}
        exec(extract(source, 'PHONE_CLASSES =', 'def main():'), g)
        self.assertTrue(g['video_exit_now'](1, 0))
        self.assertFalse(g['video_exit_now'](1, 100))
        self.assertFalse(g['video_exit_now'](0, 100))
        ep = dict(start=10, cls='AppBtPhone', since=10, kind='phone',
                  origin='AppBtPhone', prev_stock_cls='AppHomeMenu')
        decide = g['phone_decision']
        for now, cls, hint, cancel, away, result in [
                (15, 'AppBtPhone', 12, False, False, 'wait'),
                (16, 'AppHomeMenu', 15, False, False, 'wait'),
                (18.5, 'AppHomeMenu', 15, False, False, 'hint'),
                (25, 'AppHomeMenu', 15, False, False, 'wait'),
                (25, 'AppHomeMenu', 15, False, True, 'away'),
                (25, 'AppHomeMenu', 22, True, False, 'cancel'),
                (26, 'AppRadio', 22, False, False, 'cancel'),
                (1210, 'AppHomeMenu', 1207, False, True, 'cancel')]:
            self.assertEqual(decide(ep, now, cls, hint, cancel, away), result)
        self.assertIn("'AppBtPhone'", extract(source, 'KNOWN_STOCK_CLASSES =', '])'))
        for token in ('if DEBUG_LOG:', 'stock cls (idle)', 'obs_by_code', 'keyobs act', 'dis_absorbs=', 'trigger_deactivate cls='):
            self.assertIn(token, source)
        self.assertNotIn('obs_logs < 200', source)

    def test_overlay_return(self):
        source = (CAR / 'dh-ui.py').read_text()
        g = {}
        exec(extract(source, 'PHONE_CLASSES =', 'def main():'), g)
        decide = g['phone_decision']
        self.assertFalse(g['message_popup']('AppSettings'))
        self.assertTrue(g['message_popup']('AppBtMessage'))
        for prev in ('AppNavi', 'AppHomeMenu'):
            for origin, kind, delay, result in [('AppBtPhone', 'phone', 3, 'away'),
                                                 ('AppSMS', 'popup', 1, 'popup')]:
                ep = dict(start=1, cls=origin, since=1, kind=kind, origin=origin,
                          prev_stock_cls=prev)
                self.assertEqual(decide(ep, 8, prev, 0, False, True), 'wait')
                self.assertEqual(decide(ep, 8+delay, prev, 0, False, True), result)
                self.assertEqual(decide(ep, 8+delay, prev, 0, True, True), 'cancel')
                self.assertEqual(decide(ep, 12, 'AppSettings', 0, False, True), 'cancel')
                self.assertEqual(decide(ep, 13, origin, 11, False, True), 'wait')
                if kind == 'popup':
                    self.assertEqual(decide(ep, 32, prev, 0, False, True), 'cancel')

    def test_dial_grab(self):
        import threading
        from unittest.mock import Mock
        src = (CAR / 'dh-ui.py').read_text()
        g = dict(threading=threading, fcntl=Mock(), EVIOCGRAB=1, log=Mock(),
                 state={'ui_shown': False}, wake_touch=Mock())
        exec(extract(src, '_dial_lock =', 'def _on_sig('), g)
        name = 'LGE IVI MICOM Dial Encoders'
        self.assertTrue(g['dial_only'](name, '0', '2'))
        self.assertTrue(g['dial_only']('LGE IVI MICOM Dial Encoders', '0', '7'))
        self.assertFalse(g['dial_only'](name, '1', '7'))
        for fields in [(name, '1 0', '2'), (name, '0', '3'), ('Hard Keys', '0', '2')]:
            self.assertFalse(g['dial_only'](*fields))
        g['_dial']['fd'] = 7
        for shown in (True, True, False):
            g['set_ui_shown'](shown)
        self.assertEqual([c.args for c in g['fcntl'].ioctl.call_args_list], [(7,1,1), (7,1,0)])
        self.assertFalse(g['_dial']['held'])

    def test_direct_return(self):
        src = (CAR / 'dh-ui.py').read_text()
        g = {}
        exec(extract(src, 'def direct_allowed', 'def dial_only'), g)
        for source in ('bar', 'key59', 'AppVR'):
            for ready, active, manual, now, valid in [
                    (True, False, 0, 10.2, True), (False, False, 0, 10.2, False),
                    (True, True, 0, 10.2, False), (True, False, 10.1, 10.2, False),
                    (True, False, 0, 12, False)]:
                self.assertEqual(g['direct_allowed'](source, 10, now, ready, active, manual, True, True), valid)
            self.assertFalse(g['direct_allowed'](source, 10, 10.2, True, False, 0,
                                                 source != 'bar', source == 'bar'))
        self.assertFalse(g['direct_allowed']('SWRCKey', 10, 10, True, False, 0, True, True))

    def test_tilt_forward_without_grab(self):
        from unittest.mock import Mock
        src = (CAR / 'dh-ui.py').read_text()
        g = dict(writer=Mock(), log=Mock(), state={'ui_shown': True, 'tilt_owned': ()},
                 time=time, dis_held_keys=set(), tilt_warned=set())
        exec(extract(src, 'PHONE_CLASSES =', 'def main():'), g)
        block = extract(src, '                                    aa_kc = _DIS_KEY_MAP[ocode]',
                        '                                elif ocode == 59')
        for code in (75,77,80,72,82) * 2:
            for val in (1,0):
                g.update(_DIS_KEY_MAP=g['DIS_AA_FORWARD'], ocode=code, oval=val)
                exec('for _ in range(1):\n'+block, g)
        self.assertEqual([c.args[0] for c in g['writer'].send.call_args_list],
                         ['k %d %d\n' % (k,v) for k in (21,22,20,19,23) * 2 for v in (1,0)])
        self.assertEqual(g['log'].call_count, 4)

    def test_x_tilt_conflict_and_release(self):
        from unittest.mock import Mock
        src = (CAR / 'dh-ui.py').read_text()
        x = Mock()
        err = {}
        def request(dpy, key, mod, *args):
            err['code'] = 10 if key == 83 else 0
        x.XGrabKey.side_effect = request
        g = dict(MODE='aa', state={'dis_obs_ready': True}, xerr_state=err,
                 libx=x, dpy=0, root=1, log=Mock(), sys=__import__('sys'))
        exec(extract(src, 'PHONE_CLASSES =', 'def main():'), g)
        exec(textwrap.dedent(extract(src, '    DIS_X11_KEYCODES =', '    def note_dis_keypress')), g)
        g['set_dis_xgrab'](True)
        self.assertEqual(set(g['state']['tilt_owned']), {90,44,85,88,80})
        self.assertEqual(set(c.args[1]-8 for c in x.XGrabKey.call_args_list), {82,36,75,77,80,72})
        g['set_dis_xgrab'](False)
        self.assertFalse(g['grabbed_dis_kcs'])
        x.XUngrabKeyboard.assert_called_once()

    def test_shared_stop_deadline(self):
        src = (CP_CAR / 'AppUpgrade').read_text()
        script = extract(src, 'stop_queued() {', '# Safely stop verified')
        script += """
STOP_SET="11:111 22:222 33:333"
log() { echo "$*"; }
sleep() { echo tick; }
same_alive() { return 0; }
sig_if_same() { echo "$2 $1"; }
stop_queued
"""
        out = subprocess.check_output(['dash', '-c', script], text=True).splitlines()
        self.assertEqual(out[:5], ['TERM 11:111', 'TERM 22:222', 'TERM 33:333', 'tick', 'tick'])
        self.assertEqual(out.count('tick'), 2)
        self.assertIn('KILL 33:333', out)

    def test_hud_arbitration(self):
        from types import SimpleNamespace
        source = (CAR / 'aa-hud.py').read_text()
        g = {'os': SimpleNamespace(environ={})}
        exec(extract(source, 'def bounded_seconds', 'OEM_SEARCH_PAUSE_S ='), g)
        self.assertFalse(g['idle_clear_due'](False, 10, 311))
        self.assertTrue(g['idle_clear_due'](True, 10, 1811))
        self.assertEqual(g['MEDIA_PAUSE_CLEAR_S'], 600)
        self.assertEqual(g['IGNORE_B0'], {8})
        self.assertTrue(g['cluster_ignored'](0x12, 'ch0x10'))
        for code in (0x41, 0x71, 0x74, 0x72, 0x73):
            self.assertFalse(g['cluster_ignored'](code, 'ch0x10'))
        self.assertFalse(g['cluster_ignored'](0x12, 'unknown'))
        g['IGNORE_CONFIG'] = '0x08'
        self.assertFalse(g['cluster_ignored'](0x12, 'ch0x10'))
        self.assertEqual(g['ignored_sources']('0x08,0x12'), {8, 18})
        self.assertIn('turn waiting dist', source)
        block = extract(source, '            if cid == 0x0114 and dlc == 8:', '            if cid == 0x0115')
        logs = []
        tx = SimpleNamespace(observed_b0=-1, src_check=0, observed_src=None,
                             media_tx_active=True, media_yield_until=0, stock_0114_ts=0,
                             stock_0114_b0=-1, stock_last_seen=0, stock_0114_frame=None,
                             last_can_bytes={}, last_cantp_bytes={}, last_48f_frame='')
        g.update(self=tx, cid=0x114, dlc=8, audio_source=lambda: 'unknown', log=logs.append,
                 binascii=SimpleNamespace(hexlify=lambda data: 'raw'))
        # (now, b0, yield_after, held_b0, stamp, media_tx_active_after)
        for now, code, until, held, stamp, active in [
                (1, 0x08, 0.0, 0, 1, True),        # idle (ignored) keeps media running
                (2, 0x12, 1e18, 0x12, 2, False),    # active BT -> full yield
                (12, 0x12, 1e18, 0x12, 2, False),   # same source: latched, transition stamp kept
                (13, 0x08, 0.0, 0, 13, False),      # stock idle releases the full yield
                (14, 0x41, 1e18, 0x41, 14, False),  # radio -> full yield
                (15, 0x61, 1e18, 0x41, 14, False),  # our own iPod frame ignored
                (16, 0x41, 1e18, 0x41, 14, False),  # same source: latched
                (17, 0x00, 0.0, 0, 17, False),      # stock 0x00 idle releases the full yield
                (18, 0x41, 1e18, 0x41, 18, False)]: # active again after idle -> new full yield
            g.update(now=now, data=chr(code)*8)
            exec('for _ in range(1):\n' + block, g)
            self.assertEqual((tx.media_yield_until, tx.stock_0114_b0, tx.stock_0114_ts),
                             (until, held, stamp))
            self.assertEqual(tx.media_tx_active, active)
        self.assertIn('src=unknown', logs[0])
        joined = '\n'.join(logs)
        self.assertIn('yielding cluster media until stock idle', joined)
        self.assertIn('resuming cluster media', joined)

    def test_cluster_media_opt_in(self):
        from types import SimpleNamespace
        source = (CAR / 'aa-hud.py').read_text()
        flag_line = extract(source, 'ENABLE_CLUSTER_MEDIA =', '\n# PERMANENT SAFETY')

        def flag(env):
            g = {'os': SimpleNamespace(environ=env)}
            exec(flag_line, g)
            return g['ENABLE_CLUSTER_MEDIA']

        self.assertFalse(flag({}))
        self.assertFalse(flag({'AAHU_CLUSTER_MEDIA': '0'}))
        self.assertTrue(flag({'AAHU_CLUSTER_MEDIA': '1'}))
        block = extract(source, 'def hud_disabled():', 'def log(msg):')

        def disabled(mode, env_flag, paths):
            environ = {'AAHU_HUD_MODE': mode}
            if env_flag is not None:
                environ['AAHU_CLUSTER_MEDIA'] = env_flag
            ns = {'os': SimpleNamespace(environ=environ,
                                       path=SimpleNamespace(exists=lambda name: name in paths)),
                  'ENABLE_HUD_TX': True, 'ENABLE_CLUSTER_MEDIA': env_flag == '1'}
            exec(block, ns)
            return ns['cluster_media_disabled']()

        self.assertTrue(disabled('aa', None, set()))
        self.assertFalse(disabled('aa', None, {'/navi/AA_INSTALL/enable-cluster-media'}))
        self.assertFalse(disabled('aa', None, {'/rw_data/aahu/enable-cluster-media'}))
        self.assertTrue(disabled('aa', None, {'/navi/AA_INSTALL/enable-cluster-media',
                                              '/rw_data/aahu/disable-cluster-media'}))
        self.assertFalse(disabled('aa', '1', set()))
        self.assertTrue(disabled('aa', '1', {'/rw_data/aahu/disable-cluster-media'}))
        self.assertTrue(disabled('aa', '1', {'/navi/AA_INSTALL/disable-hud'}))
        self.assertFalse(disabled('cp', None, {'/rw_data/dhcp/enable-cluster-media'}))
        self.assertFalse(disabled('cp', None, {'/navi/CP_INSTALL/enable-cluster-media'}))
        self.assertTrue(disabled('cp', None, {'/navi/AA_INSTALL/enable-cluster-media'}))
        self.assertFalse(disabled('cp', '1', set()))
        self.assertTrue(disabled('cp', '1', {'/navi/CP_INSTALL/disable-cluster-media'}))

    def test_stock_media_blocks_takeover(self):
        from types import SimpleNamespace
        source = (CAR / 'aa-hud.py').read_text()
        g = {}
        exec(textwrap.dedent(extract(source, '    def _stock_media_blocks_takeover',
                                     '    def send_media_update')), g)
        blocks = g['_stock_media_blocks_takeover']
        self.assertTrue(blocks(SimpleNamespace(media_yield_until=1e18, stock_0114_b0=0), 0.0))
        self.assertTrue(blocks(SimpleNamespace(media_yield_until=0.0, stock_0114_b0=0x41), 1e6))
        self.assertFalse(blocks(SimpleNamespace(media_yield_until=0.0, stock_0114_b0=0), 1e6))
        self.assertFalse(blocks(SimpleNamespace(media_yield_until=0.0, stock_0114_b0=-1), 0.0))


if __name__ == '__main__':
    unittest.main()
