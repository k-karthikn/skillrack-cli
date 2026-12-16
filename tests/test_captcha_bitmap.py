"""Fast bitmap captcha decoder tests (+ public facade integration)."""

from __future__ import annotations

import base64
import io
import sys
import unittest
import unittest.mock
from pathlib import Path

from skillrack.solver import captcha, captcha_bitmap

try:
    from PIL import Image
except ImportError:  # random-access path degrades cleanly without Pillow
    Image = None

HAS_PIL = Image is not None

# Two real native captchas (different account noise line), captured read-only.
REAL_A = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAV4AAAAyCAIAAACbCCTYAAAB/0lEQVR4Xu3cy27cMAwF0Pn/n06BGlU4fMhO"
    "2oWdnrOSLilPAoie3bxeAN/w8cfFPJZS9at5rNak5rGatpvOWm3zGKZS25Cq8DNNd73mKVnbmMfhmfJ"
    "N2J5dav8RpiSGsZrW7cFXeWBt25yFn2O65VO+TA0X82Mbw7YhbevDT5PacGjzr56d+j+C1FBDuKPp"
    "mk75MjVcyde6Deu27b+Y1IZDm7cfeqyXWG0/K7VN62MBNzXd0U0er3hyMW8nZOqJ6/r806Q2XAzbD6"
    "3hZrHP4dam+zrlS22oyWEalc06bjc9V5LThmU62P4B+0WSGuABpvs65UtqmPprHmfmsPLUthZJ2zYl"
    "++1S85XE0rGuSbtIphzuaLqvNd/MWG0+TPkyPXM6WPOaxHB6flVL6R+MQtdndbOteX0I3MVxU5fTP"
    "JXaMJZy2g1DCvfNr8vj2uYxrKW1jqY8SU9bySaPIfA8dYxrAvyP1le9L3wAAAAAAAAAAAAAAAAA"
    "AAAAAAAA4N/Z/Nhh+CXEptqKR66fAm6qHeMVttXW9U7gAepIp+S0YRMCT1VH+tuvhiiXgWepY5yS0"
    "4Yqvh0+3xbv3k8AN1OnNCVrm2b7EDujTQl4gDrDKTltaK2e+B6J3tuBm2mndIX76hQafniw9QVeJ"
    "3nKVzVHv+1PAQAAAAAAAAAAAAD8rV/H1bSEknO0ywAAAABJRU5ErkJggg=="
)
REAL_B = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAV4AAAAyCAIAAACbCCTYAAAB0UlEQVR4nO3d226EIBAAUG36/79sk+7GGJQB"
    "vFTZnvPUHQFpU1hE4wwDwMo4lEzT9C46jjXx5aHkaGt8eXR3+T/uZ1AAPlDyfx/Ek8j8cRmffsXxIL"
    "hZt9hI0PmkDzXnij/mugH/d2o4WHFzyNUM3Vz53On2TQGb8WKZ4FyzpICZhXt9DQ82TVPTsry1/CmW"
    "J02G+jiOwdQ5l3lVT+aRV9y6g7t8X9RucIUfjOFbxnYiGZBNOyzrDY5lm/MUMBdb/rB50tv/GvxbV"
    "00Ny0GyHl0188JdS4a4G8Hvte9cB1uAzqaGnKb1QnI9XxyKreWvVuzD7T2E++9QnLiXGd+hqNyGPO"
    "sOxfoOS24TMQmuP67jlhV08FzDu0L+cnqzSq78fCgXT/pQ/3xB8bK/2M6OeM33f/0DGvFODdCNynUK"
    "9MKX0mk8DQkAAAAAAAAAAAAAAAAAAAAAAAAAXP9G6dxLoivffexdyfCZTkmX4G3L8FHqM1bH49/UAA"
    "/36EzZQAc5L4PEtsdXAbkWpG+CztLhvvK+z8na4vyRxRFuCoAup4bNtI6b43lfmnmrBuhSvMsY56Fu"
    "OgQ8Qe3DCLmE1JXpqtdVgooAAAAAAAAAAAAAAMMRP9v1Ng4Av5UDAAAAAElFTkSuQmCC"
)


@unittest.skipUnless(HAS_PIL, "Pillow is not installed")
class BitmapDecodeTests(unittest.TestCase):
    def test_real_samples(self) -> None:
        self.assertEqual(captcha_bitmap.decode_expression(REAL_A), "10+5=")
        self.assertEqual(captcha_bitmap.solve_captcha_bitmap(REAL_A), 15)
        self.assertEqual(captcha_bitmap.decode_expression(REAL_B), "79+1=")
        self.assertEqual(captcha_bitmap.solve_captcha_bitmap(REAL_B), 80)

    def test_all_glyph_templates_present(self) -> None:
        self.assertEqual(set(captcha_bitmap.TEMPLATES.values()), set("0123456789+="))

    def test_synthetic_all_digits(self) -> None:
        def render(text: str) -> bytes:
            img = Image.new("RGB", (350, 50), (0, 0, 0))
            x = 11
            for char in text:
                rows = captcha_bitmap._GLYPHS[char].split("/")
                y0 = 39 - len(rows) + 1
                for dy, row in enumerate(rows):
                    for dx, cell in enumerate(row):
                        if cell == "#":
                            img.putpixel((x + dx, y0 + dy), (255, 255, 255))
                x += len(rows[0]) + 2
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            return buf.getvalue()

        raw = render("10234+56789=")
        self.assertEqual(captcha_bitmap.decode_expression(raw), "10234+56789=")
        self.assertEqual(captcha_bitmap.solve_captcha_bitmap(raw), 10234 + 56789)

    def test_noise_line_ignored(self) -> None:
        img = Image.open(io.BytesIO(REAL_A)).convert("RGB")
        for x in range(0, img.width, 17):
            img.putpixel((x, 2), (255, 255, 255))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        self.assertEqual(captcha_bitmap.solve_captcha_bitmap(buf.getvalue()), 15)

    def test_rejects_bad_inputs(self) -> None:
        self.assertIsNone(captcha_bitmap.solve_captcha_bitmap(b""))
        self.assertIsNone(captcha_bitmap.solve_captcha_bitmap(b"not a png"))
        blank = io.BytesIO()
        Image.new("L", (350, 50), 0).save(blank, format="PNG")
        self.assertIsNone(captcha_bitmap.solve_captcha_bitmap(blank.getvalue()))
        resized = io.BytesIO()
        Image.open(io.BytesIO(REAL_A)).convert("L").resize(
            (299, 63), Image.Resampling.BILINEAR
        ).save(resized, format="PNG")
        self.assertIsNone(captcha_bitmap.solve_captcha_bitmap(resized.getvalue()))

    def test_public_facade_delegates_to_bitmap(self) -> None:
        self.assertEqual(captcha.solve_captcha_png(REAL_A), 15)
        self.assertEqual(captcha.solve_captcha_png(REAL_B), 80)
        self.assertIsNone(captcha.solve_captcha_png(b""))
        blank = io.BytesIO()
        Image.new("L", (350, 50), 0).save(blank, format="PNG")
        self.assertIsNone(captcha.solve_captcha_png(blank.getvalue()))


class MissingPillowTests(unittest.TestCase):
    def test_missing_pillow_returns_none(self) -> None:
        with unittest.mock.patch.dict(sys.modules, {"PIL": None, "PIL.Image": None}):
            self.assertIsNone(captcha_bitmap.solve_captcha_bitmap(REAL_A))
            self.assertIsNone(captcha.solve_captcha_png(REAL_A))


if __name__ == "__main__":
    unittest.main()
