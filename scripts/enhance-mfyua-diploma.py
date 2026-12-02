#!/usr/bin/env python3
"""Conservative preview of the MFYUA university diploma, not the award.
Do not reconstruct text, seals, signatures or parts hidden by UI.
Original photograph remains available without alteration.
"""
from pathlib import Path
from PIL import Image, ImageOps, ImageFilter
ROOT = Path(__file__).resolve().parents[1]
src = ROOT / "assets/diplom-mfyua-2013.webp"
dst = ROOT / "assets/diplom-mfyua-2013-preview.webp"
profile = ROOT / "o-yuriste-fatima-rustamova.html"
with Image.open(src) as original:
    img = ImageOps.exif_transpose(original).convert("RGB")
    if img.size != (681, 482):
        raise SystemExit("Source differs from inspected screenshot; manual review required.")
    # Only the top 34 px margin containing the gallery navigation is trimmed.
    # The lower overlay intersects the document: retain it rather than invent pixels.
    img = img.crop((0, 34, 681, 482))
    img = img.resize((1362, 896), Image.Resampling.LANCZOS)
    img = img.filter(ImageFilter.UnsharpMask(radius=1.1, percent=90, threshold=5))
    img.save(dst, format="WEBP", quality=94, method=6)
with Image.open(dst) as check:
    assert check.size == (1362, 896)
html = profile.read_text(encoding="utf-8")
old = '<img src="/assets/diplom-mfyua-2013.webp" width="681" height="482"'
new = '<img src="/assets/diplom-mfyua-2013-preview.webp" width="1362" height="896"'
if old not in html and new not in html:
    raise SystemExit("Diploma gallery markup changed; inspect it before replacement.")
html = html.replace(old, new)
old_caption = '<a href="/assets/diplom-mfyua-2013.webp" target="_blank" rel="noopener noreferrer">Открыть документ</a>'
new_caption = '<a href="/assets/diplom-mfyua-2013-preview.webp" target="_blank" rel="noopener noreferrer">Увеличить изображение</a> · <a href="/assets/diplom-mfyua-2013.webp" target="_blank" rel="noopener noreferrer">Исходная фотография</a>'
if old_caption in html:
    html = html.replace(old_caption, new_caption)
html = html.replace('href="/assets/diplom-mfyua-2013.webp" target="_blank" rel="noopener noreferrer" aria-label="Открыть фотографию диплома МФЮА 2013 года в полном размере"', 'href="/assets/diplom-mfyua-2013-preview.webp" target="_blank" rel="noopener noreferrer" aria-label="Открыть фотографию диплома МФЮА 2013 года в полном размере"')
profile.write_text(html, encoding="utf-8")
print("University diploma preview prepared; original preserved. A clean original is still required to remove obscuring lower overlay.")
