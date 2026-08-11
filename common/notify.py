"""
common/notify.py
----------------
Telegram notification for new opportunity listings.

Rate-limit strategy:
  - Telegram allows ~30 messages/second globally and ~1 message/second per chat.
  - We batch into groups of 20 and sleep 1s between groups to stay safe.
  - Individual send failures are logged and skipped (never crash the whole run).
"""

from __future__ import annotations

import logging
import math
import os
import time
from typing import Any

import requests
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"
BATCH_SIZE = 20
BATCH_SLEEP = 1.0  # seconds between batches


def _format_message(listing: dict[str, Any]) -> str:
    """Build a readable Telegram message for a single listing."""
    title = listing.get("title", "Untitled")
    source = listing.get("source", "unknown").capitalize()
    link = listing.get("link", "")
    deadline = listing.get("deadline")
    company = listing.get("company")
    location = listing.get("location")
    stipend = listing.get("stipend")

    lines = [f"📌 *{_escape(title)}*"]
    if company:
        lines.append(f"🏢 {_escape(company)}")
    lines.append(f"🔖 Source: {_escape(source)}")
    if location:
        lines.append(f"📍 {_escape(location)}")
    if stipend:
        lines.append(f"💰 {_escape(stipend)}")
    if deadline:
        lines.append(f"⏰ Deadline: {_escape(str(deadline))}")
    if link:
        lines.append(f"🔗 [Apply here]({link})")

    return "\n".join(lines)


def _escape(text: str) -> str:
    """Escape MarkdownV2 special characters (Telegram requirement)."""
    # Using parse_mode=Markdown (v1) — only * _ ` [ need escaping
    for ch in ["*", "_", "`", "["]:
        text = text.replace(ch, f"\\{ch}")
    return text


def _send_one(token: str, chat_id: str, text: str) -> bool:
    """Send a single Telegram message. Returns True on success."""
    url = TELEGRAM_API.format(token=token)
    try:
        resp = requests.post(
            url,
            json={
                "chat_id": chat_id,
                "text": text,
                "parse_mode": "Markdown",
                "disable_web_page_preview": False,
            },
            timeout=15,
        )
        data = resp.json()
        if not data.get("ok"):
            logger.warning("Telegram API error: %s", data.get("description"))
            return False
        return True
    except requests.RequestException as exc:
        logger.warning("Telegram send failed: %s", exc)
        return False


def notify_telegram(new_listings: list[dict[str, Any]]) -> None:
    """
    Send a Telegram message for each new listing.

    Args:
        new_listings: Rows freshly inserted into the DB.
                      If empty, this function is a no-op.
    """
    if not new_listings:
        logger.info("No new listings — skipping Telegram notification.")
        return

    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

    if not token or not chat_id:
        logger.error(
            "TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID must be set. "
            "Skipping notifications."
        )
        return

    total = len(new_listings)
    num_batches = math.ceil(total / BATCH_SIZE)
    logger.info("Sending %d Telegram notification(s) in %d batch(es).", total, num_batches)

    # Send a header summary first if many listings
    if total > 1:
        header = (
            f"🚀 *{total} new opportunit{'y' if total == 1 else 'ies'} found!*\n"
            "Details follow below 👇"
        )
        _send_one(token, chat_id, header)
        time.sleep(0.5)

    sent = 0
    for batch_idx in range(num_batches):
        batch = new_listings[batch_idx * BATCH_SIZE : (batch_idx + 1) * BATCH_SIZE]
        for listing in batch:
            msg = _format_message(listing)
            if _send_one(token, chat_id, msg):
                sent += 1
            time.sleep(0.4)  # ~2.5 msgs/sec — well within limits

        if batch_idx < num_batches - 1:
            logger.debug("Batch %d done — sleeping %.1fs", batch_idx + 1, BATCH_SLEEP)
            time.sleep(BATCH_SLEEP)

    logger.info("Telegram: %d/%d messages sent successfully.", sent, total)
