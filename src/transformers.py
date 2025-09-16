# src/transformers.py
import os
import pandas as pd

# ---------- Trend score (rounded to thousandth) ----------
def zscore(series: pd.Series) -> pd.Series:
    s = pd.to_numeric(series, errors="coerce")
    mu, sd = s.mean(), s.std(ddof=0)
    if pd.isna(sd) or sd == 0:
        return pd.Series([0.0]*len(s), index=s.index)
    return (s - mu) / sd

def minmax_0_100(series: pd.Series) -> pd.Series:
    s = pd.to_numeric(series, errors="coerce")
    mn, mx = s.min(), s.max()
    if pd.isna(mn) or pd.isna(mx) or mx == mn:
        return pd.Series([50.0]*len(s), index=s.index)  # flat → midpoint
    return (s - mn) / (mx - mn) * 100.0

def build_trend_score(df: pd.DataFrame) -> pd.Series:
    """
    Weighted, standardized blend (hitters vs pitchers) → min-max to 0–100, rounded to 3 decimals.
    """
    is_hitters = any(c in df.columns for c in ["hit","game_power","raw_power","run","field","throw"])
    if is_hitters:
        cols_wts = [("fv",2.0),("hit",1.6),("game_power",1.4),("raw_power",1.0),("run",0.8),("field",0.6)]
    else:
        cols_wts = [("fv",2.0),("fb",1.2),("sl",1.0),("cb",0.8),("ch",0.8),("cmd",1.2),("role",1.0)]
    comp = pd.Series(0.0, index=df.index)
    total_w = 0.0
    for col, w in cols_wts:
        if col in df.columns:
            comp = comp.add(zscore(df[col]).fillna(0.0) * w, fill_value=0.0)
            total_w += w
    if total_w == 0:
        return pd.Series([50.0]*len(df), index=df.index)
    comp = comp / total_w
    return minmax_0_100(comp).round(3)

# ---------- Utilities for clean output ----------
def coalesce_duplicate_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    If a column name appears multiple times, keep the first non-null across duplicates and drop extras.
    Ensures unique columns (needed for JSON orient='records').
    """
    new_cols = {}
    for col in pd.unique(df.columns):
        sub = df.loc[:, df.columns == col]
        if sub.shape[1] == 1:
            new_cols[col] = sub.iloc[:, 0]
        else:
            s = sub.iloc[:, 0]
            for j in range(1, sub.shape[1]):
                s = s.combine_first(sub.iloc[:, j])
            new_cols[col] = s
    return pd.DataFrame(new_cols)

def append_metadata_rows(df: pd.DataFrame, source_url: str, scraped_at: str) -> pd.DataFrame:
    """
    Append two rows at the bottom carrying metadata (source_url, scraped_at),
    without adding those fields to every row.
    """
    df = df.copy()
    if "meta_key" not in df.columns:
        df["meta_key"] = ""
    if "meta_value" not in df.columns:
        df["meta_value"] = ""
    meta = pd.DataFrame(
        [{"meta_key": "source_url", "meta_value": source_url},
         {"meta_key": "scraped_at", "meta_value": scraped_at}],
        columns=["meta_key","meta_value"]
    )
    meta = meta.reindex(columns=df.columns, fill_value="")
    return pd.concat([df, meta], ignore_index=True)

def export_outputs(df: pd.DataFrame, qa: pd.DataFrame, source_url: str, out_dir: str="data", base_name: str="prospects_core"):
    """
    Writes:
      - data/<base_name>.csv
      - data/<base_name>.json
      - data/<base_name>_qa_report.csv
    """
    os.makedirs(out_dir, exist_ok=True)
    scraped_at = pd.Timestamp.utcnow().isoformat()
    df = append_metadata_rows(df, source_url=source_url, scraped_at=scraped_at)
    df = coalesce_duplicate_columns(df)

    csv_path  = os.path.join(out_dir, f"{base_name}.csv")
    json_path = os.path.join(out_dir, f"{base_name}.json")
    qa_path   = os.path.join(out_dir, f"{base_name}_qa_report.csv")

    df.to_csv(csv_path, index=False)
    df.to_json(json_path, orient="records", indent=2)
    qa.to_csv(qa_path, index=False)

    print(f"[ok] data -> {csv_path} & {json_path}")
    print(f"[ok] QA   -> {qa_path}")
