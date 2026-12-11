import unittest

from scripts.editorial_max import CARD, LINK, PAGE, SCOPE, URL, owner_max_count, reviewed_editorial_max


class EditorialMaxScopeTests(unittest.TestCase):
    def test_exact_published_link_only_inside_author_editorial_card(self):
        def area(card, trailing=""):
            return f'<section {SCOPE}>{CARD}{card}</article></section>{trailing}'

        self.assertTrue(reviewed_editorial_max(PAGE, area(LINK), URL))
        self.assertFalse(reviewed_editorial_max("index.html", area(LINK), URL))
        self.assertFalse(reviewed_editorial_max(PAGE, area("") + LINK, URL))
        self.assertFalse(reviewed_editorial_max(PAGE, CARD + LINK + "</article>", URL))
        self.assertFalse(reviewed_editorial_max(PAGE, area(LINK, LINK), URL))
        self.assertFalse(reviewed_editorial_max(PAGE, area(LINK.replace(URL, URL + "?ref=test")), URL + "?ref=test"))
        unrelated = "https://max.ru/arbitrary/destination"
        self.assertFalse(reviewed_editorial_max(PAGE, area(LINK.replace(URL, unrelated)), unrelated))
        self.assertFalse(reviewed_editorial_max(PAGE, area(LINK.replace("MAX — анонс РосКвартала", "Написать в MAX")), URL))


    def test_owner_count_keeps_editorial_and_contact_distinct(self):
        owner = "https://max.ru/u/owner"
        page = f"<section {SCOPE}>{CARD}{LINK}</article></section>"
        self.assertEqual(owner_max_count(PAGE, page, [owner, owner, owner, URL, "/article"], owner), 3)
        self.assertEqual(owner_max_count(PAGE, page, [URL], owner), 0)
        self.assertEqual(owner_max_count(PAGE, page, [owner, URL], owner), 1)
        for path, source, href in [
            ("index.html", page, URL),
            (PAGE, page.replace(CARD, "<article>"), URL),
            (PAGE, page + LINK, URL),
            (PAGE, page, "https://www.max.ru/u/other"),
            (PAGE, page, URL + "?ref=test"),
        ]:
            with self.subTest(path=path, href=href), self.assertRaises(ValueError):
                owner_max_count(path, source, [owner, href], owner)
