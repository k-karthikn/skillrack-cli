#!/bin/sh
# Standalone binary installer for Linux/macOS.
# Detects platform/arch, downloads the matching release artifact, verifies
# its SHA-256 against the release SHA256SUMS, unpacks it into a versioned
# dir, and links ~/.local/bin/skillrack-cli through `current`.
# Re-running after an install acts as a manual update/rollback repoint.
# Overrides: SKILLRACK_RELEASE_BASE, SKILLRACK_INSTALL_DIR, SKILLRACK_BIN_DIR.
set -eu

BASE="${SKILLRACK_RELEASE_BASE:-https://github.com/k-karthikn/skillrack-cli/releases/latest/download}"
ROOT="${SKILLRACK_INSTALL_DIR:-${XDG_DATA_HOME:-$HOME/.local/share}/skillrack-cli}"
BIN_DIR="${SKILLRACK_BIN_DIR:-$HOME/.local/bin}"

fetch() { # fetch URL to stdout
  if command -v curl >/dev/null 2>&1; then curl -fsSL "$1";
  else wget -qO- "$1"; fi
}
download() { # download URL DEST
  if command -v curl >/dev/null 2>&1; then curl -fsSL -o "$2" "$1";
  else wget -qO "$2" "$1"; fi
}

OS=$(uname -s)
ARCH=$(uname -m)
case "$OS" in
  Linux) FAMILY=linux ;;
  Darwin) FAMILY=macos ;;
  *) echo "error: unsupported OS '$OS' (Windows: use install.ps1)" >&2; exit 1 ;;
esac
case "$ARCH" in
  x86_64|amd64) SUFFIX=x86_64 ;;
  arm64|aarch64) SUFFIX=arm64 ;;
  *) echo "error: unsupported architecture '$ARCH'" >&2; exit 1 ;;
esac
PLATFORM="$FAMILY-$SUFFIX"
if [ "$FAMILY" = macos ] && [ "$SUFFIX" = x86_64 ]; then PLATFORM=macos-x86_64; fi

VERSION=$(fetch "$BASE/version.txt" | tr -d ' \t\r\n')
[ -n "$VERSION" ] || { echo "error: could not read latest version" >&2; exit 1; }
FILE="skillrack-cli-$PLATFORM-v$VERSION.tar.gz"
EXPECTED=$(fetch "$BASE/SHA256SUMS" | awk -v f="$FILE" '$2==f {print $1; exit}')
[ -n "$EXPECTED" ] || { echo "error: no artifact $FILE in this release" >&2; exit 1; }

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
echo "downloading $FILE (v$VERSION)..."
download "$BASE/$FILE" "$TMP/$FILE"
if command -v sha256sum >/dev/null 2>&1; then ACTUAL=$(sha256sum "$TMP/$FILE" | awk '{print $1}');
else ACTUAL=$(shasum -a 256 "$TMP/$FILE" | awk '{print $1}'); fi
[ "$ACTUAL" = "$EXPECTED" ] || { echo "error: SHA-256 mismatch, refusing to install" >&2; exit 1; }

mkdir -p "$ROOT/versions" "$BIN_DIR"
VERSION_DIR="$ROOT/versions/$VERSION"
if [ ! -d "$VERSION_DIR" ]; then
  STAGING="$ROOT/versions/.staging.$$"
  mkdir -p "$STAGING"
  tar -tzf "$TMP/$FILE" > "$TMP/members" || {
    echo "error: could not list archive" >&2; exit 1;
  }
  awk '
    {
      name = $0
      if (name ~ /^\// || name ~ /^[A-Za-z]:/ || name ~ /(^|\/)\.\.(\/|$)/) {
        print "error: unsafe archive path: " name > "/dev/stderr"
        exit 1
      }
    }
  ' "$TMP/members" || exit 1
  tar -tvzf "$TMP/$FILE" > "$TMP/members.verbose" || {
    echo "error: could not inspect archive" >&2; exit 1;
  }
  awk '
    /^[^ -d]/ {
      print "error: unsafe archive member: " $0 > "/dev/stderr"
      exit 1
    }
  ' "$TMP/members.verbose" || exit 1
  tar -xzf "$TMP/$FILE" -C "$STAGING"
  [ -f "$STAGING/skillrack-cli" ] || { echo "error: artifact has no skillrack-cli at root" >&2; exit 1; }
  chmod +x "$STAGING/skillrack-cli"
  mv "$STAGING" "$VERSION_DIR"
else
  echo "version $VERSION already installed; repointing current"
fi

if [ -e "$ROOT/current" ] || [ -L "$ROOT/current" ]; then
  OLD=$(basename "$(readlink "$ROOT/current" 2>/dev/null || echo versions/$VERSION)")
  if [ "$OLD" != "$VERSION" ] && [ "$OLD" != "versions" ]; then
    printf '%s\n' "$OLD" > "$ROOT/previous.txt"
  fi
  rm -f "$ROOT/current"
fi
ln -s "versions/$VERSION" "$ROOT/current"
ln -sf "$ROOT/current/skillrack-cli" "$BIN_DIR/skillrack-cli"
chmod +x "$VERSION_DIR/skillrack-cli" 2>/dev/null || true

"$VERSION_DIR/skillrack-cli" --version || true
echo "installed skillrack-cli $VERSION -> $BIN_DIR/skillrack-cli"
case ":$PATH:" in
  *":$BIN_DIR:"*) echo "run: skillrack-cli status" ;;
  *) echo "note: $BIN_DIR is not on your PATH. Add it (new terminal afterwards), e.g.:"
     echo "  export PATH=\"$BIN_DIR:\$PATH\"   # in ~/.zprofile (macOS) or ~/.profile (Linux)" ;;
esac
