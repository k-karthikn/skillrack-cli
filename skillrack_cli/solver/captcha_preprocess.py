"""Captcha image preprocessing variants (Pillow) for OCR passes."""

from __future__ import annotations

import io
from pathlib import Path

from PIL import Image, ImageOps


def preprocess_variants(png_bytes: bytes, workdir: Path) -> list[Path]:
    """Return image variants to OCR (original, upscaled, cropped/binarized)."""
    out: list[Path] = []
    original = workdir / "captcha.png"
    original.write_bytes(png_bytes)
    out.append(original)
    try:
        img = Image.open(io.BytesIO(png_bytes))
        img.load()
    except Exception:
        return out

    gray = ImageOps.grayscale(img)
    big = gray.resize((gray.width * 4, gray.height * 4), Image.Resampling.LANCZOS)
    big_path = workdir / "big.png"
    big.save(big_path)
    out.append(big_path)

    # The expression sits near the bottom; the user id is top noise.
    w, h = gray.size
    crop = gray.crop((0, int(h * 0.45), w, h))
    crop_big = crop.resize((crop.width * 4, crop.height * 4), Image.Resampling.LANCZOS)
    for name, source in (("crop.png", crop_big), ("crop_inv.png", ImageOps.invert(crop_big))):
        boosted = ImageOps.autocontrast(source, cutoff=1)
        bw = boosted.point(lambda p: 255 if p > 160 else 0)
        path = workdir / name
        bw.save(path)
        out.append(path)

    # Full-image binarized variants help when the crop is too tight.
    for name, source in (("big_bw.png", big), ("big_inv.png", ImageOps.invert(big))):
        boosted = ImageOps.autocontrast(source, cutoff=1)
        bw = boosted.point(lambda p: 255 if p > 160 else 0)
        path = workdir / name
        bw.save(path)
        out.append(path)
    return out
