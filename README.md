Prospect Insights from FanGraphs The Board
Executive Summary

Baseball card buyers and prospect watchers struggle to spot rising players early. FanGraphs’ The Board contains rich scouting metrics (FV, tools, role) but it’s not packaged for quick, org-specific analysis.
This project scrapes public tables from The Board, filters by hitters/pitchers and optional MLB organization (e.g., BOS), and produces a clean dataset with a trend_score (weighted, standardized blend of core metrics) for quick ranking and comparison.

Problem/Motivation

Collectors and analysts need up-to-date, comparable views of prospects across orgs.

Official APIs for this exact slice don’t exist or aren’t designed for card-market decisions.

A single-site scraper (assignment constraint) plus a simple derived score creates immediate value while staying respectful to the publisher.

Technical Architecture (Flowchart)
flowchart TD
    U[User CLI\n--pos bat|pitch\n--team BOS (optional)] --> B[URL Builder\n(in-season org-scoped first,\nthen fallbacks)]
    B --> F[HTTP Fetch (requests)\nUser-Agent + backoff + retry cap]
    F -->|HTML| P[HTML Parse (BeautifulSoup)\nselect grid table]
    P --> N[Normalize Headers\nmap org/team/grades]
    N --> V[Validation (validators.py)\n20–80 grades, age sanity,\nPOS format, name present]
    N --> T[Transform (transformers.py)\n z-scores -> weighted blend ->\nmin-max 0–100 -> trend_score]
    T --> M[Append Metadata Rows\nsource_url, scraped_at]
    V --> X[QA Report CSV]
    M --> O[Export CSV & JSON]
    O --> D[data/]
    X --> D

Setup
Requirements

Python 3.10+

pip install -r requirements.txt

Repo Layout
src/
  scraper.py       # main CLI: fetch, parse, team filter
  validators.py    # data quality rules -> QA report
  transformers.py  # trend_score, metadata rows, exports
docs/
  ETHICS.md, ARCHITECTURE.md, BUSINESS_CASE.md, AI_USAGE.md
data/
  sample_output.json   # example artifact

Usage

From the repo root:

# All hitters (no team filter)
python src/scraper.py --pos bat --outdir data

# All pitchers for the Red Sox
python src/scraper.py --pos pitch --team BOS --outdir data

# Interactive (prompts for pos/team)
python src/scraper.py


Outputs (written to data/):

prospects_core_<bat|pitch>[_TEAM].csv

prospects_core_<bat|pitch>[_TEAM].json

prospects_core_<bat|pitch>[_TEAM]_qa_report.csv

What’s inside

Core fields from The Board (e.g., name, team/org, level, FV, tools).

trend_score: z-scored + weighted blend → min–max 0–100 (rounded to 3 decimals).

Two metadata rows at the bottom (source_url, scraped_at).

Notes on Respectful Scraping & Ethics

Single-threaded, exponential backoff + jitter, retry cap, and polite User-Agent.

Public pages only; no login / no prose copying (metrics only + derived score).

If blocked or rate-limited, the scraper stops.

See docs/ETHICS.md for legal/privacy considerations and docs/ARCHITECTURE.md for technical choices.