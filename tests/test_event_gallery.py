import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PHOTOS = re.compile(r'<img src="(/assets/pro-bono-300-ceremony-[^"]+\.webp)" width="1024" height="1536" loading="lazy" decoding="async" alt="([^"]+)">')
SLUG = "diplom-pro-bono-300-pravovaya-opora-2026.html"


class EventGalleryTest(unittest.TestCase):
    def test_four_distinct_first_party_photos_in_each_language(self):
        artwork = None
        for language in ("", "en", "zh", "ar"):
            with self.subTest(language=language or "ru"):
                html = (ROOT / language / SLUG).read_text(encoding="utf-8")
                refs = [src for src, _ in PHOTOS.findall(html)]
                self.assertEqual(len(refs), 4)
                self.assertEqual(len(set(refs)), 4)
                self.assertEqual(html.count('<h2 id="ceremony-title">'), 1)
                if artwork is None:
                    artwork = refs
                self.assertEqual(artwork, refs)
                for src in refs:
                    photo = (ROOT / src.lstrip("/")).read_bytes()
                    self.assertEqual(photo[:4], b"RIFF")
                    self.assertEqual(photo[8:12], b"WEBP")
