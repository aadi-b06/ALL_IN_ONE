"""
scrapers/internshala.py
-----------------------
Scrapes internship listings from Internshala for a given city.

Strategy (per confirmed manual inspection):
  1. Parse JSON-LD <script type="application/ld+json"> with @type=ItemList
     → reliable source for title + canonical link.
  2. Parse visible card HTML (.individual_internship) on the same page
     → company, location, stipend, duration, posted_date, tags.
  3. Paginate via <link rel='next'> in the page <head>.
  4. 1–2s random delay between page fetches; realistic User-Agent.
  5. Per-listing errors are caught and logged; they never crash the whole run.

Standalone usage:
    python scrapers/internshala.py
"""

from __future__ import annotations

import hashlib
import json
import logging
import random
import re
import sys
import time
from datetime import date, datetime
from typing import Optional
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

BASE_URL = "https://internshala.com"
SOURCE = "internshala"
OPPORTUNITY_TYPE = "internship"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Referer": "https://www.google.com/",
}


# ---------------------------------------------------------------------------
# HTTP helper
# ---------------------------------------------------------------------------

def _fetch(url: str, session: requests.Session) -> BeautifulSoup:
    """Fetch a URL and return a BeautifulSoup object."""
    logger.debug("GET %s", url)
    resp = session.get(url, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    return BeautifulSoup(resp.text, "lxml")


# ---------------------------------------------------------------------------
# JSON-LD parser  →  title + link
# ---------------------------------------------------------------------------

def _parse_jsonld(soup: BeautifulSoup) -> list[dict]:
    """
    Extract title + url from the JSON-LD ItemList block embedded in the page.
    Returns a list of {title, link} dicts (best-effort; empty list on failure).
    """
    results = []
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "")
        except (json.JSONDecodeError, TypeError):
            continue

        # Handle both a bare ItemList and a @graph array containing one
        items = []
        if isinstance(data, list):
            for block in data:
                if block.get("@type") == "ItemList":
                    items = block.get("itemListElement", [])
                    break
        elif data.get("@type") == "ItemList":
            items = data.get("itemListElement", [])
        elif "@graph" in data:
            for block in data["@graph"]:
                if block.get("@type") == "ItemList":
                    items = block.get("itemListElement", [])
                    break

        for item in items:
            title = item.get("name", "").strip()
            link = item.get("url", "").strip()
            if title and link:
                # Make absolute if relative
                if not link.startswith("http"):
                    link = urljoin(BASE_URL, link)
                results.append({"title": title, "link": link})
        if results:
            break  # found our block, stop scanning scripts

    return results


# ---------------------------------------------------------------------------
# Card HTML parser  →  company, location, stipend, deadline, tags, posted_date
# ---------------------------------------------------------------------------

def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _parse_date_text(text: str) -> Optional[date]:
    """
    Try to parse common Internshala date formats.
    Examples: '31 Aug 2024', 'Aug 31, 2024', '2024-08-31'
    Returns None on failure.
    """
    text = _clean(text)
    for fmt in ("%d %b %Y", "%b %d, %Y", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def _build_card_index(soup: BeautifulSoup) -> dict[str, dict]:
    """
    Parse all visible internship cards on the page.
    Returns a dict keyed by the card's canonical link → metadata dict.
    """
    index: dict[str, dict] = {}

    for card in soup.select(".individual_internship"):
        try:
            # --- Link (used as key to marry with JSON-LD data) ---
            anchor = card.select_one("a.job-title-href") or card.select_one(".profile a")
            if not anchor:
                continue
            href = anchor.get("href", "")
            link = urljoin(BASE_URL, href) if not href.startswith("http") else href

            # --- Company ---
            company_el = card.select_one(".company-name") or card.select_one(".company_name")
            company = _clean(company_el.get_text()) if company_el else None

            # --- Location ---
            loc_el = (
                card.select_one(".location_link")
                or card.select_one(".location")
                or card.select_one("[id*='location']")
            )
            location = _clean(loc_el.get_text()) if loc_el else None

            # --- Stipend ---
            stip_el = (
                card.select_one(".stipend")
                or card.select_one("[id*='stipend']")
                or card.select_one(".salary")
            )
            stipend = _clean(stip_el.get_text()) if stip_el else None

            # --- Duration / deadline ---
            # Internshala cards show duration, not deadline — store in stipend notes
            dur_el = card.select_one(".other_detail_item_row span.item_body")
            duration = _clean(dur_el.get_text()) if dur_el else None

            # Deadline: look for "Apply by" text
            deadline: Optional[date] = None
            for span in card.select(".other_detail_item_row"):
                label = span.select_one(".item_heading")
                value = span.select_one(".item_body")
                if label and value and "apply by" in label.get_text().lower():
                    deadline = _parse_date_text(value.get_text())
                    break

            # --- Tags / skills ---
            tags: list[str] = []
            for tag_el in card.select(".skill-container .round_tabs, .tags span"):
                t = _clean(tag_el.get_text())
                if t:
                    tags.append(t)

            # --- Posted date (not always present on cards) ---
            posted_date: Optional[date] = None
            posted_el = card.select_one(".status-info") or card.select_one(".posted")
            if posted_el:
                posted_date = _parse_date_text(posted_el.get_text())

            index[link] = {
                "company": company,
                "location": location,
                "stipend": stipend,
                "duration": duration,
                "deadline": deadline,
                "tags": tags if tags else None,
                "posted_date": posted_date,
            }
        except Exception as exc:  # noqa: BLE001
            logger.warning("Card parse error (skipping): %s", exc)
            continue

    return index


# ---------------------------------------------------------------------------
# Pagination
# ---------------------------------------------------------------------------

def _next_page_url(soup: BeautifulSoup) -> Optional[str]:
    """Return the absolute URL of the next page, or None if we're on the last page."""
    link_el = soup.find("link", rel="next")
    if link_el and link_el.get("href"):
        href = link_el["href"]
        if href.startswith("http"):
            return href
        return urljoin(BASE_URL, href)
    return None


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def scrape(
    city: str = "pune",
    pages: int = 5,
    category: Optional[str] = "computer-science",
) -> list[dict]:
    """
    Scrape Internshala internship listings for *city*.

    Args:
        city:     City slug as used in Internshala URLs (e.g. 'pune', 'mumbai').
        pages:    Maximum number of pages to fetch (each page ≈ 12-40 listings).
        category: Internshala category slug (e.g. 'computer-science').
                  Pass None or '' to scrape all categories.

    Returns:
        List of opportunity dicts matching the DB schema
        (without id / scraped_at — those are set on insert).
    """
    if category:
        start_url = f"{BASE_URL}/internships/{category}-internship-in-{city}/"
    else:
        start_url = f"{BASE_URL}/internships/internship-in-{city}/"
    session = requests.Session()
    session.headers.update(HEADERS)

    all_listings: list[dict] = []
    current_url: Optional[str] = start_url
    page_num = 0

    while current_url and page_num < pages:
        page_num += 1
        logger.info("Fetching page %d: %s", page_num, current_url)

        try:
            soup = _fetch(current_url, session)
        except requests.RequestException as exc:
            logger.error("Failed to fetch %s: %s", current_url, exc)
            break

        # 1. JSON-LD → title + link
        jsonld_items = _parse_jsonld(soup)
        if not jsonld_items:
            logger.warning("No JSON-LD ItemList found on page %d — trying card fallback", page_num)

        # 2. Card HTML → metadata
        card_index = _build_card_index(soup)

        # 3. Merge
        if jsonld_items:
            for item in jsonld_items:
                link = item["link"]
                meta = card_index.get(link, {})
                listing = _build_listing(item["title"], link, meta, city)
                all_listings.append(listing)
        else:
            # Fallback: use card index directly (title from card <a> text)
            for link, meta in card_index.items():
                # Try to get title from anchor text
                title = meta.get("title") or link.split("/")[-2].replace("-", " ").title()
                listing = _build_listing(title, link, meta, city)
                all_listings.append(listing)

        # 4. Next page
        next_url = _next_page_url(soup)
        current_url = next_url

        if current_url and page_num < pages:
            delay = random.uniform(1.0, 2.5)
            logger.debug("Sleeping %.1fs before next page…", delay)
            time.sleep(delay)

    logger.info("Internshala scraper done: %d listings from %d page(s)", len(all_listings), page_num)
    return all_listings


def _build_listing(title: str, link: str, meta: dict, city: str) -> dict:
    """Assemble a single opportunity dict from parsed pieces."""
    deadline = meta.get("deadline")
    posted_date = meta.get("posted_date")

    return {
        "source": SOURCE,
        "type": OPPORTUNITY_TYPE,
        "title": title,
        "company": meta.get("company"),
        "link": link,
        "location": meta.get("location") or city.title(),
        "stipend": meta.get("stipend"),
        "deadline": deadline.isoformat() if deadline else None,
        "posted_date": posted_date.isoformat() if posted_date else None,
        "tags": meta.get("tags"),
        "dedup_hash": hashlib.sha256(f"{SOURCE}{link}".encode()).hexdigest(),
    }


# ---------------------------------------------------------------------------
# Standalone entry-point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import io
    import pathlib

    # Force UTF-8 output on Windows terminals that default to cp1252
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        stream=sys.stdout,
    )

    city = sys.argv[1] if len(sys.argv) > 1 else "pune"
    pages = int(sys.argv[2]) if len(sys.argv) > 2 else 5

    print(f"\n[SCRAPER] Internshala  city={city!r}  pages={pages}\n")
    results = scrape(city=city, pages=pages)
    print(f"\n[DONE] Total listings scraped: {len(results)}\n")

    sep = "-" * 70
    print(sep)
    for i, r in enumerate(results[:5], 1):
        print(f"[{i}] {r['title']}")
        print(f"     Company : {r['company']}")
        print(f"     Location: {r['location']}")
        print(f"     Stipend : {r['stipend']}")
        print(f"     Deadline: {r['deadline']}")
        print(f"     Tags    : {r['tags']}")
        print(f"     Link    : {r['link']}")
        print()
    if len(results) > 5:
        print(f"... and {len(results) - 5} more listings.")
    print(sep)

    # Dump full JSON for inspection
    out = pathlib.Path("internshala_results.json")
    out.write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
    print(f"\n[OUTPUT] Full results written to {out.resolve()}")
