#!/usr/bin/env python3
"""回归：双平台在启动服务 / 制作 U 盘前自动刷新网卡，避免静默写入切换网络前的失效旧 IP。"""
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAC_SWIFT = os.path.join(ROOT, "mac", "app", "RootSSH", "main.swift")
WIN_PAGE = os.path.join(ROOT, "win", "PageHome.cs")


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _slice(text, start, end):
    s = text.index(start)
    return text[s:text.index(end, s)]


class TestStaleNicRefresh(unittest.TestCase):
    def test_mac_refreshes_nics_before_usb_and_services(self):
        sw = _read(MAC_SWIFT)

        start_svc = _slice(sw, "func startServices(", "func stopServices(")
        self.assertIn("if !silent { await refreshNics() }", start_svc)
        self.assertLess(start_svc.index("refreshNics()"), start_svc.index("make_fixip.py"))

        create_usb = _slice(sw, "func createUSB()", "func inspectDisk()")
        self.assertIn("await refreshNics()", create_usb)
        self.assertLess(create_usb.index("await refreshNics()"),
                        create_usb.index("let ip = selectedNic"))

        create_lvm = _slice(sw, "func createLVMUSB()", "func inspectLVM()")
        self.assertIn("await refreshNics()", create_lvm)
        self.assertLess(create_lvm.index("await refreshNics()"),
                        create_lvm.index("let ip = selectedNic"))

    def test_win_load_nic_preserves_ip_and_refreshes_before_actions(self):
        cs = _read(WIN_PAGE)

        load_nic = _slice(cs, "void LoadNic()", "void UpdNic()")
        self.assertIn("var prevIp =", load_nic)
        self.assertIn("nics.FindIndex(x => x.ip == prevIp)", load_nic)

        b_ssh = _slice(cs, "bSsh.Click +=", "bStop.Click +=")
        self.assertIn("LoadNic(); UpdNic();", b_ssh)

        b_make = _slice(cs, "bMake.Click +=", "bChk.Click +=")
        self.assertIn("LoadNic(); UpdNic();", b_make)
        self.assertLess(b_make.index("LoadNic(); UpdNic();"), b_make.index("var ip ="))

        b_lvm = _slice(cs, "bLvm.Click +=", "bLvmChk.Click +=")
        self.assertIn("LoadNic(); UpdNic();", b_lvm)
        self.assertLess(b_lvm.index("LoadNic(); UpdNic();"), b_lvm.index("var ip ="))


if __name__ == "__main__":
    unittest.main()
