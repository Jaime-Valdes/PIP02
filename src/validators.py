# src/validators.py
import re
import pandas as pd

def validate_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Returns a QA report as a DataFrame with columns:
      row_index, column, value, issue
    Checks:
      - name present
      - age in 15..45 (if present)
      - FV / tool grades on 20–80 scale (if present)
      - POS contains reasonable characters
    """
    issues = []
    for i, row in df.iterrows():
        name = str(row.get("name","")).strip()
        if not name:
            issues.append((i,"name","", "Name is required"))
        age = row.get("age", None)
        if pd.notna(age):
            try:
                a = float(age)
                if not (15 <= a <= 45):
                    issues.append((i,"age",age,"Age out of expected range (15–45)"))
            except Exception:
                issues.append((i,"age",age,"Age not numeric"))
        for col in ["fv","hit","game_power","raw_power","run","field","throw",
                    "fb","sl","cb","ch","ct","si","cmd","role"]:
            if col in df.columns:
                val = row.get(col, None)
                if pd.notna(val):
                    try:
                        v = float(val)
                        if not (20 <= v <= 80):
                            issues.append((i,col,val,"Grade outside 20–80 scale"))
                    except Exception:
                        issues.append((i,col,val,"Grade not numeric"))
        pos = row.get("pos","")
        if isinstance(pos,str) and pos and not re.match(r"^[A-Z0-9/, -]+$", pos):
            issues.append((i,"pos",pos,"Non-standard POS format"))
    return pd.DataFrame(issues, columns=["row_index","column","value","issue"])