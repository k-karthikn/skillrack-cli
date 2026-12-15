"""Browser discovery + platform guard for the optional watch mirror."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path


def is_android() -> bool:
    if sys.platform == "android":
        return True
    if os.environ.get("TERMUX_VERSION") or "com.termux" in os.environ.get("PREFIX", ""):
        return True
    return (
        os.environ.get("ANDROID_ROOT") == "/system"
        and Path("/system/build.prop").exists()
    )


def watch_unsupported_reason() -> str | None:
    if is_android():
        return (
            "watch browser mirror is not supported on Android/Termux; "
            "continuing without the headed browser"
        )
    return None


def _windows_candidates() -> list[Path]:
    roots = [
        os.environ.get("PROGRAMFILES"),
        os.environ.get("PROGRAMFILES(X86)"),
        os.environ.get("LOCALAPPDATA"),
    ]
    rels = [
        "Google/Chrome/Application/chrome.exe",
        "Microsoft/Edge/Application/msedge.exe",
        "Chromium/Application/chrome.exe",
        "BraveSoftware/Brave-Browser/Application/brave.exe",
    ]
    return [
        Path(root) / rel
        for root in roots if root
        for rel in rels
    ]


def _macos_candidates() -> list[Path]:
    home = Path.home()
    bases = [Path("/Applications"), home / "Applications"]
    apps = [
        "Google Chrome.app/Contents/MacOS/Google Chrome",
        "Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "Chromium.app/Contents/MacOS/Chromium",
        "Brave Browser.app/Contents/MacOS/Brave Browser",
    ]
    return [base / app for base in bases for app in apps]


def find_browser() -> str | None:
    """Return a system Chromium-family executable, if one is installed."""
    if sys.platform == "win32":
        candidates = _windows_candidates()
    elif sys.platform == "darwin":
        candidates = _macos_candidates()
    else:
        for name in (
            "chromium", "chromium-browser", "google-chrome",
            "google-chrome-stable", "microsoft-edge", "brave-browser",
        ):
            found = shutil.which(name)
            if found:
                return found
        return None
    for path in candidates:
        if path.exists():
            return str(path)
    return shutil.which("chrome") if sys.platform == "win32" else None
