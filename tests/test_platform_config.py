"""Platform config-dir + browser-discovery tests (no real devices)."""

from __future__ import annotations

import os
import tempfile
import unittest
import unittest.mock
from pathlib import Path

from skillrack import config


class PlatformConfigDirTests(unittest.TestCase):
    def setUp(self) -> None:
        self._env = dict(os.environ)
        for key in ("SKILLRACK_CONFIG_DIR", "XDG_CONFIG_HOME", "APPDATA"):
            os.environ.pop(key, None)

    def tearDown(self) -> None:
        os.environ.clear()
        os.environ.update(self._env)

    def test_env_override_wins(self) -> None:
        os.environ["SKILLRACK_CONFIG_DIR"] = "/tmp/custom-sr"
        os.environ["APPDATA"] = "/tmp/appdata"
        with unittest.mock.patch.object(config, "_platform", return_value="windows"):
            self.assertEqual(config.config_dir(), Path("/tmp/custom-sr"))

    def test_windows_uses_appdata(self) -> None:
        os.environ["APPDATA"] = "/tmp/AppData/Roaming"
        with unittest.mock.patch.object(config, "_platform", return_value="windows"):
            self.assertEqual(
                config.config_dir(), Path("/tmp/AppData/Roaming/skillrack")
            )

    def test_macos_uses_application_support(self) -> None:
        home = Path("/tmp/fake-home")
        with unittest.mock.patch.object(config, "_platform", return_value="macos"), \
             unittest.mock.patch.object(Path, "home", return_value=home):
            self.assertEqual(
                config.config_dir(),
                home / "Library" / "Application Support" / "skillrack",
            )

    def test_posix_respects_xdg_or_dot_config(self) -> None:
        with unittest.mock.patch.object(config, "_platform", return_value="posix"):
            os.environ["XDG_CONFIG_HOME"] = "/tmp/xdg"
            self.assertEqual(config.config_dir(), Path("/tmp/xdg/skillrack"))
            os.environ.pop("XDG_CONFIG_HOME")
            with unittest.mock.patch.object(Path, "home", return_value=Path("/home/u")):
                self.assertEqual(
                    config.config_dir(), Path("/home/u/.config/skillrack")
                )

    def test_private_write_roundtrips(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "nested" / "config.json"
            config.write_json_private(path, {"username": "roll"})
            self.assertEqual(config.read_json(path), {"username": "roll"})

    def test_read_json_warns_on_bad_json_and_non_object(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text("{not json", encoding="utf-8")
            with self.assertLogs(config.logger, level="WARNING") as logs:
                self.assertEqual(config.read_json(bad), {})
            self.assertIn("could not read", "\n".join(logs.output))
            arr = Path(tmp) / "array.json"
            arr.write_text("[1, 2]", encoding="utf-8")
            with self.assertLogs(config.logger, level="WARNING") as logs:
                self.assertEqual(config.read_json(arr), {})
            self.assertIn("non-object", "\n".join(logs.output))


if __name__ == "__main__":
    unittest.main()
