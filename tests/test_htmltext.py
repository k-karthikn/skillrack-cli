"""Text extraction helpers: entity handling."""

from __future__ import annotations

import unittest

from skillrack.htmltext import text_of
from skillrack.htmlutil import parse_html


class TextOfTests(unittest.TestCase):
    def test_entities_are_not_double_unescaped(self) -> None:
        root = parse_html("<p>a &amp;amp; b &amp; c</p>")
        self.assertEqual(text_of(root), "a &amp; b & c")


if __name__ == "__main__":
    unittest.main()
