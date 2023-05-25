# NICE BNF Drug Scraper

Scrapes pharmaceutical data from the [British National Formulary (BNF)](https://bnf.nice.org.uk) — extracts drug names, dosing indications, NHS pricing, manufacturer details, and active ingredients.

## Features

- **Complete A-Z index** — scrapes all drugs from the BNF drug list.
- **Dosing information** — therapeutic indications, routes, and patient-group dosing.
- **NHS pricing** — indicative prices, pack sizes, and manufacturer info.
- **HTML-formatted output** — descriptions ready for WordPress/Shopify import.
- **Incremental saves** — checkpoints every 50 drugs to prevent data loss.

## Setup

```bash
pip install -r requirements.txt
```

## Usage

```bash
# Scrape all drugs
python main.py

# Scrape first 50 drugs only
python main.py --limit 50
```

## Output

Results are saved to `output/`:
- `nice_drugs.csv` — all drug records
- `nice_drugs.json` — same data in JSON format

Each record contains: `title`, `description` (HTML), `categories`, `status`.

## Project Structure

```
nice-drug-scraper/
├── main.py                 # CLI entry point
├── scraper/
│   ├── drugs.py            # A-Z drug list fetcher
│   └── details.py          # Dosing and pricing extraction
├── requirements.txt
└── .gitignore
```
