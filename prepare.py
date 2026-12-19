"""Step 1: load the Met CSV, filter, clean, and pick candidate records."""
import numpy as np
import pandas as pd
from config import *

RENAME = {
    "Object ID": "object_id", "Object Number": "object_number",
    "Is Public Domain": "is_public_domain", "Department": "department",
    "Object Name": "object_name", "Title": "title", "Culture": "culture",
    "Period": "period", "Artist Display Name": "artist",
    "Object Date": "date_text", "Object Begin Date": "begin",
    "Object End Date": "end", "Medium": "medium",
    "Classification": "classification", "Tags": "tags", "Link Resource": "met_url",
}
TEXT = ["department", "object_name", "title", "culture", "period", "artist",
        "date_text", "medium", "classification", "tags", "met_url", "object_number"]


def select_candidates(df: pd.DataFrame, quotas: dict) -> pd.DataFrame:
    """Take each department's quota (None = all rows). Sampling is reproducible via SEED."""
    parts = []
    for dept, n in quotas.items():
        sub = df[df["department"] == dept]
        if n is not None and len(sub) > n:
            sub = sub.sample(n, random_state=SEED)
        parts.append(sub)
    return pd.concat(parts, ignore_index=True)


def clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns=RENAME)
    for c in TEXT:
        df[c] = df[c].fillna("").astype(str).str.strip()
    df["is_public_domain"] = df["is_public_domain"].astype(str).str.lower().eq("true")
    df["artist"] = df["artist"].str.split("|").str[0].str.strip()      # primary artist only
    df["title"] = df["title"].where(df["title"] != "", df["object_name"])
    # numeric date range -> midpoint year -> century (1850 -> 19)
    b = pd.to_numeric(df["begin"], errors="coerce")
    e = pd.to_numeric(df["end"], errors="coerce")
    mid = (b + e) / 2
    mid = mid.where(~((b == 0) & (e == 0)) & (mid > 0))
    df["year_mid"] = mid
    df["century"] = np.ceil(mid / 100)
    missing = df["met_url"] == ""
    df.loc[missing, "met_url"] = "https://www.metmuseum.org/art/collection/search/" + df.loc[missing, "object_id"].astype(str)
    return df


if __name__ == "__main__":
    df = pd.read_csv(RAW_CSV, usecols=lambda c: c in RENAME, low_memory=False)
    print(f"Raw rows: {len(df):,}")
    df = clean(df)
    pd_only = df[df["is_public_domain"]]
    print(f"Public domain rows: {len(pd_only):,}")
    print("\nPublic-domain objects per target department:")
    for d in DEPARTMENTS:
        print(f"  {d:<25} {(pd_only['department'] == d).sum():,}")
    pool = pd_only[pd_only["department"].isin(DEPARTMENTS)]
    # Oversample quotas so that some objects lacking an image can be dropped later in build.py.
    over = {d: (None if n is None else int(n * OVERSAMPLE)) for d, n in DEPARTMENTS.items()}
    cand = select_candidates(pool, over)
    cand.to_csv(CANDIDATES, index=False)
    print(f"\nSaved {len(cand):,} candidates -> {CANDIDATES}")
    print(cand["department"].value_counts().to_string())
    print("\nField coverage (% non-empty):")
    for c in ["title", "artist", "culture", "period", "medium", "classification", "tags"]:
        print(f"  {c:<15} {(cand[c] != '').mean():.1%}")
    print(f"  {'century':<15} {cand['century'].notna().mean():.1%}")
