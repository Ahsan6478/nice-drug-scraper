"""NICE BNF Drug Scraper — extracts pharmaceutical data from the British National Formulary.

Scrapes drug names, dosing indications, and NHS pricing from bnf.nice.org.uk
and exports as Shopify/WordPress-ready CSV.

Usage:
    python main.py                  # Scrape all drugs
    python main.py --limit 50       # Scrape first 50 drugs only
"""

import argparse
import logging
from pathlib import Path

import pandas as pd

from scraper import fetch_drug_list, build_drug_record

OUTPUT_DIR = Path(__file__).parent / "output"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("nice-scraper")


def main():
    parser = argparse.ArgumentParser(description="Scrape drug data from NICE BNF")
    parser.add_argument("--limit", type=int, default=0, help="Limit number of drugs to scrape (0 = all)")
    args = parser.parse_args()

    drugs = fetch_drug_list()

    if args.limit > 0:
        drugs = drugs[:args.limit]

    logger.info("Scraping %d drugs...", len(drugs))

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    records = []

    for i, drug in enumerate(drugs, 1):
        logger.info("[%d/%d] %s", i, len(drugs), drug["name"])
        record = build_drug_record(drug)
        records.append(record)

        # Incremental save every 50 drugs
        if i % 50 == 0:
            _save(records)

    _save(records)
    logger.info("Complete. %d drugs scraped.", len(records))


def _save(records: list[dict]):
    """Save records to CSV and JSON."""
    df = pd.DataFrame(records)
    df.to_csv(OUTPUT_DIR / "nice_drugs.csv", index=False)
    df.to_json(OUTPUT_DIR / "nice_drugs.json", orient="records", indent=2)


if __name__ == "__main__":
    main()
