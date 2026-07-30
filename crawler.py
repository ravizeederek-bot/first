import time
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

USER_AGENT = "SEO-QA-Bot/1.0 (internal content QA tool)"
REQUEST_TIMEOUT = 10
CRAWL_DELAY_SECONDS = 0.5
MAX_TEXT_PER_PAGE = 4000


def _strip_www(host):
    return host[4:] if host.startswith("www.") else host


def _normalize_url(url):
    parsed = urlparse(url)
    return parsed._replace(fragment="").geturl()


def _extract_text_and_title(html):
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.string.strip() if soup.title and soup.title.string else ""

    for tag in soup(["script", "style", "nav", "footer", "header", "noscript", "svg"]):
        tag.decompose()

    text = soup.get_text(separator=" ", strip=True)
    text = " ".join(text.split())
    return title, text, soup


def crawl_site(base_url, max_pages=20):
    """Breadth-first crawl of same-domain pages starting at base_url.

    Returns a list of dicts: {"url": ..., "title": ..., "text": ...}
    """
    domain = _strip_www(urlparse(base_url).netloc.lower())

    to_visit = [_normalize_url(base_url)]
    visited = set()
    pages = []

    while to_visit and len(pages) < max_pages:
        url = to_visit.pop(0)
        if url in visited:
            continue
        visited.add(url)

        try:
            response = requests.get(
                url, headers={"User-Agent": USER_AGENT}, timeout=REQUEST_TIMEOUT
            )
        except requests.RequestException:
            continue

        content_type = response.headers.get("content-type", "")
        if response.status_code != 200 or "text/html" not in content_type:
            continue

        title, text, soup = _extract_text_and_title(response.text)
        if text:
            pages.append({"url": url, "title": title or url, "text": text[:MAX_TEXT_PER_PAGE]})

        for link_tag in soup.find_all("a", href=True):
            link = _normalize_url(urljoin(url, link_tag["href"]))
            parsed_link = urlparse(link)
            if parsed_link.scheme not in ("http", "https"):
                continue
            if _strip_www(parsed_link.netloc.lower()) != domain:
                continue
            if link not in visited and link not in to_visit:
                to_visit.append(link)

        time.sleep(CRAWL_DELAY_SECONDS)

    return pages
