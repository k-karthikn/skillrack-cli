"""Offline tests: parsing + safe update/rollback flow."""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from skillrack import __version__
from skillrack.updater import UpdateError, layout, rollback, update
from skillrack.updater.archive import ArchiveError, extract_archive
from skillrack.updater.manifest import (
    ManifestError,
    is_newer,
    parse_manifest,
    platform_key,
)

KEY = "linux-x86_64"


def tar_bytes(version: str, evil: bool = False) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        if evil:
            info = tarfile.TarInfo("../evil.txt")
            data = b"evil"
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))
            return buf.getvalue()
        script = f'#!/bin/sh\necho "skillrack-cli {version}"\n'.encode()
        info = tarfile.TarInfo(layout.EXE_NAME)
        info.size = len(script)
        info.mode = 0o755
        tf.addfile(info, io.BytesIO(script))
    return buf.getvalue()


def manifest_bytes(version: str, blob: bytes) -> bytes:
    entry = {
        "file": f"skillrack-cli-{KEY}-v{version}.tar.gz",
        "sha256": hashlib.sha256(blob).hexdigest(),
        "size": len(blob),
    }
    return json.dumps({"version": version, "artifacts": {KEY: entry}}).encode()


class TestParsing(unittest.TestCase):
    def test_platform_keys(self) -> None:
        cases = {
            ("linux", "x86_64"): "linux-x86_64",
            ("linux", "aarch64"): "linux-arm64",
            ("darwin", "arm64"): "macos-arm64",
            ("darwin", "x86_64"): "macos-x86_64",
            ("win32", "AMD64"): "windows-x64",
            ("win32", "ARM64"): "windows-arm64",
        }
        for (system, machine), expected in cases.items():
            with self.subTest(system=system, machine=machine):
                self.assertEqual(platform_key(system, machine), expected)

    def test_is_newer(self) -> None:
        self.assertTrue(is_newer("v1.10.0", "1.9.9"))
        self.assertFalse(is_newer("1.2.0", "v1.2"))
        self.assertFalse(is_newer("0.1.0", "0.1.0"))
        with self.assertRaises(ManifestError):
            is_newer("soon", "1.0.0")

    def test_manifest_validation(self) -> None:
        good = parse_manifest(json.loads(manifest_bytes("1.0.0", b"x")))
        self.assertEqual(good.artifacts[KEY].size, 1)
        bad = {"version": "1.0.0", "artifacts": {KEY: {"file": "../evil", "sha256": "0" * 64}}}
        with self.assertRaises(ManifestError):
            parse_manifest(bad)

    def test_manifest_rejects_unsafe_version(self) -> None:
        for version in ("../../evil", "1.0.0/../../x", "..", "v1.0.0/.."):
            with self.subTest(version=version):
                bad = {"version": version, "artifacts": {KEY: {
                    "file": "skillrack-cli.tar.gz", "sha256": "0" * 64}}}
                with self.assertRaises(ManifestError):
                    parse_manifest(bad)

    def test_layout_version_dir_rejects_unsafe_version(self) -> None:
        root = Path(tempfile.mkdtemp())
        for version in ("../../evil", "..", "1.0.0/x"):
            with self.subTest(version=version), self.assertRaises(
                layout.LayoutError
            ):
                layout.version_dir(version, root)

    def test_version_not_unknown(self) -> None:
        self.assertNotEqual(__version__, "0.0.0+unknown")


class TestUpdateFlow(unittest.TestCase):
    def _root_with(self, version: str) -> Path:
        root = Path(tempfile.mkdtemp())
        layout.ensure_layout(root)
        exe = layout.version_dir(version, root) / layout.EXE_NAME
        exe.parent.mkdir(parents=True)
        exe.write_text("#!/bin/sh\necho old\n")
        layout.set_current(version, root)
        return root

    def _fakes(self, version: str, blob: bytes):
        manifest = manifest_bytes(version, blob)

        def get_bytes(url: str) -> bytes:
            self.assertTrue(url.endswith("manifest.json"))
            return manifest

        def download(url: str, dest: Path) -> None:
            dest.write_bytes(blob)

        return get_bytes, download

    def test_evil_tar_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "a.tar.gz"
            archive.write_bytes(tar_bytes("9.9.9", evil=True))
            with self.assertRaises(ArchiveError):
                extract_archive(archive, Path(tmp) / "stage")
            self.assertFalse((Path(tmp) / "evil.txt").exists())

    @unittest.skipIf(os.name == "nt", "fake exe is a POSIX shell script")
    def test_update_flips_current_and_keeps_previous(self) -> None:
        root = self._root_with("0.1.0")
        get_bytes, download = self._fakes("0.2.0", tar_bytes("0.2.0"))
        result = update(root=root, current_version="0.1.0", key=KEY,
                        get_bytes=get_bytes, download=download)
        self.assertEqual((result.status, result.to_version), ("updated", "0.2.0"))
        self.assertEqual(layout.current_version(root), "0.2.0")
        self.assertEqual(layout.previous_version(root), "0.1.0")
        self.assertTrue((layout.version_dir("0.2.0", root) / layout.EXE_NAME).is_file())
        self.assertFalse((root / "update.lock").exists())

        rolled = rollback(root=root)
        self.assertEqual((rolled.status, rolled.to_version), ("rolled-back", "0.1.0"))
        self.assertEqual(layout.current_version(root), "0.1.0")

    @unittest.skipIf(os.name == "nt", "fake exe is a POSIX shell script")
    def test_sha_mismatch_changes_nothing(self) -> None:
        root = self._root_with("0.1.0")
        get_bytes, _ = self._fakes("0.2.0", tar_bytes("0.2.0"))

        def corrupt(url: str, dest: Path) -> None:
            dest.write_bytes(tar_bytes("0.2.0") + b"tamper")

        with self.assertRaises(UpdateError):
            update(root=root, current_version="0.1.0", key=KEY,
                   get_bytes=get_bytes, download=corrupt)
        self.assertEqual(layout.current_version(root), "0.1.0")
        self.assertEqual(layout.list_versions(root), ["0.1.0"])

    def test_update_cmd_pip_hint_when_unmanaged(self) -> None:
        from skillrack.cli import main

        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(
            os.environ, {"SKILLRACK_INSTALL_DIR": tmp}
        ):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(["update"]), 0)
        self.assertIn("pip install -U skillrack", out.getvalue())

    def test_up_to_date_downloads_nothing(self) -> None:
        root = self._root_with("0.2.0")
        get_bytes, _ = self._fakes("0.2.0", tar_bytes("0.2.0"))

        def forbidden(url: str, dest: Path) -> None:
            raise AssertionError("download must not be called")

        result = update(root=root, current_version="0.2.0", key=KEY,
                        get_bytes=get_bytes, download=forbidden)
        self.assertEqual(result.status, "up-to-date")

    def test_download_error_becomes_update_error(self) -> None:
        root = self._root_with("0.1.0")
        get_bytes, _ = self._fakes("0.2.0", tar_bytes("0.2.0"))

        def boom(url: str, dest: Path) -> None:
            raise OSError("network down")

        with self.assertRaises(UpdateError):
            update(root=root, current_version="0.1.0", key=KEY,
                   get_bytes=get_bytes, download=boom)
        self.assertEqual(layout.current_version(root), "0.1.0")
        self.assertEqual(layout.list_versions(root), ["0.1.0"])
        self.assertFalse((root / "update.lock").exists())

    def test_http_download_checks_status_before_creating_dest(self) -> None:
        import httpx

        from skillrack.updater.fetch import http_download

        class _Response:
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def raise_for_status(self):
                raise httpx.HTTPStatusError(
                    "404", request=httpx.Request("GET", "https://example/x"),
                    response=httpx.Response(404),
                )

        class _Client:
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def stream(self, method, url):
                return _Response()

        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(
            httpx, "Client", return_value=_Client()
        ), self.assertRaises(httpx.HTTPStatusError):
            dest = Path(tmp) / "artifact.bin"
            http_download("https://example/x", dest)
            self.assertFalse(dest.exists())

    def test_unsupported_platform_becomes_update_error(self) -> None:
        from skillrack.updater import apply as updater_apply

        with mock.patch.object(
            updater_apply, "platform_key",
            side_effect=ManifestError("unsupported platform"),
        ), tempfile.TemporaryDirectory() as tmp, self.assertRaises(UpdateError):
            update(root=Path(tmp), current_version="1.0.0", key=None,
                   get_bytes=lambda url: b"{}")


if __name__ == "__main__":
    unittest.main()
