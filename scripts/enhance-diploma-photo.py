#!/usr/bin/env python3
"""Conservative, non-generative enhancement of the original award photograph.

Never modify the text, signatures, seals or layout: the source remains preserved.
The output is a new, high-density derivative for the site's diploma page.
"""
from pathlib import Path
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/pro-bono-300-award-photo.jpg"
TARGET = ROOT / "assets/pro-bono-300-award-enhanced.webp"
assert SOURCE.is_file(), f"Missing original photograph: {SOURCE}"
with Image.open(SOURCE) as original:
    image = ImageOps.exif_transpose(original).convert("RGB")
    w, h = image.size
    if w < 500 or h < 650:
        raise SystemExit(f"Source resolution {w}x{h} is too small to sharpen responsibly")
    # Mild whole-frame optical corrections; no replacement, segmentation or generative content.
    image = ImageEnhance.Contrast(image).enhance(1.05)
    image = ImageEnhance.Color(image).enhance(1.02)
    image = image.filter(ImageFilter.UnsharpMask(radius=1.1, percent=125, threshold=3))
    image = image.resize((2 * w, 2 * h), Image.Resampling.LANCZOS)
    image.save(TARGET, "WEBP", quality=92, method=6)
    with Image.open(TARGET) as saved:
        assert saved.size == (2 * w, 2 * h)
    print(f"Photo prepared: {w}x{h} source -> {2*w}x{2*h} derivative ({TARGET.name})")

old = "pro-bono-300-award-photo.jpg"
new = "pro-bono-300-award-enhanced.webp"
paths = [
    ROOT / "index.html",
    ROOT / "o-yuriste-fatima-rustamova.html",
    ROOT / "diplom-pro-bono-300-pravovaya-opora-2026.html",
    *(ROOT / lang / "diplom-pro-bono-300-pravovaya-opora-2026.html" for lang in ("en", "zh", "ar")),
]
changed = []
for path in paths:
    if not path.exists():
        raise SystemExit(f"Expected diploma language page missing: {path.relative_to(ROOT)}")
    text = path.read_text(encoding="utf-8")
    if old not in text:
        continue
    updated = text.replace(old, new)
    if path.name == "diplom-pro-bono-300-pravovaya-opora-2026.html" and path.parent == ROOT:
        updated = updated.replace(
            "Отретушированная фотография диплома:",
            "Фотография диплома с улучшенной читаемостью:",
        )
    path.write_text(updated, encoding="utf-8")
    changed.append(str(path.relative_to(ROOT)))
assert len(changed) >= 4, f"Not all diploma translations referenced original photo: {changed}"
print("Updated asset references:", ", ".join(changed))
