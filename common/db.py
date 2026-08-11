"""
common/db.py
------------
Supabase client + opportunity insert with dedup.

Windows note: httpx's HTTP/2 implementation can hit WinError 10054 (connection
reset during TLS) against Supabase's PostgREST. We work around this by:
  - Forcing HTTP/1.1 via a custom httpx.Client (no h2)
  - Retrying transient network errors up to MAX_RETRIES times with backoff
"""

from __future__ import annotations

import hashlib
import logging
import os
import time
from typing import Any

import httpx
from dotenv import load_dotenv
from supabase import Client, create_client

load_dotenv()

logger = logging.getLogger(__name__)

TABLE = "opportunities"
MAX_RETRIES = 3
RETRY_DELAY = 2.0  # seconds; doubles each attempt


def get_supabase_client() -> Client:
    """
    Create and return a Supabase client using env vars.

    After creation, patches the postgrest httpx session to use HTTP/1.1 (http2=False)
    to prevent WinError 10054 TLS connection-reset on Windows.
    """
    url = os.environ.get("SUPABASE_URL", "").strip()
    key = os.environ.get("SUPABASE_KEY", "").strip()
    if not url or not key:
        raise EnvironmentError(
            "SUPABASE_URL and SUPABASE_KEY must be set in the environment or .env file."
        )

    # Use default options — avoid ClientOptions to sidestep internal API quirks in v2.31
    client = create_client(url, key)

    # Replace the postgrest httpx session with HTTP/1.1 to avoid WinError 10054.
    try:
        old = client.postgrest.session
        client.postgrest.session = httpx.Client(
            http2=False,
            timeout=30.0,
            headers=dict(old.headers),
            follow_redirects=True,
        )
    except Exception as patch_exc:  # noqa: BLE001
        logger.warning("Could not patch postgrest session (will use default): %s", patch_exc)

    return client


def _compute_hash(source: str, link: str) -> str:
    return hashlib.sha256(f"{source}{link}".encode()).hexdigest()


def _with_retry(fn, label: str):
    """Run fn() with exponential-backoff retry on transient network errors."""
    delay = RETRY_DELAY
    last_exc: Exception | None = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            err_str = str(exc)
            # Only retry on network-level errors, not API errors (permission denied etc.)
            is_transient = any(
                kw in err_str
                for kw in ["10054", "10061", "ConnectError", "RemoteProtocolError",
                            "ConnectionResetError", "TimeoutException", "ConnectTimeout"]
            )
            if is_transient and attempt < MAX_RETRIES:
                logger.warning(
                    "[%s] Transient error (attempt %d/%d): %s — retrying in %.0fs…",
                    label, attempt, MAX_RETRIES, exc, delay,
                )
                time.sleep(delay)
                delay *= 2
            else:
                raise
    raise last_exc  # type: ignore[misc]


def insert_new_opportunities(listings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Dedup and insert opportunities into Supabase.

    Steps:
      1. Ensure each listing has a dedup_hash (compute if missing).
      2. Fetch all existing hashes from the table in one query.
      3. Filter listings to only those with unseen hashes.
      4. Batch-insert new rows in chunks of 100 (PostgREST URL-length safety).
      5. Return the newly inserted rows.

    Args:
        listings: List of opportunity dicts (no id / scraped_at needed).

    Returns:
        List of newly inserted rows (as returned by Supabase).
    """
    if not listings:
        logger.info("No listings to insert.")
        return []

    # 1. Ensure hashes are present
    for row in listings:
        if not row.get("dedup_hash"):
            row["dedup_hash"] = _compute_hash(row.get("source", ""), row.get("link", ""))

    incoming_hashes = [row["dedup_hash"] for row in listings]

    # 2. Fetch existing hashes (with retry)
    existing: set[str] = set()
    try:
        def _fetch_hashes():
            client = get_supabase_client()
            # .in_() with >200 items can exceed URL limits — chunk if needed
            seen: set[str] = set()
            chunk_size = 100
            for i in range(0, len(incoming_hashes), chunk_size):
                chunk = incoming_hashes[i : i + chunk_size]
                resp = (
                    client.table(TABLE)
                    .select("dedup_hash")
                    .in_("dedup_hash", chunk)
                    .execute()
                )
                seen.update(r["dedup_hash"] for r in (resp.data or []))
            return seen

        existing = _with_retry(_fetch_hashes, "fetch_hashes")
        logger.info("Found %d already-existing hashes in DB.", len(existing))
    except Exception as exc:  # noqa: BLE001
        logger.error("Failed to fetch existing hashes: %s", exc)
        raise

    # 3. Filter to new rows only
    new_rows = [row for row in listings if row["dedup_hash"] not in existing]
    logger.info("%d new / %d duplicate(s) skipped.", len(new_rows), len(listings) - len(new_rows))

    if not new_rows:
        return []

    # 4. Batch-insert in chunks of 100
    all_inserted: list[dict] = []
    chunk_size = 100
    for i in range(0, len(new_rows), chunk_size):
        chunk = new_rows[i : i + chunk_size]
        try:
            def _insert(c=chunk):
                client = get_supabase_client()
                result = (
                    client.table(TABLE)
                    .upsert(c, on_conflict="dedup_hash", ignore_duplicates=True)
                    .execute()
                )
                return result.data or []

            inserted = _with_retry(_insert, f"insert_chunk_{i // chunk_size + 1}")
            all_inserted.extend(inserted)
            logger.info(
                "Chunk %d/%d: inserted %d row(s).",
                i // chunk_size + 1,
                -(-len(new_rows) // chunk_size),
                len(inserted),
            )
        except Exception as exc:  # noqa: BLE001
            logger.error("Insert chunk failed: %s", exc)
            raise

    logger.info("Total inserted: %d new row(s).", len(all_inserted))
    return all_inserted
