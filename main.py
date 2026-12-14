"""
main.py
-------
Orchestration script for the Opportunity Aggregator.

Workflow:
  1. Auto-discover all scraper modules in scrapers/ (any module with scrape()).
  2. Run each scraper, collect all listings.
  3. Dedup + insert into Supabase via common.db.
  4. Send Telegram notifications for newly inserted rows.
  5. Print a summary table.
  6. Exit with code 1 on unhandled errors (so GitHub Actions marks the run failed).
"""

from __future__ import annotations

import importlib
import logging
import pkgutil
import sys
import traceback
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("main")


def discover_scrapers() -> list:
    """
    Dynamically discover all modules in the scrapers/ package that export
    a top-level `scrape()` function.

    Returns a list of module objects.
    """
    # Make sure scrapers/ is importable regardless of cwd
    sys.path.insert(0, str(Path(__file__).parent))
    import scrapers as scrapers_pkg

    found = []
    for finder, name, _ispkg in pkgutil.iter_modules(scrapers_pkg.__path__):
        try:
            mod = importlib.import_module(f"scrapers.{name}")
            if callable(getattr(mod, "scrape", None)):
                found.append(mod)
                logger.info("Discovered scraper: scrapers.%s", name)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Could not import scrapers.%s: %s", name, exc)
    return found


def run_scrapers(modules: list) -> list[dict]:
    """Run each scraper module and return the combined listing list."""
    all_listings: list[dict] = []
    for mod in modules:
        name = mod.__name__
        logger.info("Running %s …", name)
        try:
            results = mod.scrape()
            logger.info("%s returned %d listing(s).", name, len(results))
            all_listings.extend(results)
        except Exception as exc:  # noqa: BLE001
            logger.error("%s raised an error (skipping): %s", name, exc)
            traceback.print_exc()
    return all_listings


def print_summary(scraped: int, new: int) -> None:
    skipped = scraped - new
    print("\n" + "=" * 50)
    print("  OPPORTUNITY AGGREGATOR — RUN SUMMARY")
    print("=" * 50)
    print(f"  Total scraped  : {scraped:>5}")
    print(f"  New (inserted) : {new:>5}")
    print(f"  Duplicates     : {skipped:>5}")
    print("=" * 50 + "\n")


def main() -> None:
    from common.db import insert_new_opportunities
    from common.filters import filter_tech_opportunities
    from common.notify import notify_telegram

    # 1. Discover + run scrapers
    modules = discover_scrapers()
    if not modules:
        logger.error("No scraper modules found in scrapers/. Exiting.")
        sys.exit(1)

    all_listings = run_scrapers(modules)
    all_listings = filter_tech_opportunities(all_listings)
    scraped_count = len(all_listings)

    if not all_listings:
        logger.warning("No matching tech/IT listings found. Nothing to insert.")
        print_summary(0, 0)
        return

    # 2. Dedup + insert
    logger.info("Inserting %d listing(s) into Supabase (dedup active)…", scraped_count)
    newly_inserted = insert_new_opportunities(all_listings)
    new_count = len(newly_inserted)

    # 3. Telegram notifications
    notify_telegram(newly_inserted)

    # 4. Summary
    print_summary(scraped_count, new_count)


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001
        logger.critical("Unhandled exception — marking run as failed.", exc_info=True)
        sys.exit(1)
