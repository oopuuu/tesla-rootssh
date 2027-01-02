#!/usr/bin/env python3
"""回归：换 Wi-Fi / IP 重插 U 盘时，fixip.sh 与 ssh_agent.sh 必须重启旧 revwatch 进程。"""
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAC_DIR = os.path.join(ROOT, "mac")
WIN_DIR = os.path.join(ROOT, "win", "scripts")
if MAC_DIR not in sys.path:
    sys.path.insert(0, MAC_DIR)

import lvm_usb as L  # noqa: E402

SAFE_TRAP = '''trap '[ "$(cat "$PIDFILE" 2>/dev/null)" = "$$" ] && rm -f "$PIDFILE"' EXIT'''


class TestRevwatchRestart(unittest.TestCase):
    def test_fixip_restarts_existing_revwatch(self):
        for d in (MAC_DIR, WIN_DIR):
            p = os.path.join(d, "fixip.template.sh")
            with open(p, encoding="utf-8") as f:
                txt = f.read()
            self.assertIn(SAFE_TRAP, txt, p)
            self.assertNotIn("watchdog already running", txt, p)
            self.assertIn("stopped old watchdog pid=$P", txt, p)
            self.assertIn("rm -f /tmp/revwatch.pid", txt, p)
            self.assertIn("setsid /bin/sh /home/tesla/revwatch.sh", txt, p)

    def test_ssh_agent_restarts_existing_revwatch_and_fits_8192(self):
        for d in (MAC_DIR, WIN_DIR):
            p = os.path.join(d, "lvm", "ssh_agent.sh")
            with open(p, encoding="utf-8") as f:
                txt = f.read()
            self.assertIn(SAFE_TRAP, txt, p)
            self.assertNotIn("revwatch already running", txt, p)
            self.assertIn("stopped old revwatch pid=$RP", txt, p)
            self.assertIn("rm -f /tmp/revwatch.pid", txt, p)
        ag = L.render_agent("172.20.10.4 192.168.1.10", 2222)
        self.assertLessEqual(len(ag), L.AGENT_BYTES)

    def test_mac_win_parity_and_sh_syntax(self):
        for rel in ("fixip.template.sh", os.path.join("lvm", "ssh_agent.sh")):
            pm = os.path.join(MAC_DIR, rel)
            pw = os.path.join(WIN_DIR, rel)
            with open(pm, "rb") as fm, open(pw, "rb") as fw:
                self.assertEqual(fm.read(), fw.read(), rel)
            r = subprocess.run(["/bin/sh", "-n", pm], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, "%s: %s" % (pm, r.stderr))

    def test_pidfile_trap_does_not_delete_newer_pid(self):
        with tempfile.TemporaryDirectory() as td:
            pidfile = os.path.join(td, "revwatch.pid")
            script = (
                'PIDFILE="%s"\n'
                'echo $$ > "$PIDFILE"\n'
                '%s\n'
                'echo 999999 > "$PIDFILE"\n'
            ) % (pidfile, SAFE_TRAP)
            r = subprocess.run(["/bin/sh", "-c", script], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue(os.path.exists(pidfile))
            with open(pidfile, encoding="ascii") as f:
                self.assertEqual(f.read().strip(), "999999")


if __name__ == "__main__":
    unittest.main()
