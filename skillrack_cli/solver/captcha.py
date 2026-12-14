"""Arithmetic captcha OCR assist (Pillow preprocess + tesseract).

SkillRack renders the captcha inline as a base64 PNG containing a simple
arithmetic expression such as ``70+10=`` plus the user's id as noise.
We preprocess with Pillow (crop the noise band, grayscale, threshold,
4x upscale), run several tesseract passes, then accept an answer only by
consensus. On ambiguity or disagreement we return ``None`` so the caller
can fall back to a human (``--captcha-out`` + prompt / ``--captcha``)
instead of guessing wrong.
"""

from __future__ import annotations

import io
import re
import shutil
import subprocess
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image, ImageOps

# Keep the canonical answer shape strict: only real arithmetic forms.
EXPR_RE = re.compile(r"(?<!\d)(\d{1,4})\s*([+\-*xX/])\s*(\d{1,4})\s*=(?!\d)")
_WHITELIST = "0123456789+-xX*/= "
_NORMALIZE = str.maketrans({"l": "1", "I": "1", "|": "1", "O": "0", "o": "0", "S": "5"})
# Grayscale/full-image variants preserve glyphs; cropped/inverted/binarized
# ones are corruption-prone (a 5 was observed read as 9). Give the former
# double weight so a processed variant cannot tie out a correct clean read.
_CLEAN_VARIANTS = frozenset({"captcha.png", "big.png", "big_bw.png"})


def _normalize_ocr_text(text: str) -> str:
    text = text.translate(_NORMALIZE).replace("×", "x")
    # Collapse spaced digits only on expression-like lines, never on the
    # user-id noise line (else "113224041083\n55+1=" becomes 11322404108355+1).
    lines = []
    for line in text.splitlines():
        if "=" in line or re.search(r"\d\s*[+\-*xX/]\s*\d", line):
            line = re.sub(r"(?<=\d)\s+(?=\d)", "", line)
        lines.append(line)
    return "\n".join(lines)


def parse_expression(text: str) -> int | None:
    """Parse the last arithmetic expression found in OCR text."""
    text = _normalize_ocr_text(text)
    matches = EXPR_RE.findall(text)
    if not matches:
        return None
    a, op, b = matches[-1]  # last line is the real challenge
    a_i, b_i = int(a), int(b)
    if op == "+":
        return a_i + b_i
    if op == "-":
        return a_i - b_i
    if op in "*xX":
        return a_i * b_i
    if op == "/":
        return a_i // b_i if b_i else None
    return None


def _run(cmd: list[str]) -> str:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, check=False)
    except (OSError, subprocess.SubprocessError):
        return ""
    return out.stdout or ""


def _ocr_file(path: Path, *, psm: int = 6, whitelist: bool = False) -> str:
    cmd = ["tesseract", str(path), "stdout", "--psm", str(psm)]
    if whitelist:
        cmd += ["-c", f"tessedit_char_whitelist={_WHITELIST}"]
    return _run(cmd)


def _preprocess_variants(png_bytes: bytes, workdir: Path) -> list[Path]:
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


def _candidate_answers(png_bytes: bytes) -> list[tuple[int, str]]:
    """(answer, '<variant>:psm<N>:<wl|raw>') candidates from OCR passes."""
    candidates: list[tuple[int, str]] = []
    with tempfile.TemporaryDirectory(prefix="skillrack-cap-") as tmp:
        workdir = Path(tmp)
        for image in _preprocess_variants(png_bytes, workdir):
            variant = image.name
            # Native image gets a raw and a whitelisted pass; preprocessed
            # variants use the whitelist only (their noise is already cut).
            passes = ((6, False), (6, True)) if variant == "captcha.png" else ((6, True), (7, True))
            for psm, whitelist in passes:
                text = _ocr_file(image, psm=psm, whitelist=whitelist)
                answer = parse_expression(text)
                if answer is not None:
                    candidates.append(
                        (answer, f"{variant}:psm{psm}:{'wl' if whitelist else 'raw'}")
                    )
    return candidates


def _decide(candidates: list[tuple[int, str]]) -> int | None:
    """Pick an answer by weighted variant-level consensus.

    One vote per preprocessed image, not per tesseract pass: two PSMs on the
    same image must not outvote a second image. Clean full-image variants
    count double; cropped/inverted variants are corroborating only. Accept
    only a clear winner, else ``None`` -- a wrong answer is worse than a
    manual fallback.
    """
    if not candidates:
        return None
    per_variant: dict[str, Counter[int]] = defaultdict(Counter)
    for answer, source in candidates:
        per_variant[source.split(":", 1)[0]][answer] += 1

    votes: Counter[int] = Counter()
    for variant, counter in per_variant.items():
        answer, _ = counter.most_common(1)[0]
        votes[answer] += 2 if variant in _CLEAN_VARIANTS else 1

    ranked = votes.most_common()
    best, best_score = ranked[0]
    second_score = ranked[1][1] if len(ranked) > 1 else 0
    if best_score > second_score:
        # With a competing answer, require two clean variants (score 4).
        # Unopposed, two agreeing variants (score 2) are enough.
        if best_score >= (4 if second_score else 2):
            return best
        # One processed variant only: accept if both its passes agree.
        if best_score == 1 and len(per_variant) == 1:
            counter = next(iter(per_variant.values()))
            if counter[best] >= 2 and sum(counter.values()) == counter[best]:
                return best
    return None


def solve_captcha_png(png_bytes: bytes) -> int | None:
    """OCR a captcha PNG; return the arithmetic answer or None.

    Never guesses on conflicting candidates. ``None`` triggers the existing
    manual fallback (``--captcha-out`` / prompt / ``--captcha``).
    """
    if not png_bytes or shutil.which("tesseract") is None:
        return None
    return _decide(_candidate_answers(png_bytes))
