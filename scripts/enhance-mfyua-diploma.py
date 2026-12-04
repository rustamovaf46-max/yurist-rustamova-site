#!/usr/bin/env python3
"""Regenerate the thumbnail only from the visually checked, redacted public copy."""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
src = ROOT / "assets/diplom-mfyua-2013.webp"
dst = ROOT / "assets/diplom-mfyua-2013-preview.webp"
with Image.open(src) as source:
    image = source.convert("RGB")
if image.size != (1800, 1249):
    raise SystemExit("Public diploma source changed; visual privacy review required.")
for x, y in ((1340, 505), (430, 1128)):
    if max(image.getpixel((x, y))) > 65:
        raise SystemExit("Expected public-copy redaction missing; refusing thumbnail generation.")
image.thumbnail((1370, 1000), Image.Resampling.LANCZOS)
assert image.size == (1370, 951)
image.save(dst, format="WEBP", quality=92, method=6)
