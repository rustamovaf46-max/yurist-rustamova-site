"""One reviewed editorial MAX post, never an approved contact destination."""
import re
import unittest

PAGE = "o-yuriste-fatima-rustamova.html"
URL = "https://max.ru/roskvartal/AaJk-1DFNXY"
LINK = f'<a href="{URL}" rel="noopener noreferrer">MAX — анонс РосКвартала</a>'
SCOPE = 'id="publikatsii-i-issledovaniya"'
CARD = '<article id="roskvartal-publication" aria-labelledby="roskvartal-title">'


def reviewed_editorial_max(page_path, source, href):
    if page_path != PAGE or href != URL or source.count(URL) != 1:
        return False
    section = re.search(r'<section ' + re.escape(SCOPE) + r'[^>]*>((?:(?!</section>).)*)</section>', source, re.S)
    if not section:
        return False
    card = re.search(re.escape(CARD) + r'((?:(?!</article>).)*)</article>', section[1], re.S)
    return bool(card and LINK in card[1])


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
