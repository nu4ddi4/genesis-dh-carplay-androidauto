"""Run standalone removers against temporary roots and check recovery preflight."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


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


if __name__ == "__main__":
    unittest.main()
