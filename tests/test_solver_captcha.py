"""Captcha OCR tests (tesseract mocked via the module's _run seam)."""

from __future__ import annotations

import io
import unittest
import unittest.mock
from pathlib import Path

try:
    from PIL import Image
except ImportError:  # optional extra (ocr); core install degrades to fallback
    Image = None

from skillrack_cli.solver import captcha

HAS_PIL = Image is not None

# A valid PNG is required: preprocessing uses Pillow, not ImageMagick.
if HAS_PIL:
    _BUF = io.BytesIO()
    Image.new("L", (16, 16), 255).save(_BUF, format="PNG")
    VALID_PNG = _BUF.getvalue()
else:  # pragma: no cover
    VALID_PNG = b""


def _run_by_variant(mapping: dict[str, str]):
    """Build a _run stub returning OCR text keyed by image filename."""

    def fake_run(cmd: list[str]) -> str:
        return mapping.get(Path(cmd[1]).name, "")

    return fake_run


class ParseExpressionTests(unittest.TestCase):
    def test_operators(self) -> None:
        self.assertEqual(captcha.parse_expression("70+10="), 80)
        self.assertEqual(captcha.parse_expression("x 9 - 4 ="), 5)
        self.assertEqual(captcha.parse_expression("6*7="), 42)
        self.assertEqual(captcha.parse_expression("8x3="), 24)
        self.assertEqual(captcha.parse_expression("8×3="), 24)
        self.assertEqual(captcha.parse_expression("20/4="), 5)

    def test_last_match_wins_over_noise_line(self) -> None:
        text = "123456789012@vec\n64+20="
        self.assertEqual(captcha.parse_expression(text), 84)

    def test_normalizes_common_glyph_confusions(self) -> None:
        self.assertEqual(captcha.parse_expression("3l+6="), 37)
        self.assertEqual(captcha.parse_expression("6l+1="), 62)
        self.assertEqual(captcha.parse_expression("2 4+ 2="), 26)
        self.assertEqual(captcha.parse_expression("1O+2="), 12)

    def test_strict_boundaries_avoid_false_match_in_id_line(self) -> None:
        # Without digit boundaries this becomes 12345678901255+1 -> 8356.
        self.assertIsNone(captcha.parse_expression("12345678901255+1="))
        # Missing operator must not be "repaired" by guesswork.
        self.assertIsNone(captcha.parse_expression("244 2="))

    def test_no_match(self) -> None:
        self.assertIsNone(captcha.parse_expression("1141="))
        self.assertIsNone(captcha.parse_expression(""))


class DecideTests(unittest.TestCase):
    def test_empty(self) -> None:
        self.assertIsNone(captcha._decide([]))

    def test_unanimous(self) -> None:
        votes = [(22, "captcha.png:psm6:wl"), (22, "big.png:psm6:wl"),
                 (22, "crop_inv.png:psm6:wl")]
        self.assertEqual(captcha._decide(votes), 22)

    def test_rejects_minority_wrong_read(self) -> None:
        # Live cap_7871 shape: orig misreads 27+410 (437), all other
        # variants agree on 27+10 (37). Never trust the first parse.
        votes = [(437, "captcha.png:psm6:raw"),
                 (437, "captcha.png:psm6:wl")]
        votes += [(37, f"{v}:psm{p}:wl")
                  for v in ("big.png", "crop.png", "crop_inv.png", "big_bw.png", "big_inv.png")
                  for p in (6, 7)]
        self.assertEqual(captcha._decide(votes), 37)

    def test_clean_variants_break_tie_over_processed(self) -> None:
        # Live cap_7874: clean variants read 55+1=56; cropped/inverted
        # variants render the identical glyph as 9 -> 95+1=96.
        votes = [(56, f"{v}:psm6:wl")
                 for v in ("captcha.png", "big.png", "big_bw.png")]
        votes += [(96, f"{v}:psm{p}:wl")
                  for v in ("crop.png", "crop_inv.png", "big_inv.png")
                  for p in (6, 7)]
        self.assertEqual(captcha._decide(votes), 56)

    def test_exact_tie_returns_none(self) -> None:
        # 2+1+1 = 4 for 56 vs 2+2 = 4 for 96 -> exact weighted tie.
        votes = [(56, "captcha.png:psm6:wl"), (56, "crop.png:psm6:wl"),
                 (56, "crop_inv.png:psm6:wl"), (96, "big.png:psm6:wl"),
                 (96, "big_bw.png:psm6:wl")]
        self.assertIsNone(captcha._decide(votes))

    def test_single_variant_needs_agreement(self) -> None:
        self.assertEqual(
            captcha._decide([(26, "crop_inv.png:psm6:wl"), (26, "crop_inv.png:psm7:wl")]),
            26,
        )
        self.assertIsNone(captcha._decide([(26, "crop_inv.png:psm6:wl")]))
        self.assertIsNone(
            captcha._decide([(26, "crop_inv.png:psm6:wl"), (96, "crop_inv.png:psm7:wl")])
        )


@unittest.skipUnless(HAS_PIL, "Pillow optional extra (ocr) not installed")
class SolvePngTests(unittest.TestCase):
    def test_empty_bytes(self) -> None:
        self.assertIsNone(captcha.solve_captcha_png(b""))

    def test_all_passes_agree(self) -> None:
        with unittest.mock.patch.object(captcha, "_run", return_value="21+1="):
            self.assertEqual(captcha.solve_captcha_png(VALID_PNG), 22)

    def test_upscale_fallback(self) -> None:
        # Native passes misread '+' as '1'; preprocessed variants read it.
        mapping = {"captcha.png": "1141="}
        for name in ("big.png", "crop.png", "crop_inv.png", "big_bw.png", "big_inv.png"):
            mapping[name] = "11+1="
        with unittest.mock.patch.object(captcha, "_run", side_effect=_run_by_variant(mapping)):
            self.assertEqual(captcha.solve_captcha_png(VALID_PNG), 12)

    def test_processed_variant_cannot_override_clean(self) -> None:
        mapping = {"captcha.png": "55+1=", "big.png": "55+1=", "big_bw.png": "55+1="}
        for name in ("crop.png", "crop_inv.png", "big_inv.png"):
            mapping[name] = "95+1="
        with unittest.mock.patch.object(captcha, "_run", side_effect=_run_by_variant(mapping)):
            self.assertEqual(captcha.solve_captcha_png(VALID_PNG), 56)

    def test_total_failure_returns_none(self) -> None:
        with unittest.mock.patch.object(captcha, "_run", return_value="garbage"):
            self.assertIsNone(captcha.solve_captcha_png(VALID_PNG))


if __name__ == "__main__":
    unittest.main()
