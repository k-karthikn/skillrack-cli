"""skillrack-cli -- library + CLI for skillrack.com."""

from .cli import main
from .site import Skillrack

__all__ = ["Skillrack", "main"]
