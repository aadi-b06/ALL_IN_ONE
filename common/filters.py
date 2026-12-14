"""
common/filters.py
-----------------
Domain filter to keep only technical / IT / Computer Engineering opportunities
and exclude non-technical roles (marketing, sales, HR, finance, etc.).
"""

from __future__ import annotations

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

# Non-technical roles to always exclude (matched as whole words/phrases).
_EXCLUDE_TERMS = [
    r"marketing",
    r"digital marketing",
    r"social media",
    r"seo",
    r"sem",
    r"sales",
    r"business development",
    r"bda",
    r"bdr",
    r"telecalling",
    r"telesales",
    r"hr",
    r"human resources",
    r"recruitment",
    r"recruiter",
    r"talent acquisition",
    r"content writing",
    r"copywriting",
    r"blogging",
    r"teaching",
    r"tutor",
    r"faculty",
    r"counselor",
    r"counsellor",
    r"accounting",
    r"finance",
    r"chartered accountant",
    r"tally",
    r"gst",
    r"operations",
    r"supply chain",
    r"logistics",
    r"customer support",
    r"customer service",
    r"voice process",
    r"bpo",
    r"receptionist",
    r"event management",
    r"public relations",
    r"interior design",
    r"fashion",
    r"architecture",
    r"civil",
    r"mechanical",
    r"chemical",
    r"biotech",
    r"pharma",
    r"legal",
    r"hospitality",
]

# Technical / IT / Computer Engineering roles & skills (at least one must match).
_INCLUDE_TERMS = [
    r"software",
    r"developer",
    r"development",
    r"engineer",
    r"engineering",
    r"programmer",
    r"programming",
    r"coding",
    r"sde",
    r"swe",
    r"computer science",
    r"information technology",
    r"it",
    r"tech",
    r"technical",
    r"web",
    r"frontend",
    r"front[- ]end",
    r"backend",
    r"back[- ]end",
    r"full[- ]?stack",
    r"mern",
    r"mean",
    r"mobile",
    r"android",
    r"ios",
    r"flutter",
    r"kotlin",
    r"swift",
    r"dart",
    r"react",
    r"next\.?js",
    r"node\.?js",
    r"angular",
    r"vue(?:\.?js)?",
    r"svelte",
    r"python",
    r"java",
    r"javascript",
    r"typescript",
    r"c\+\+",
    r"c#",
    r"golang",
    r"rust",
    r"php",
    r"ruby",
    r"rails",
    r"laravel",
    r"django",
    r"flask",
    r"fastapi",
    r"spring",
    r"graphql",
    r"microservices",
    r"data science",
    r"data analyst",
    r"data analytics",
    r"data engineering",
    r"machine learning",
    r"deep learning",
    r"artificial intelligence",
    r"ai",
    r"ml",
    r"nlp",
    r"computer vision",
    r"genai",
    r"llm",
    r"cloud",
    r"aws",
    r"azure",
    r"gcp",
    r"devops",
    r"docker",
    r"kubernetes",
    r"cyber\s?security",
    r"security",
    r"ethical hacking",
    r"penetration",
    r"qa",
    r"quality assurance",
    r"testing",
    r"automation",
    r"ui/?ux",
    r"database",
    r"sql",
    r"embedded",
    r"iot",
    r"firmware",
    r"blockchain",
    r"web3",
    r"ar/vr",
    r"game",
    r"network",
    r"system",
    r"linux",
    r"wordpress",
    r"shopify",
    r"salesforce",
    r"sap",
    r"power bi",
    r"tableau",
]

_EXCLUDE_RE = re.compile(
    r"(?<![a-z0-9])(?:" + "|".join(_EXCLUDE_TERMS) + r")(?![a-z0-9])",
    re.IGNORECASE,
)
_INCLUDE_RE = re.compile(
    r"(?<![a-z0-9])(?:" + "|".join(_INCLUDE_TERMS) + r")(?![a-z0-9])",
    re.IGNORECASE,
)


def is_tech_opportunity(listing: dict[str, Any]) -> bool:
    """
    Return True if *listing* belongs to the Computer Engineering / IT / Tech domain.

    Checks the listing title, URL slug, and tags. Excludes non-technical roles
    (marketing, sales, HR, etc.) even if they contain a tech-adjacent word.
    """
    title = listing.get("title") or ""
    link = listing.get("link") or ""
    tags = listing.get("tags") or []
    tags_text = " ".join(tags) if isinstance(tags, list) else str(tags)

    # Extract readable slug from URL (e.g. "digital-marketing-internship-in-pune-at-...")
    slug = link.rstrip("/").rsplit("/", 1)[-1].replace("-", " ")
    searchable = f"{title} {slug} {tags_text}"

    if _EXCLUDE_RE.search(searchable):
        return False

    return bool(_INCLUDE_RE.search(searchable))


def filter_tech_opportunities(listings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Filter *listings* to only Computer Engineering / IT / Technical opportunities."""
    kept = [row for row in listings if is_tech_opportunity(row)]
    dropped = len(listings) - len(kept)
    logger.info(
        "Domain filter (tech/IT): kept %d / %d listing(s) (%d non-tech filtered out).",
        len(kept),
        len(listings),
        dropped,
    )
    return kept
