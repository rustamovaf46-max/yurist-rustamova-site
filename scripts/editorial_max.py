"""One reviewed editorial MAX post, never an approved contact destination."""
import re
from urllib.parse import urlparse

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


def max_destination(href):
    return urlparse(href).hostname in ("max.ru", "www.max.ru")


def owner_max_count(page_path, source, hrefs, owner_href):
    """Count only owner links; reject non-owner MAX except the reviewed editorial anchor."""
    owner_count = 0
    for href in hrefs:
        if not max_destination(href):
            continue
        if href == owner_href:
            owner_count += 1
        elif not reviewed_editorial_max(page_path, source, href):
            raise ValueError(f"{page_path}: unapproved MAX destination: {href}")
    return owner_count
