"""skillrack-cli -- library + CLI for skillrack.com."""

from .cli import main
from .site import Skillrack
from .version import __version__

__all__ = ["Skillrack", "__version__", "main"]
