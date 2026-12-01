#!/usr/bin/env python3
"""Build a clearer responsive version of the already approved lower portrait.

The subject is never regenerated; this only resamples and gently sharpens the
approved existing pixels. Do not modify the primary hero photograph.
"""
from pathlib import Path
from PIL import Image, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / "assets/fatima-lower-portrait-master-1025.webp"
desktop = ROOT / "assets/fatima-lower-portrait-sharp-1080.webp"
mobile = ROOT / "assets/fatima-lower-portrait-sharp-mobile-800.webp"
home = ROOT / "index.html"

original = Image.open(source).convert("RGB")
print(f"Approved source image size: {original.width}x{original.height}")
if original.width < 950 or original.height < 1300:
    raise SystemExit("Unexpected source portrait dimensions; refusing to alter the design.")

def save_clear_copy(path: Path, width: int):
    height = round(original.height * width / original.width)
    # Controlled, moderate edge enhancement; do not hallucinate facial detail.
    image = original.resize((width, height), Image.Resampling.LANCZOS)
    image = image.filter(ImageFilter.UnsharpMask(radius=0.85, percent=80, threshold=3))
    image.save(path, format="WEBP", quality=90, method=6)
    if path.stat().st_size < 15_000:
        raise SystemExit(f"Generated image suspiciously small: {path}")

save_clear_copy(desktop, 1080)
save_clear_copy(mobile, 800)

html = home.read_text(encoding="utf-8")
old = '<div class="about-photo-wrap"><img alt="Фатима Рустамова за рабочим столом" decoding="async" height="945" loading="lazy" src="assets/fatima-lower-portrait-nov-2026.webp" width="630"/>'
new = ('<div class="about-photo-wrap">'
       '<picture>'
       '<source media="(max-width: 700px)" srcset="assets/fatima-lower-portrait-sharp-mobile-800.webp" type="image/webp"/>'
       '<img alt="Фатима Рустамова за рабочим столом — ЮРИСТ РУСТАМОВА" decoding="async" '
       'height="1620" loading="lazy" src="assets/fatima-lower-portrait-sharp-1080.webp" width="1080"/>'
       '</picture>')
if old in html:
    html = html.replace(old, new, 1)
elif new not in html:
    raise SystemExit("Approved lower-portrait HTML has changed; refusing blind replacement.")

style = """
/* Responsive clarity for the approved lower portrait; keep the whole face and lettering. */
.about-photo-wrap picture { display:block; width:100%; }
.about-photo-wrap picture > img { display:block; width:100%; height:auto!important; aspect-ratio:auto!important; object-fit:contain!important; object-position:center center!important; filter:none!important; image-rendering:auto; }
@media (max-width:700px) {
  .about-photo-wrap { width:100%; max-width:min(420px,100%); box-shadow:10px 12px 0 #e8dfd2; }
  .about-photo-wrap picture > img { width:100%; height:auto!important; }
  .about-photo-label { display:none; }
  .portrait-border { inset:10px; }
}
"""
if "Responsive clarity for the approved lower portrait" not in html:
    pos = html.rfind("</style>")
    if pos < 0:
        raise SystemExit("No closing style tag in main page.")
    html = html[:pos] + style + html[pos:]
home.write_text(html, encoding="utf-8")
print("Responsive lower portrait generated:", desktop.stat().st_size, mobile.stat().st_size)
