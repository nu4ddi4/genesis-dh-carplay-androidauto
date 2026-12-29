"""Run standalone installers/uninstallers against temporary roots and check recovery behavior."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PAYLOAD = ROOT / "sd_patch/payload"
KINDS = (
    ("AA", "aahu", "start-aa.sh", "myip.sh.before-aa"),
    ("CP", "dhcp", "start-cp.sh", "myip.sh.before-cp"),
    ("IM", "imirror", "start-im.sh", "myip.sh.before-im"),
)


class HookTests(unittest.TestCase):
    def test_removal(self):
        recovery = (ROOT / "recover/AppUpgrade").read_text()
        guard = recovery[recovery.index("valid_hooks()"):recovery.index("cleanup_internal()")]
        for kind, name in (("AA", "aahu"), ("CP", "dhcp"), ("IM", "imirror")):
            script = ROOT / "sd_patch/payload" / (kind + "_INSTALL") / "uninstall.sh"
            start = f"# >>> {name} (test)\n/rw_data/{name}/start.sh &\n"
            end = f"# <<< {name}\n"
            other = "dhcp" if kind == "AA" else "aahu"
            cases = [
                (start + end, True),
                (start, False),
                (end, False),
                (start + f"# <<< {other}\n", False),
                (start + f"# >>> {other}\n# <<< {other}\n" + end, False),
            ]
            for shell in ("dash", "bash"):
                for block, valid in cases:
                    with self.subTest(shell=shell, kind=kind, block=block), tempfile.TemporaryDirectory() as tmp:
                        hook = Path(tmp) / "home/meego/myip.sh"
                        hook.parent.mkdir(parents=True)
                        patch = Path(tmp) / "rw_data" / name
                        patch.mkdir(parents=True)
                        before = "#!/bin/sh\n" + block + "echo OEM\n"
                        hook.write_text(before)
                        check = subprocess.run([shell, "-c", guard + 'valid_hooks "$1"', "test", hook])
                        self.assertEqual(check.returncode == 0, valid)
                        result = subprocess.run([shell, script], capture_output=True,
                                                env={**os.environ, kind + "_ROOT": tmp})
                        self.assertEqual(result.returncode == 0, valid, result.stderr)
                        self.assertEqual(hook.read_text(), "#!/bin/sh\necho OEM\n" if valid else before)
                        self.assertEqual(patch.exists(), not valid)


def make_root(tmp):
    root = tmp / "root"
    for name in ("aahu", "dhcp", "imirror"):
        (root / "rw_data" / name).mkdir(parents=True)
    (root / "home/meego").mkdir(parents=True)
    return root


def run_install(kind, root):
    script = PAYLOAD / (kind + "_INSTALL") / "install.sh"
    return subprocess.run(["sh", str(script)], capture_output=True, text=True,
                          env={**os.environ, kind + "_ROOT": str(root)})


class InstallHardening(unittest.TestCase):
    """M1/M3/M4/L3: hook placement, sh -n gate, kill-switch preservation, created-myip marker."""

    def test_m3_conditional_or_function_exit_gets_toplevel_hook(self):
        bodies = [
            "#!/bin/sh\nif [ -f /tmp/never-exists ]; then\n  exit 0\nfi\necho OEM\n",
            "#!/bin/sh\nif [ -f /tmp/never-exists ]; then\nexit 0\nfi\necho OEM\n",
            "#!/bin/sh\ncleanup() {\n  exit 0\n}\necho OEM\n",
            "#!/bin/sh\nwhile read x; do\nexit 0\ndone < /tmp/x\necho OEM\n",
        ]
        for kind, name, _start, _bak in KINDS:
            for body in bodies:
                with self.subTest(kind=kind, body=body), tempfile.TemporaryDirectory() as tmp:
                    root = make_root(Path(tmp))
                    hook = root / "home/meego/myip.sh"
                    hook.write_text(body)
                    res = run_install(kind, root)
                    self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                    text = hook.read_text()
                    self.assertEqual(text.count("# >>> "), 1)
                    # the hook is appended after the conditional/function block (top level)
                    self.assertTrue(text.startswith(body.rstrip("\n") + "\n# >>> "), text)
                    self.assertEqual(subprocess.run(["dash", "-n", str(hook)]).returncode, 0)

    def test_m3_toplevel_final_exit_stays_last(self):
        for kind, _name, _start, _bak in KINDS:
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                root = make_root(Path(tmp))
                hook = root / "home/meego/myip.sh"
                hook.write_text("#!/bin/sh\nif [ -f /tmp/x ]; then\n  echo yes\nfi\nexit 0\n")
                res = run_install(kind, root)
                self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                lines = hook.read_text().splitlines()
                self.assertEqual(lines[-1], "exit 0")
                self.assertIn("# >>> ", "\n".join(lines[:-1]))

    def test_m3_invalid_myip_left_untouched(self):
        broken = '#!/bin/sh\necho "unterminated\n'
        for kind, name, _start, _bak in KINDS:
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                root = make_root(Path(tmp))
                hook = root / "home/meego/myip.sh"
                hook.write_text(broken)
                res = run_install(kind, root)
                self.assertNotEqual(res.returncode, 0)
                self.assertEqual(hook.read_text(), broken)
                self.assertFalse((root / "rw_data" / name / ".myip.tmp").exists())

    def test_m4_disable_kill_switch_preserved(self):
        for kind, name, _start, _bak in KINDS:
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                root = make_root(Path(tmp))
                dst = root / "rw_data" / name
                (dst / "disable").write_text("1\n")
                (dst / "auto-480p").write_text("")
                (root / "home/meego/myip.sh").write_text("#!/bin/sh\necho OEM\n")
                for _run in range(2):  # install + update
                    res = run_install(kind, root)
                    self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                    self.assertEqual((dst / "disable").read_text(), "1\n")
                if kind == "AA":
                    self.assertFalse((dst / "auto-480p").exists())

    def test_m1_sync_runs_before_myip_edit(self):
        for kind, _name, _start, _bak in KINDS:
            text = (PAYLOAD / (kind + "_INSTALL") / "install.sh").read_text()
            self.assertIn("\nsync\n", text)
            self.assertLess(text.index("\nsync\n"), text.index('EXIT_LN=$(hook_exit_lineno'))

    def test_fresh_install_creates_created_myip_and_backup(self):
        for kind, name, _start, bak in KINDS:
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                root = make_root(Path(tmp))
                res = run_install(kind, root)
                self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                self.assertTrue((root / "rw_data" / name / "created-myip").exists())
                self.assertEqual((root / "rw_data" / name / bak).read_text(), "#!/bin/sh\n")


AWK_REMOVER = r"/\/rw_data\/(aahu|dhcp|imirror)\//"


def rewrite_recovery(root):
    """Point recover/AppUpgrade at a temporary root instead of the vehicle's fixed paths."""
    src = (ROOT / "recover/AppUpgrade").read_text()
    assert src.count(AWK_REMOVER) == 1
    src = src.replace(AWK_REMOVER, "@AWKRE@")
    src = src.replace("/rw_data/home/meego", "@RH@")
    src = src.replace("/home/meego", "@H@")
    src = src.replace("/rw_data", "@R@")
    src = src.replace("/tmp/", "@T@/")
    src = src.replace("dh_mktemp /tmp ", "dh_mktemp @T@ ")
    src = src.replace("/usr/bin/python", "/bin/false")  # no X11 banner in tests
    src = (src.replace("@RH@", str(root / "rw_data/home/meego"))
              .replace("@T@", str(root / "tmp"))
              .replace("@R@", str(root / "rw_data"))
              .replace("@H@", str(root / "home/meego")))
    return src.replace("@AWKRE@", AWK_REMOVER)


def prepare(tmp):
    root = tmp / "root"
    sd = tmp / "sd"
    for d in ("rw_data/home/meego", "rw_data/aahu", "rw_data/dhcp", "rw_data/imirror", "tmp", "home/meego"):
        (root / d).mkdir(parents=True)
    sd.mkdir()
    return root, sd


def run_recovery(root, sd):
    script = sd / "AppUpgrade"
    script.write_text(rewrite_recovery(root))
    script.chmod(0o755)
    return subprocess.run(["sh", str(script)], capture_output=True, text=True, timeout=60)


class RecoveryFallback(unittest.TestCase):
    """M5 corrupted hook markers fall back to myip.sh.before-*; M6 restores AppUpgrade.stock.bak."""

    def corrupt(self, name):
        return ("#!/bin/sh\n"
                f"# >>> {name} (test)\n"
                f"/rw_data/{name}/start.sh </dev/null >/dev/null 2>&1 &\n"
                "echo OEM\n")  # closing "# <<<" marker is missing

    def test_m5_corrupt_marker_restores_before_backup(self):
        backup = "#!/bin/sh\necho OEM\n"
        for kind, name, _start, bak in KINDS:
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                root, sd = prepare(Path(tmp))
                (root / "rw_data" / name / bak).write_text(backup)
                (root / "rw_data" / name / "created-myip").write_text("")
                (root / "home/meego/myip.sh").write_text(self.corrupt(name))
                res = run_recovery(root, sd)
                self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                self.assertEqual((root / "home/meego/myip.sh").read_text(), backup)
                log = (sd / "DH_LOGS/dh-recover.log").read_text()
                self.assertIn(f"restored myip.sh from", log)
                self.assertIn(bak, log)
                self.assertIn("Recovery COMPLETE", log)
                self.assertFalse((root / "rw_data" / name).exists())
                self.assertTrue((root / "rw_data/home/meego/upgrade_pass").exists())

    def test_m5_corrupt_marker_without_backup_is_partial(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, sd = prepare(Path(tmp))
            bad = self.corrupt("aahu")
            (root / "rw_data/aahu/created-myip").write_text("")
            (root / "home/meego/myip.sh").write_text(bad)
            res = run_recovery(root, sd)
            self.assertEqual(res.returncode, 1)
            self.assertEqual((root / "home/meego/myip.sh").read_text(), bad)
            self.assertTrue((root / "rw_data/aahu").exists())
            self.assertTrue((sd / "AppUpgrade").exists())
            log = (sd / "DH_LOGS/dh-recover.log").read_text()
            self.assertIn("INTERNAL CLEANUP FAILED", log)
            self.assertNotIn("Recovery COMPLETE", log)

    def test_m6_stock_backup_restored_to_appupgrade(self):
        stock = b"\x7fELF\x01\x01\x01GENESIS-STOCK-APPUPGRADE"
        with tempfile.TemporaryDirectory() as tmp:
            root, sd = prepare(Path(tmp))
            (root / "home/meego/myip.sh").write_text("#!/bin/sh\necho OEM\n")
            (sd / "AA_INSTALL").mkdir()
            (sd / "cp-appupgrade.log").write_text("log\n")
            (sd / "AppUpgrade.stock.bak").write_bytes(stock)
            res = run_recovery(root, sd)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertEqual((sd / "AppUpgrade").read_bytes(), stock)
            self.assertFalse((sd / "AppUpgrade.stock.bak").exists())
            self.assertFalse((sd / "AA_INSTALL").exists())
            self.assertFalse((sd / "cp-appupgrade.log").exists())
            log = (sd / "DH_LOGS/dh-recover.log").read_text()
            self.assertIn("restored stock AppUpgrade from AppUpgrade.stock.bak", log)
            self.assertIn("Recovery COMPLETE", log)
            self.assertTrue((root / "rw_data/home/meego/upgrade_pass").exists())

    def test_m6_invalid_stock_backup_is_kept_intact(self):
        junk = b"not an ELF, just text\n"
        with tempfile.TemporaryDirectory() as tmp:
            root, sd = prepare(Path(tmp))
            (root / "home/meego/myip.sh").write_text("#!/bin/sh\necho OEM\n")
            (sd / "AppUpgrade.stock.bak").write_bytes(junk)
            res = run_recovery(root, sd)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertEqual((sd / "AppUpgrade.stock.bak").read_bytes(), junk)
            self.assertFalse((sd / "AppUpgrade").exists())  # recovery script removed as before
            log = (sd / "DH_LOGS/dh-recover.log").read_text()
            self.assertIn("empty or not an ELF - kept intact", log)
            self.assertIn("Recovery COMPLETE", log)

    def test_m6_without_stock_backup_removes_recovery_script(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, sd = prepare(Path(tmp))
            (root / "home/meego/myip.sh").write_text("#!/bin/sh\necho OEM\n")
            res = run_recovery(root, sd)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertFalse((sd / "AppUpgrade").exists())
            self.assertFalse((sd / "AppUpgrade.stock.bak").exists())

    def test_l4_stale_appupgrade_residue_removed_from_sd(self):
        """L4: AppUpgrade.previous / AppUpgrade.new-* left by a crashed PC copy are cleaned on recovery."""
        with tempfile.TemporaryDirectory() as tmp:
            root, sd = prepare(Path(tmp))
            (root / "home/meego/myip.sh").write_text("#!/bin/sh\necho OEM\n")
            (sd / "AppUpgrade.previous").write_bytes(b"old")
            (sd / "AppUpgrade.new-0123abcd").write_bytes(b"partial")
            (sd / "AppUpgrade.new-other").write_bytes(b"partial2")
            (sd / "AA_INSTALL").mkdir()
            res = run_recovery(root, sd)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertFalse((sd / "AppUpgrade.previous").exists())
            self.assertFalse((sd / "AppUpgrade.new-0123abcd").exists())
            self.assertFalse((sd / "AppUpgrade.new-other").exists())
            self.assertFalse((sd / "AA_INSTALL").exists())
            self.assertFalse((sd / "AppUpgrade").exists())
            log = (sd / "DH_LOGS/dh-recover.log").read_text()
            self.assertIn("AppUpgrade.previous", log)
            self.assertIn("AppUpgrade.new-0123abcd", log)
            self.assertIn("Recovery COMPLETE", log)

    def test_l5_sd_only_failure_marks_upgrade_fail_and_retry_completes(self):
        """L5: internal cleanup done + only SD finishing failed -> honest upgrade_fail, clear log, retry OK."""
        with tempfile.TemporaryDirectory() as tmp:
            root, sd = prepare(Path(tmp))
            (root / "home/meego/myip.sh").write_text(
                "#!/bin/sh\n"
                "# >>> aahu (test)\n"
                "/rw_data/aahu/start-aa.sh </dev/null >/dev/null 2>&1 &\n"
                "# <<< aahu\n"
                "echo OEM\n")
            (root / "rw_data/aahu/created-myip").write_text("")
            (root / "rw_data/aahu/start-aa.sh").write_text("#!/bin/sh\n")
            (sd / "AA_INSTALL").mkdir()
            (sd / "AA_INSTALL/install.sh").write_text("#!/bin/sh\n")
            (sd / "cp-appupgrade.log").write_text("log\n")
            (sd / "DH_LOGS").mkdir()
            script = sd / "AppUpgrade"
            script.write_text(rewrite_recovery(root))
            script.chmod(0o755)
            os.chmod(sd, 0o555)  # SD root not writable -> only the SD finishing steps fail
            try:
                res = subprocess.run(["sh", str(script)], capture_output=True, text=True, timeout=60)
            finally:
                os.chmod(sd, 0o755)
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
            # vehicle side is already stock (internal cleanup succeeded)
            self.assertFalse((root / "rw_data/aahu").exists())
            self.assertEqual((root / "home/meego/myip.sh").read_text(), "#!/bin/sh\necho OEM\n")
            # honest marker: upgrade_fail (never upgrade_pass) for the unfinished SD step
            self.assertTrue((root / "rw_data/home/meego/upgrade_fail").exists())
            self.assertFalse((root / "rw_data/home/meego/upgrade_pass").exists())
            # retry safety: the recovery script and SD contents are still there
            self.assertTrue(script.exists())
            self.assertTrue((sd / "AA_INSTALL").exists())
            log = (sd / "DH_LOGS/dh-recover.log").read_text()
            self.assertIn("internal cleanup complete", log)
            self.assertIn("only SD card finishing failed: SD CLEANUP FAILED", log)
            self.assertIn("reported upgrade_fail marker (upgrade_pass removed)", log)
            self.assertIn("Recovery PARTIAL - SD CLEANUP FAILED (INTERNAL OK - SD RETRY)", log)
            self.assertNotIn("Recovery COMPLETE", log)
            # retrying the same recovery SD once the card is writable completes cleanly
            res = subprocess.run(["sh", str(script)], capture_output=True, text=True, timeout=60)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertTrue((root / "rw_data/home/meego/upgrade_pass").exists())
            self.assertFalse((root / "rw_data/home/meego/upgrade_fail").exists())
            self.assertFalse((sd / "AA_INSTALL").exists())
            self.assertFalse((sd / "AppUpgrade").exists())
            log = (sd / "DH_LOGS/dh-recover.log").read_text()
            self.assertIn("Recovery COMPLETE", log)


if __name__ == "__main__":
    unittest.main()
