ARCHITECTURE.md

Overview

This project scrapes FanGraphs – The Board to extract public, non-sensitive prospect metrics and produce a value-added trend_score plus clean CSV/JSON outputs. The implementation favors simple, respectful HTTP + HTML parsing over browser automation.

Key Libraries & Rationale

requests – Lightweight, reliable HTTP client; no need for browser automation since the target tables are server-rendered HTML.
BeautifulSoup4 + lxml – Fast, forgiving HTML parsing; stable CSS selectors work across hitter/pitcher grids.
pandas – Tabular handling, type coercion, QA report generation, and exports (CSV/JSON).
(Not used) Selenium/Playwright – Unnecessary overhead (browser startup, CPU/memory) and higher operational risk for the site; we avoid automating clicks since the data is available in HTML tables.
(Not used) Site APIs – The assignment permits scraping a single site; no official public API is required for the core fields we use.

Data Flow

URL selection
User chooses bat or pitch, optional org code (e.g., BOS).
Builder picks an org-scoped in-season URL; falls back to stable alternatives if needed.
Fetch (Respectful)
requests with custom User-Agent, exponential backoff + jitter, retry cap, and a small post-success delay.
On repeated 429/5xx, the scraper stops.
Parse
BeautifulSoup selects the grid table (scouting-position or scouting-pitching).
Headers are normalized (e.g., org/organization→team).
Numeric fields coerced where present (FV, tools, age, ETA).
Transform
trend_score: z-score per metric → weighted blend → min–max to 0–100 → rounded to 3 decimals.
Duplicate-column coalescing to ensure JSON compatibility.
Append metadata rows at bottom (source_url, scraped_at) instead of per-row columns.
Validate
validators.py emits a QA DataFrame (row, column, value, issue).
Export
Writes data/<base>.csv, data/<base>.json, data/<base>_qa_report.csv.


Design Choices & Trade-offs

No headless browser: Faster, simpler, and gentler on the target site; less likely to trip bot defenses.
Single-threaded: Prioritizes site impact and determinism over speed (the dataset is small).
Org-aware URLs: Fetch the full farm system for a team (not only Top-100) while staying within one site.
Transform > replicate: We extract metrics only and add a derived score to avoid mirroring the site’s database or prose.
Extensibility (Future Work)
Add conditional requests (ETag/If-Modified-Since) and local caching to further reduce load.
Configurable rate limits and scheduling for periodic refreshes.
Optional CLI flag to output Parquet for analytics workflows.
Unit tests for header mapping and parser resilience.

Our User Flow:

The user flow for our program allows the user to enter 2 inputs upon running the program: (1) the position of the players they want to scrape data for and (2) the organization they want the players to belong to. Our program then scrapes Fangraphs – The Board and returns a list of prospects according to the user input, with several core player metrics and a trend score to help inform their card purchases.
ChatGPT initially gave us 2 options for the user flow, titled mode A and mode B. These were both pretty clunky, and had to be selected by manually modifying the code in the program. Mode A allowed the user to upload a .html, which the scraper would then analyze locally and scrape data from. Mode B allowed the user to simply choose a position (either “bat” or “pitch”), and the scraper would output data and a trend score on a list of players of the chosen position. We felt like the act of downloading the .html file would be tedious for the user, so we decided to go with mode B as our only option. We then improved the user flow by allowing the user to simply enter “bat” or “pitch” once the program was run by implementing a simple if statement so they didn’t have to keep editing the program whenever they wanted to change their search.	
We decided to add the team search feature later on in the project after realizing that some card collectors might be more interested, or even exclusively interested in prospects that play for their favorite team. It seemed reasonable to give them the ability to look for players of the specific team they were a fan of. 
