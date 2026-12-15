"""PyInstaller entry point for the standalone binary (console app)."""

import sys

from skillrack.cli import main

if __name__ == "__main__":
    sys.exit(main())
