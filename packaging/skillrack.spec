# PyInstaller spec: onedir console binary, core deps only.
# Build on the target OS/arch (PyInstaller is not a cross-compiler), e.g.:
#   uv run --with pyinstaller python -m PyInstaller --noconfirm --clean packaging/skillrack.spec
# Output: dist/skillrack-cli/ (exe + _internal/). Playwright/Pillow are
# excluded even if present: --watch and captcha OCR stay pip-only extras;
# both already degrade gracefully when their deps are missing.

import os
import sys

from PyInstaller.utils.hooks import collect_all, collect_submodules, copy_metadata

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))

datas = []
binaries = []
hiddenimports = []

# keyring discovers backends via entry-points metadata at runtime
# (SecretService/Keychain/Credential Locker/...), so ship its metadata
# and every backend submodule for the host platform.
for package in ("keyring",):
    pkg_datas, pkg_binaries, pkg_hidden = collect_all(package)
    datas += pkg_datas
    binaries += pkg_binaries
    hiddenimports += pkg_hidden
    try:
        datas += copy_metadata(package)
    except Exception:  # metadata missing in build env: hooks still apply
        pass
hiddenimports += collect_submodules("keyring.backends")
hiddenimports += collect_submodules("prompt_toolkit")
try:
    datas += copy_metadata("skillrack")
except Exception:
    pass

excludes = [
    "playwright",  # --watch extra (pip only)
    "PIL",  # ocr extra (pip only; needs external tesseract anyway)
    "tkinter",
    "idlelib",
    "turtle",
    "test",
    "unittest",
    "lib2to3",
]

a = Analysis(
    [os.path.join(ROOT, "packaging", "entry.py")],
    pathex=[ROOT],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=excludes,
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="skillrack-cli",
    console=True,
    strip=(sys.platform != "win32"),
    upx=False,
    disable_windowed_traceback=False,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=(sys.platform != "win32"),
    upx=False,
    name="skillrack-cli",
)
