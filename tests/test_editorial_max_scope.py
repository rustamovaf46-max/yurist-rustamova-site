import unittest

from scripts.editorial_max import (CARD, LINK, PAGE, SCOPE, URL, owner_max_count, reviewed_editorial_max, approved_catalogue_section, CATALOGUE_REVIEWED_LINKS, CATALOGUE_POST_2027_01_02)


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

    def test_exact_two_posts_and_channel_are_editorial_only_in_reviewed_catalogue(self):
        owner = "https://max.ru/u/owner"
        for path in ("publikatsii-i-nauchnye-raboty.html", "en/publikatsii-i-nauchnye-raboty.html", "zh/publikatsii-i-nauchnye-raboty.html", "ar/publikatsii-i-nauchnye-raboty.html"):
            section = approved_catalogue_section(path)
            page = '<section id="professional">' + section + '</section>'
            for href in CATALOGUE_REVIEWED_LINKS:
                self.assertTrue(reviewed_editorial_max(path, page, href))
                self.assertFalse(reviewed_editorial_max("index.html", page, href))
                self.assertFalse(reviewed_editorial_max(path, page + '<a href="' + href + '">duplicate</a>', href))
            self.assertEqual(owner_max_count(path, page, [owner, *CATALOGUE_REVIEWED_LINKS], owner), 1)
            self.assertFalse(reviewed_editorial_max(path, page, CATALOGUE_POST_2027_01_02 + "?x=1"))
            self.assertFalse(reviewed_editorial_max(path, page.replace("2027-01-02", "2027-01-03"), CATALOGUE_POST_2027_01_02))
