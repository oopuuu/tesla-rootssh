#!/usr/bin/env python3
"""回归：Windows 300.12 造盘应按 build JSON 的 path 读镜像，并在联网模式下自动起后台服务。"""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAC_DIR = os.path.join(ROOT, "mac")
WIN_PAGE = os.path.join(ROOT, "win", "PageHome.cs")
if MAC_DIR not in sys.path:
    sys.path.insert(0, MAC_DIR)

import lvm_usb as L  # noqa: E402


def _blvm_block():
    with open(WIN_PAGE, encoding="utf-8") as f:
        cs = f.read()
    s = cs.index("bLvm.Click +=")
    return cs[s:cs.index("bLvmChk.Click +=", s)]


class TestWinLvmPathAndService(unittest.TestCase):
    def test_blvm_reads_path_from_build_json(self):
        block = _blvm_block()
        self.assertIn('TryGetProperty("path"', block)
        self.assertIn("System.IO.File.ReadAllBytes(imgPath)", block)
        self.assertNotIn("System.IO.File.ReadAllBytes(LvmDisk.ImagePath)", block)

    def test_blvm_starts_services_for_network_agents(self):
        block = _blvm_block()
        self.assertIn("if (lvmAgent.SelectedIndex != 1)", block)
        self.assertIn("ServiceMgr.Start(out var sm, ip, nmac);", block)
        self.assertIn("RefreshStatus();", block)

    def test_sector_build_returns_distinct_path_in_json(self):
        with tempfile.TemporaryDirectory() as td:
            buf = io.StringIO()
            with mock.patch.object(L, "appdata_dir", return_value=td):
                with redirect_stdout(buf):
                    rc = L.cmd_build(["172.20.10.4"], 2222, None, chip="atom", agent="sector")
            self.assertEqual(rc, 0)
            res = json.loads(buf.getvalue().strip())
            self.assertTrue(res["ok"])
            self.assertTrue(os.path.isfile(res["path"]))
            self.assertTrue(res["path"].endswith("lvm_sector_atom_usb.img"))
            self.assertFalse(res["path"].endswith("lvm_B_66030_usb.img"))


if __name__ == "__main__":
    unittest.main()
