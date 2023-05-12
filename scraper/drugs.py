"""Fetch the A-Z drug list from the BNF (NICE) website."""

import logging
import time

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

BASE_URL = "https://bnf.nice.org.uk"
DRUG_LIST_URL = f"{BASE_URL}/drugs/#a"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36"
    ),
}

REQUEST_DELAY = 0.5


def fetch_drug_list() -> list[dict]:
    """Fetch all drug names and links from the BNF A-Z index.

    Returns:
        List of dicts with 'name' and 'link' keys.
    """
    resp = requests.get(DRUG_LIST_URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.content, "html.parser")
    az_list = soup.find("ol", class_="a-z-list")

    if not az_list:
        logger.error("Could not find A-Z drug list on page")
        return []

    drugs = []
    for link in az_list.find_all("a"):
        href = link.get("href", "")
        name = link.text.strip()
        if href and name:
            drugs.append({"name": name, "link": href})

    logger.info("Found %d drugs in BNF index", len(drugs))
    return drugs
