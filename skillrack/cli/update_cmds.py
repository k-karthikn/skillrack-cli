"""`update` command: check/download/flip/rollback for binary installs."""

from __future__ import annotations

import argparse
import os
import sys

from .. import updater
from ..updater import UpdateError
from ..version import __version__
from .context import fail

_PIP_HINT = (
    "this looks like a pip/source install, not a standalone binary install;\n"
    "update with: uv tool upgrade skillrack   (or: pip install -U skillrack)"
)


def _managed_binary_install() -> bool:
    """True for frozen binaries and installer-managed (current-link) installs."""
    if getattr(sys, "frozen", False):
        return True
    root = updater.layout.install_root()
    return os.path.lexists(updater.layout.current_link(root))


def _manifest_url() -> str:
    return os.environ.get("SKILLRACK_UPDATE_MANIFEST_URL") or updater.DEFAULT_MANIFEST_URL


def cmd_update(args: argparse.Namespace) -> int:
    if not _managed_binary_install():
        if args.rollback:
            return fail("rollback is only available for standalone binary installs")
        if not args.check:
            print(_PIP_HINT)
            return 0
    try:
        if args.rollback:
            result = updater.rollback()
            print(f"rolled back: {result.from_version} -> {result.to_version}")
            print("restart the command to use the rolled-back version")
            return 0
        if args.check:
            manifest, artifact, newer = updater.check(
                manifest_url=_manifest_url(), current_version=__version__
            )
            if newer:
                print(f"skillrack-cli {__version__} -- update available: {manifest.version}")
                print("run `skillrack-cli update` to install it")
            else:
                print(f"skillrack-cli {__version__} is up to date (latest: {manifest.version})")
            if artifact is None:
                print("note: no binary artifact for this platform in the latest release")
            if not _managed_binary_install():
                print(_PIP_HINT)
            return 0
        result = updater.update(manifest_url=_manifest_url(), current_version=__version__)
    except UpdateError as exc:
        return fail(f"update failed: {exc}")
    if result.status == "up-to-date":
        print(f"skillrack-cli {__version__} is up to date")
    else:
        print(f"updated: {result.from_version} -> {result.to_version}")
        print("previous version kept (`skillrack-cli update --rollback`)")
    return 0
