#!/bin/sh
# Standalone binary installer for Linux (macOS: pip install skillrack).
# Downloads the latest release zip (skillrack-cli-ubuntu-latest.zip),
# unpacks it into the install root, and links <bin>/skillrack-cli.
# Re-running after an install re-points the bin link.
# Overrides: SKILLRACK_RELEASE_BASE, SKILLRACK_INSTALL_DIR, SKILLRACK_BIN_DIR.
set -eu

BASE="${SKILLRACK_RELEASE_BASE:-https://github.com/k-karthikn/skillrack-cli/releases/latest/download}"
ROOT="${SKILLRACK_INSTALL_DIR:-${XDG_DATA_HOME:-$HOME/.local/share}/skillrack-cli}"
BIN_DIR="${SKILLRACK_BIN_DIR:-$HOME/.local/bin}"

die() { echo "error: $*" >&2; exit 1; }

OS=$(uname -s)
case "$OS" in
  Linux) ASSET=skillrack-cli-ubuntu-latest.zip ;;
  *) die "unsupported OS '$OS' (Windows: use install.ps1)" ;;
esac

fetch() { # fetch URL to stdout
  if command -v curl >/dev/null 2>&1; then curl -fsSL "$1";
  else wget -qO- "$1"; fi
}
download() { # download URL DEST
  if command -v curl >/dev/null 2>&1; then curl -fsSL -o "$2" "$1";
  else wget -qO "$2" "$1"; fi
}

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
echo "downloading $ASSET..."
download "$BASE/$ASSET" "$TMP/$ASSET"

mkdir -p "$ROOT"
if command -v unzip >/dev/null 2>&1; then
  unzip -q -o "$TMP/$ASSET" -d "$ROOT"
elif command -v python3 >/dev/null 2>&1; then
  python3 - "$TMP/$ASSET" "$ROOT" <<'PY'
import sys
import zipfile

with zipfile.ZipFile(sys.argv[1]) as archive:
    archive.extractall(sys.argv[2])
PY
else
  die "need unzip or python3 to unpack"
fi

BIN="$ROOT/skillrack-cli"
[ -f "$BIN" ] || die "artifact has no skillrack-cli at root"
"$BIN" --version >/dev/null || die "downloaded binary failed smoke test (--version)"
mkdir -p "$BIN_DIR"
ln -sf "$BIN" "$BIN_DIR/skillrack-cli"
echo "installed skillrack-cli -> $BIN"
echo "bin link: $BIN_DIR/skillrack-cli"
case ":$PATH:" in
  *":$BIN_DIR:"*) echo "run: skillrack-cli status" ;;
  *) echo "note: $BIN_DIR is not on your PATH. Add it (new terminal afterwards), e.g.:"
     echo "  export PATH=\"$BIN_DIR:\$PATH\"   # in ~/.zprofile (macOS) or ~/.profile (Linux)" ;;
esac
