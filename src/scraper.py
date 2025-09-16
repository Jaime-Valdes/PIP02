# src/scraper.py
import os, re, time, random, json
from typing import List, Dict, Optional, Tuple
import argparse
import pandas as pd
import requests
from bs4 import BeautifulSoup

# Local modules
from validators import validate_dataframe
from transformers import (
    build_trend_score,
    coalesce_duplicate_columns,
    append_metadata_rows,
    export_outputs,
)

# ---------------- Config ----------------
UA = "Mozilla/5.0 (compatible; FGBoardScraper/CLI; +https://example.edu/academic-project)"
TIMEOUT = 25
MAX_RETRIES = 5
BACKOFF_BASE_SECONDS = 1.0
BACKOFF_MAX_SECONDS = 30.0

# Name→code map (fallback if a table shows full team names)
NAME_TO_CODE = {
    "ARIZONA DIAMONDBACKS":"ARI","ATLANTA BRAVES":"ATL","BALTIMORE ORIOLES":"BAL","BOSTON RED SOX":"BOS",
    "CHICAGO CUBS":"CHC","CHICAGO WHITE SOX":"CWS","CINCINNATI REDS":"CIN","CLEVELAND GUARDIANS":"CLE",
    "COLORADO ROCKIES":"COL","DETROIT TIGERS":"DET","HOUSTON ASTROS":"HOU","KANSAS CITY ROYALS":"KC",
    "LOS ANGELES ANGELS":"LAA","LOS ANGELES DODGERS":"LAD","MIAMI MARLINS":"MIA","MILWAUKEE BREWERS":"MIL",
    "MINNESOTA TWINS":"MIN","NEW YORK METS":"NYM","NEW YORK YANKEES":"NYY","OAKLAND ATHLETICS":"OAK",
    "PHILADELPHIA PHILLIES":"PHI","PITTSBURGH PIRATES":"PIT","SAN DIEGO PADRES":"SD","SAN FRANCISCO GIANTS":"SF",
    "SEATTLE MARINERS":"SEA","ST. LOUIS CARDINALS":"STL","TAMPA BAY RAYS":"TB","TEXAS RANGERS":"TEX",
    "TORONTO BLUE JAYS":"TOR","WASHINGTON NATIONALS":"WSH"
}
CODE_SET = set(NAME_TO_CODE.values())

# Header maps
HITTER_MAP = {
    "name": {"name"}, "team": {"team","org","organization"}, "level": {"level","lvl"},
    "pos": {"pos","position","positions"}, "age": {"age"}, "eta": {"eta"}, "fv": {"fv","future value"},
    "hit": {"hit"}, "game_power": {"game","game power"}, "raw_power": {"raw","raw power"},
    "run": {"spd","speed"}, "field": {"fld","field","def"}, "throw": {"arm","throw"}
}
PITCHER_MAP = {
    "name": {"name"}, "team": {"team","org","organization"}, "level": {"level","lvl"},
    "pos": {"pos","position","positions"}, "age": {"age"}, "eta": {"eta"}, "fv": {"fv","future value"},
    "fb": {"fb","fastball"}, "sl": {"sl","slider"}, "cb": {"cb","curveball","curve"},
    "ch": {"ch","changeup"}, "ct": {"ct","cutter"}, "si": {"si","sinker","two-seam","2-seam"},
    "cmd": {"cmd","command"}, "role": {"role","overall role"}
}

KEEP_HITTERS = ["name","player_url","team","level","pos","age","eta","fv",
                "hit","game_power","raw_power","run","field","throw",
                "grade_timeframe"]
KEEP_PITCHERS = ["name","player_url","team","level","pos","age","eta","fv",
                 "fb","sl","cb","ch","ct","si","cmd","role",
                 "grade_timeframe"]

# ---------------- Helpers ----------------
def _norm(s: str) -> str:
    return re.sub(r"\s+"," ", str(s).strip().lower())

def _map_header(h: str, cmap: Dict[str,set]) -> Optional[str]:
    n = _norm(h)
    for tgt, aliases in cmap.items():
        if n in {a.lower() for a in aliases}:
            return tgt
    return None

# ---------- Respectful fetch with backoff ----------
def fetch_with_backoff(url: str) -> str:
    last_err = None
    for attempt in range(MAX_RETRIES):
        try:
            r = requests.get(url, headers={"User-Agent": UA}, timeout=TIMEOUT)
            if r.status_code >= 500 or r.status_code == 429:
                raise requests.HTTPError(f"retryable {r.status_code}")
            r.raise_for_status()
            time.sleep(0.5)  # small, polite delay
            return r.text
        except Exception as e:
            last_err = e
            sleep_s = min(BACKOFF_MAX_SECONDS, BACKOFF_BASE_SECONDS * (2 ** attempt))
            sleep_s *= (0.8 + 0.4*random.random())  # jitter
            time.sleep(sleep_s)
    raise RuntimeError(f"Failed after {MAX_RETRIES} attempts: {last_err}")

def _detect_timeframe(soup: BeautifulSoup) -> str:
    active = soup.select_one(
        ".the-board_controls__scouting-grades__time-frame__button__zQNGw.FGControlsSelector_active__g9Y1F, "
        ".fg-selection-box.FGControlsSelector_active__g9Y1F"
    )
    return active.get_text(strip=True) if active else "Unknown"

def _extract_grid_table(soup: BeautifulSoup, kind: str) -> BeautifulSoup:
    selector = ".fg-data-grid.table-type[class*='scouting-position']" if kind=="hitters" \
               else ".fg-data-grid.table-type[class*='scouting-pitching']"
    grid = soup.select_one(selector) or soup.select_one(".fg-data-grid.table-type")
    if not grid: raise RuntimeError(f"No grid for {kind}")
    table = grid.select_one("table")
    if not table: raise RuntimeError("No <table> found")
    return table

def _parse_table_to_df(table: BeautifulSoup) -> Tuple[pd.DataFrame, list]:
    ths = table.select("thead th")
    headers = [(th.get("data-stat") or th.get("data-col-id") or th.get_text(strip=True)).strip() for th in ths]
    rows = []
    for tr in table.select("tbody tr"):
        tds = tr.select("td")
        if not tds: continue
        cells = [td.get_text(strip=True) for td in tds]
        if len(cells) < len(headers): cells += [""]*(len(headers)-len(cells))
        rows.append(cells[:len(headers)])
    df = pd.DataFrame(rows, columns=headers)
    # player_url from first link
    urls = []
    for tr in table.select("tbody tr"):
        a = tr.select_one("td a[href]")
        urls.append(a.get("href") if a else "")
    if len(urls)==len(df): df["player_url"] = urls
    return df, headers

def _coerce_numeric(df: pd.DataFrame, cols: list) -> pd.DataFrame:
    for c in cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c].astype(str).str.replace(r'[^0-9\.\-]','', regex=True), errors="coerce")
    return df

def parse_hitters_html(html: str) -> pd.DataFrame:
    soup = BeautifulSoup(html, "lxml")
    timeframe = _detect_timeframe(soup)
    table = _extract_grid_table(soup, "hitters")
    df, _ = _parse_table_to_df(table)
    ren = {c: _map_header(c, HITTER_MAP) for c in df.columns if _map_header(c, HITTER_MAP)}
    df = df.rename(columns=ren)
    df = _coerce_numeric(df, ["age","eta","fv","hit","game_power","raw_power","run","field","throw"])
    if "pos" in df.columns: df["pos"] = df["pos"].str.replace(r"\s+","", regex=True).str.upper()
    df["grade_timeframe"] = timeframe
    cols = [c for c in KEEP_HITTERS if c in df.columns] + [c for c in df.columns if c not in KEEP_HITTERS]
    return df[cols].dropna(how="all")

def parse_pitchers_html(html: str) -> pd.DataFrame:
    soup = BeautifulSoup(html, "lxml")
    timeframe = _detect_timeframe(soup)
    table = _extract_grid_table(soup, "pitchers")
    df, _ = _parse_table_to_df(table)
    ren = {c: _map_header(c, PITCHER_MAP) for c in df.columns if _map_header(c, PITCHER_MAP)}
    df = df.rename(columns=ren)
    df = _coerce_numeric(df, ["age","eta","fv","fb","sl","cb","ch","ct","si","cmd","role"])
    if "pos" in df.columns: df["pos"] = df["pos"].str.replace(r"\s+","", regex=True).str.upper()
    df["grade_timeframe"] = timeframe
    cols = [c for c in KEEP_PITCHERS if c in df.columns] + [c for c in df.columns if c not in KEEP_PITCHERS]
    return df[cols].dropna(how="all")

# ---------- (Optional) team enrichment via Summary tab if scouting table lacks team ----------
def make_summary_url(url: str) -> Optional[str]:
    if "scouting-position" in url:  return url.replace("scouting-position", "summary")
    if "scouting-pitching" in url:  return url.replace("scouting-pitching", "summary")
    return None

def parse_summary_for_team(html: str) -> pd.DataFrame:
    soup = BeautifulSoup(html, "lxml")
    table = soup.select_one(".fg-data-grid.table-type table")
    if not table: return pd.DataFrame()
    df, _ = _parse_table_to_df(table)
    # try to map name + team
    rename_map = {}
    for c in df.columns:
        if _map_header(c, {"name":{"name"}}): rename_map[c]="name"
        if _map_header(c, {"team":{"team","org","organization"}}): rename_map[c]="team"
        if _norm(c) == "org": rename_map[c]="team"
    df = df.rename(columns=rename_map)
    keep = [x for x in ["name","team"] if x in df.columns]
    return df[keep]

def enrich_team_if_missing(df: pd.DataFrame, url: str) -> pd.DataFrame:
    if "team" in df.columns and df["team"].notna().any():
        return df
    s_url = make_summary_url(url)
    if not s_url: return df
    try:
        html = fetch_with_backoff(s_url)
        s = parse_summary_for_team(html)
        if s.empty: return df
        merged = df.merge(s, on="name", how="left", suffixes=("","_sum"))
        if "team" in merged.columns and "team_sum" in merged.columns:
            merged["team"] = merged["team"].where(merged["team"].notna() & (merged["team"]!=""), merged["team_sum"])
            merged.drop(columns=["team_sum"], inplace=True)
        return merged
    except Exception:
        return df

# ---------- Team filtering ----------
def filter_by_team_code(df: pd.DataFrame, desired_code: str) -> pd.DataFrame:
    if not desired_code or "team" not in df.columns:
        return df
    def to_code(x):
        if pd.isna(x): return None
        s = str(x).strip().upper()
        if len(s) == 3 and s in CODE_SET: return s
        return NAME_TO_CODE.get(s, None)
    codes = df["team"].apply(to_code)
    return df.loc[codes == desired_code].reset_index(drop=True)

# ---------- URL builder with fallbacks (org-aware) ----------
def build_url_list(choice: str, team_code: Optional[str]) -> List[str]:
    code = (team_code or "").lower()
    urls = []
    if choice == "bat":
        if team_code:
            urls += [
                f"https://www.fangraphs.com/prospects/the-board/2025-in-season-prospect-list/scouting-position?org={code}",
                f"https://www.fangraphs.com/prospects/the-board/2025-prospect-list/scouting-position?org={code}",
                f"https://www.fangraphs.com/prospects/the-board?org={code}&pos=bat",
            ]
        else:
            urls += [
                "https://www.fangraphs.com/prospects/the-board/2025-in-season-prospect-list/scouting-position?pos=bat",
                "https://www.fangraphs.com/prospects/the-board/2025-prospect-list/scouting-position?pos=bat",
                "https://www.fangraphs.com/prospects/the-board?pos=bat",
            ]
    else:
        if team_code:
            urls += [
                f"https://www.fangraphs.com/prospects/the-board/2025-in-season-prospect-list/scouting-pitching?org={code}",
                f"https://www.fangraphs.com/prospects/the-board/2025-prospect-list/scouting-pitching?org={code}",
                f"https://www.fangraphs.com/prospects/the-board?org={code}&pos=pit",
            ]
        else:
            urls += [
                "https://www.fangraphs.com/prospects/the-board/2025-in-season-prospect-list/scouting-pitching?pos=pit",
                "https://www.fangraphs.com/prospects/the-board/2025-prospect-list/scouting-pitching?pos=pit",
                "https://www.fangraphs.com/prospects/the-board?pos=pit",
            ]
    return urls

def fetch_parse_first_working(urls: List[str], choice: str) -> Tuple[pd.DataFrame, str]:
    last_err = None
    for u in urls:
        try:
            html = fetch_with_backoff(u)
            df = parse_hitters_html(html) if choice == "bat" else parse_pitchers_html(html)
            if len(df) > 0:
                return df, u
        except Exception as e:
            last_err = e
            continue
    raise RuntimeError(f"Could not fetch/parse any candidate URLs. Last error: {last_err}")

# ---------------- CLI ----------------
def main():
    ap = argparse.ArgumentParser(description="Scrape FanGraphs The Board prospects (hitters/pitchers), optional org filter.")
    ap.add_argument("--pos", choices=["bat","pitch"], help="Hitters (bat) or Pitchers (pitch). If omitted, you will be prompted.")
    ap.add_argument("--team", help="Optional 3-letter MLB team code (e.g., BOS). If omitted, you will be prompted.")
    ap.add_argument("--outdir", default="data", help="Output directory (default: data)")
    args = ap.parse_args()

    choice = args.pos
    if not choice:
        raw = input("Type 'bat' for hitters or 'pitch' for pitchers: ").strip().lower()
        if raw in {"bat","bats","batters","hit","hitter","hitters"}: choice = "bat"
        elif raw in {"pit","pitch","pitcher","pitchers"}: choice = "pitch"
        else: raise SystemExit("Invalid input for pos.")

    team_code = (args.team or input("Optional: 3-letter MLB team code (e.g., BOS). Press Enter for ALL teams: ").strip().upper())
    if team_code and not re.match(r"^[A-Z]{3}$", team_code):
        print(f"[warn] '{team_code}' isn't a 3-letter code. Ignoring team filter.")
        team_code = ""

    candidates = build_url_list(choice, team_code if team_code else None)
    df, used_url = fetch_parse_first_working(candidates, choice)

    # If user requested a team filter but the grid doesn't expose org, try enriching from Summary
    if team_code and ("team" not in df.columns or df["team"].isna().all()):
        df = enrich_team_if_missing(df, used_url)

    if team_code:
        before = len(df)
        df = filter_by_team_code(df, team_code)
        print(f"[info] Team filter '{team_code}': kept {len(df)} of {before} rows.")

    # Trend score + QA
    df["trend_score"] = build_trend_score(df)  # rounded to 3 decimals
    qa = validate_dataframe(df)

    base = f"prospects_core_{choice}" + (f"_{team_code}" if team_code else "")
    export_outputs(df, qa, source_url=used_url, out_dir=args.outdir, base_name=base)
    print("[done]")

if __name__ == "__main__":
    main()