"""Watch browser-discovery + platform-guard tests (no real devices)."""

from __future__ import annotations

import os
import unittest
import unittest.mock
from pathlib import Path

from skillrack_cli.watch import browser as watch_browser


class BrowserDiscoveryTests(unittest.TestCase):
    def test_windows_candidates_find_chrome_or_edge(self) -> None:
        with unittest.mock.patch.object(watch_browser.sys, "platform", "win32"), \
             unittest.mock.patch.dict(
                 os.environ,
                 {"PROGRAMFILES": r"C:\PF", "LOCALAPPDATA": r"C:\LA"},
                 clear=False,
             ), unittest.mock.patch.object(
                 Path, "exists",
                 autospec=True,
                 side_effect=lambda p: str(p).replace("\\", "/").endswith(
                     "Microsoft/Edge/Application/msedge.exe"
                 ),
             ):
            found = watch_browser.find_browser()
        self.assertIsNotNone(found)
        self.assertIn("msedge.exe", found)

    def test_posix_uses_which(self) -> None:
        with unittest.mock.patch.object(watch_browser.sys, "platform", "linux"), \
             unittest.mock.patch.object(
                 watch_browser.shutil, "which",
                 side_effect=lambda name: "/usr/bin/chromium"
                 if name == "chromium" else None,
             ):
            self.assertEqual(watch_browser.find_browser(), "/usr/bin/chromium")

    def test_android_termux_reported_unsupported(self) -> None:
        with unittest.mock.patch.dict(
            os.environ, {"PREFIX": "/data/data/com.termux/files/usr"}, clear=False
        ):
            self.assertIn("Termux", watch_browser.watch_unsupported_reason() or "")

    def test_regular_linux_supported(self) -> None:
        with unittest.mock.patch.object(watch_browser.sys, "platform", "linux"), \
             unittest.mock.patch.dict(
                 os.environ,
                 {"PREFIX": "/usr", "TERMUX_VERSION": "", "ANDROID_ROOT": ""},
                 clear=False,
             ):
            self.assertIsNone(watch_browser.watch_unsupported_reason())


if __name__ == "__main__":
    unittest.main()
