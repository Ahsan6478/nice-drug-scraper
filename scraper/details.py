"""Extract dosing and pricing details for individual drugs from the BNF API."""

import logging
import time
from html import escape

import requests

logger = logging.getLogger(__name__)

BASE_URL = "https://bnf.nice.org.uk"
PAGE_DATA_URL = f"{BASE_URL}/page-data"
REQUEST_DELAY = 0.5

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36"
    ),
}


def build_drug_record(drug: dict) -> dict:
    """Build a complete drug record with dosing and pricing information.

    Args:
        drug: Dict with 'name' and 'link' keys.

    Returns:
        Dict with 'title', 'description' (HTML), 'categories', and 'status'.
    """
    link = drug["link"]

    dosing = _fetch_dosing(link)
    pricing = _fetch_pricing(link)

    description = _format_description(
        dose_title=dosing.get("indication", ""),
        dose_method=dosing.get("route", ""),
        dose_desc=dosing.get("patient_groups", ""),
        dosing_url=f"{BASE_URL}{link}",
        pricing_title=pricing.get("title", ""),
        pricing_info=_format_pricing_html(pricing, link),
    )

    return {
        "title": drug["name"],
        "description": description,
        "categories": "UK",
        "status": "publish",
    }


# -- Dosing ------------------------------------------------------------------

def _fetch_dosing(link: str) -> dict:
    """Fetch dosing/indication data from the BNF page-data API."""
    url = f"{PAGE_DATA_URL}{link}page-data.json"

    data = _fetch_json(url)
    if not data:
        return {}

    drug_data = _safe_get(data, "result", "data", "bnfDrug")
    if not drug_data:
        return {}

    dose_group = _safe_get(
        drug_data, "indicationsAndDose", "drugContent",
        "indicationAndDoseGroups", 0,
    )
    if not dose_group:
        return {"indication": "", "route": "", "patient_groups": ""}

    indication = _safe_get(dose_group, "therapeuticIndications", 0, "indication") or ""
    route = _safe_get(dose_group, "routesAndPatientGroups", 0, "routeOfAdministration") or ""

    patient_groups = _safe_get(dose_group, "routesAndPatientGroups", 0, "patientGroups") or []
    groups_html = "<br>".join(
        f"{escape(g.get('detailedPatientGroup', ''))} - {escape(g.get('doseStatement', ''))}"
        for g in patient_groups
        if isinstance(g, dict)
    )

    return {
        "indication": indication,
        "route": route,
        "patient_groups": groups_html,
    }


# -- Pricing -----------------------------------------------------------------

def _fetch_pricing(link: str) -> dict:
    """Fetch pricing/medicinal form data from the BNF page-data API."""
    url = f"{PAGE_DATA_URL}{link}medicinal-forms/page-data.json"

    data = _fetch_json(url)
    if not data:
        return {}

    forms = _safe_get(data, "result", "data", "bnfDrug", "medicinalForms", "medicinalForms")
    if not forms or not isinstance(forms, list):
        return {}

    # Find first form with pricing data
    for form in forms:
        preps = form.get("preps", [])
        if not preps:
            continue

        prep = preps[0]
        pack = prep.get("packs", [{}])[0] if prep.get("packs") else {}

        return {
            "title": prep.get("name", ""),
            "manufacturer": prep.get("manufacturer", ""),
            "active_ingredients": ", ".join(prep.get("activeIngredients", [])),
            "size": pack.get("size", ""),
            "unit": pack.get("unit", ""),
            "nhs_price": pack.get("nhsIndicativePrice", ""),
        }

    return {}


def _format_pricing_html(pricing: dict, link: str) -> str:
    """Format pricing data as HTML."""
    nhs_price = pricing.get("nhs_price", "")
    pricing_url = f"{BASE_URL}{link}medicinal-forms/"

    if not nhs_price:
        return "<p>No Pricing Details.</p>"

    return (
        f'<p><span style="font-weight: bold;">Name: </span>{escape(pricing.get("manufacturer", ""))}</p>'
        f'<p><span style="font-weight: bold;">Active ingredients: </span>{escape(pricing.get("active_ingredients", ""))}</p>'
        f'<p><span style="font-weight: bold;">Size: </span>{escape(str(pricing.get("size", "")))}</p>'
        f'<p><span style="font-weight: bold;">Unit: </span>{escape(pricing.get("unit", ""))}</p>'
        f'<p><span style="font-weight: bold;">NHS indicative price: </span>{escape(str(nhs_price))}</p>'
        f'<p>For more pricing details, Click <a href="{pricing_url}">here</a></p>'
    )


def _format_description(
    dose_title: str,
    dose_method: str,
    dose_desc: str,
    dosing_url: str,
    pricing_title: str,
    pricing_info: str,
) -> str:
    """Build the full HTML description combining all drug information."""
    if dose_title:
        dosing_html = (
            f"<h4>{escape(dose_title)}</h4>"
            f"<p>{escape(dose_method)}</p>"
            f"{dose_desc}"
            f'<br><p>For more Dosing details, Click <a href="{dosing_url}">here</a></p>'
        )
    else:
        dosing_html = "<p>No Dosing Information.</p>"

    return (
        "<h2>Recommendations</h2>"
        "<p>This Drug is Recommended</p><br><br>"
        f"<h2>Indication</h2><p>{escape(dose_title)}</p><br><br><br>"
        f"<h2>Pricing information</h2><h4>{escape(pricing_title)}</h4>{pricing_info}<br><br><br>"
        f"<h2>Dosing information</h2>{dosing_html}<br><br><br>"
        "<h2>Recommended By</h2>"
        "<p>NICE - National Institute for Health and Care Excellence</p>"
    )


# -- Helpers -----------------------------------------------------------------

def _fetch_json(url: str) -> dict | None:
    """Fetch JSON from a URL with error handling."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=30)
        if resp.status_code != 200:
            logger.warning("Status %d for %s", resp.status_code, url)
            return None
        time.sleep(REQUEST_DELAY)
        return resp.json()
    except requests.RequestException as e:
        logger.error("Request failed for %s: %s", url, e)
        return None
    except ValueError as e:
        logger.error("Invalid JSON from %s: %s", url, e)
        return None


def _safe_get(data, *keys):
    """Safely traverse nested dicts/lists."""
    current = data
    for key in keys:
        if isinstance(current, dict):
            current = current.get(key)
        elif isinstance(current, list) and isinstance(key, int) and key < len(current):
            current = current[key]
        else:
            return None
        if current is None:
            return None
    return current
