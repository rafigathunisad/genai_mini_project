"""
scraper.py
Smart multi-page web scraper with:
- Pagination detection (next-page links, numbered pages, infinite scroll hints)
- Image alt-text / caption extraction for partial image parsing
- Metadata extraction (title, description, og tags)
- Trafilatura for clean article-body text (works great on blogs, news, ecommerce)
- BeautifulSoup fallback for heavy JS / non-article pages
- Structured data return with source tracking per chunk
"""

import requests
from bs4 import BeautifulSoup
import trafilatura
from urllib.parse import urljoin, urlparse
import time
import re
from typing import List, Dict, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

MAX_PAGES = 10          # safety cap per domain
REQUEST_TIMEOUT = 15
CRAWL_DELAY = 1.0       # polite delay between requests


# ─────────────────────────────────────────────
# Core fetcher
# ─────────────────────────────────────────────

def fetch_html(url: str) -> Tuple[str | None, str | None]:
    """Return (html_text, final_url) or (None, None) on failure."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        return resp.text, resp.url
    except Exception as e:
        logger.warning(f"[Scraper] Fetch failed for {url}: {e}")
        return None, None


# ─────────────────────────────────────────────
# Text extraction
# ─────────────────────────────────────────────

def extract_text_trafilatura(html: str, url: str) -> str:
    """Use trafilatura (best for articles, blogs, product pages)."""
    text = trafilatura.extract(
        html,
        include_links=False,
        include_images=False,
        include_tables=True,
        url=url,
        favor_recall=True,
    )
    return text or ""


def extract_text_bs4(html: str) -> str:
    """BS4 fallback – strips nav, footer, scripts; returns visible body text."""
    soup = BeautifulSoup(html, "lxml")
    # remove noisy tags
    for tag in soup(["script", "style", "nav", "footer", "header",
                     "aside", "form", "noscript", "iframe"]):
        tag.decompose()
    text = soup.get_text(separator="\n")
    lines = [l.strip() for l in text.splitlines() if len(l.strip()) > 30]
    return "\n".join(lines)


def extract_images(html: str, base_url: str) -> List[Dict]:
    """Extract image src + alt/title as descriptive text."""
    soup = BeautifulSoup(html, "lxml")
    images = []
    for img in soup.find_all("img"):
        src = img.get("src", "")
        alt = img.get("alt", "").strip()
        title = img.get("title", "").strip()
        if alt or title:
            caption = alt or title
            full_src = urljoin(base_url, src) if src else ""
            images.append({"src": full_src, "caption": caption})
    return images


def extract_metadata(html: str) -> Dict:
    """Page-level metadata: title, description, og:title, og:description."""
    soup = BeautifulSoup(html, "lxml")
    meta = {}

    title_tag = soup.find("title")
    meta["title"] = title_tag.get_text(strip=True) if title_tag else ""

    for m in soup.find_all("meta"):
        name = m.get("name", m.get("property", "")).lower()
        content = m.get("content", "")
        if name in ("description", "og:description") and not meta.get("description"):
            meta["description"] = content
        if name == "og:title" and not meta.get("og_title"):
            meta["og_title"] = content
        if name == "keywords":
            meta["keywords"] = content

    return meta


# ─────────────────────────────────────────────
# Pagination detection
# ─────────────────────────────────────────────

def find_pagination_links(html: str, base_url: str) -> List[str]:
    """
    Detect next-page URLs using common patterns:
    - <a rel="next">
    - links with text: next, >, →, page N+1
    - numbered page links (?page=N, /page/N)
    """
    soup = BeautifulSoup(html, "lxml")
    candidates = set()

    # rel=next
    for a in soup.find_all("a", rel=True):
        if "next" in a["rel"]:
            href = a.get("href")
            if href:
                candidates.add(urljoin(base_url, href))

    # text hints
    next_patterns = re.compile(r"^\s*(next|›|»|>|→|load more)\s*$", re.I)
    for a in soup.find_all("a", href=True):
        text = a.get_text(strip=True)
        if next_patterns.match(text):
            candidates.add(urljoin(base_url, a["href"]))

    # ?page= or /page/ query params
    page_re = re.compile(r"[?&/]page[=/](\d+)", re.I)
    current_page = None
    m = page_re.search(base_url)
    if m:
        current_page = int(m.group(1))

    if current_page:
        for a in soup.find_all("a", href=True):
            href = a["href"]
            m2 = page_re.search(href)
            if m2 and int(m2.group(1)) == current_page + 1:
                candidates.add(urljoin(base_url, href))

    return list(candidates)


# ─────────────────────────────────────────────
# Main scrape function
# ─────────────────────────────────────────────

def scrape_website(start_url: str, max_pages: int = MAX_PAGES) -> List[Dict]:
    """
    Crawl start_url + paginated pages up to max_pages.

    Returns a list of page dicts:
    {
        "url": str,
        "title": str,
        "metadata": dict,
        "text": str,          # combined trafilatura + bs4 text
        "images": list[dict], # [{src, caption}]
        "page_number": int,
    }
    """
    visited = set()
    queue = [start_url]
    results = []
    page_number = 1

    parsed_base = urlparse(start_url)
    base_domain = parsed_base.netloc

    while queue and len(results) < max_pages:
        url = queue.pop(0)
        if url in visited:
            continue
        visited.add(url)

        logger.info(f"[Scraper] Fetching page {page_number}: {url}")
        html, final_url = fetch_html(url)
        if not html:
            continue

        # --- text ---
        text_main = extract_text_trafilatura(html, final_url or url)
        if len(text_main.strip()) < 200:          # trafilatura got nothing useful
            text_main = extract_text_bs4(html)

        # --- images ---
        images = extract_images(html, final_url or url)

        # --- metadata ---
        meta = extract_metadata(html)
        title = meta.get("og_title") or meta.get("title") or url

        # Append image captions to text so they are embedded & searchable
        image_text = ""
        if images:
            caps = [f"[Image: {img['caption']}]" for img in images if img["caption"]]
            if caps:
                image_text = "\n".join(caps)

        full_text = text_main
        if image_text:
            full_text += "\n\n--- Images on page ---\n" + image_text

        results.append({
            "url": final_url or url,
            "title": title,
            "metadata": meta,
            "text": full_text.strip(),
            "images": images,
            "page_number": page_number,
        })

        # --- pagination ---
        next_links = find_pagination_links(html, final_url or url)
        for link in next_links:
            parsed_link = urlparse(link)
            # stay on same domain
            if parsed_link.netloc == base_domain and link not in visited:
                queue.append(link)

        page_number += 1
        time.sleep(CRAWL_DELAY)

    logger.info(f"[Scraper] Done. {len(results)} pages scraped from {start_url}")
    return results