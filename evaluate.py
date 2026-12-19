"""Step 4: evaluation. Quantitative (vs baselines) + manual rating sheet."""
import argparse
import numpy as np
import pandas as pd
from config import *
from recommender import Recommender
from moods import MOODS

BAD = {"", "nan", "none", "unknown"}


def key(series):
    s = series.astype(str).str.strip().str.lower()
    return s.where(~s.isin(BAD))


def quantitative(rec, n_queries=500, k=10):
    df, rng = rec.df, np.random.default_rng(SEED)
    keys = {"artist": key(df["artist"]), "culture": key(df["culture"]), "century": key(df["century"])}
    dept_groups = df.groupby("department").indices
    queries = rng.choice(len(df), size=min(n_queries, len(df)), replace=False)
    rows = []
    for i in queries:
        methods = {
            "model (TF-IDF)": rec.recommend(i, k).index.to_numpy(),
            "baseline: random": rng.choice(np.delete(np.arange(len(df)), i), k, replace=False),
            "baseline: same department": rng.choice(
                [j for j in dept_groups[df.at[i, "department"]] if j != i], k, replace=False),
        }
        for name, recs in methods.items():
            for sig, ks in keys.items():
                if pd.isna(ks.iloc[i]):
                    continue
                rows.append((name, sig, (ks.iloc[recs] == ks.iloc[i]).mean()))
    res = pd.DataFrame(rows, columns=["method", "signal", "precision"])
    table = res.pivot_table(index="method", columns="signal", values="precision", aggfunc="mean").round(3)
    cover = {s: f"{ks.notna().mean():.0%}" for s, ks in keys.items()}
    print(f"\nPrecision@{k} over {len(queries)} random queries (queries lacking the signal are skipped)")
    print(table.to_string())
    print("Signal coverage in dataset:", cover)
    OUTPUTS.mkdir(exist_ok=True)
    table.to_csv(OUTPUTS / "eval_results.csv")


def manual_sheet(rec, n=30, k=5):
    rng = np.random.default_rng(SEED + 1)
    rows = []
    for qi, i in enumerate(rng.choice(len(rec.df), n, replace=False), 1):
        for rank, (_, r) in enumerate(rec.recommend(i, k).iterrows(), 1):
            rows.append({"query_id": qi, "query_title": rec.df.at[i, "title"],
                         "query_artist": rec.df.at[i, "artist"], "rank": rank,
                         "rec_title": r["title"], "rec_artist": r["artist"], "rating": ""})
    OUTPUTS.mkdir(exist_ok=True)
    path = OUTPUTS / "manual_eval_sheet.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    print(f"Wrote {path}. Fill 'rating': 0 = unrelated, 1 = somewhat related, 2 = clearly relevant.")


def score_manual(path):
    d = pd.read_csv(path)
    d["rating"] = pd.to_numeric(d["rating"], errors="coerce")
    d = d.dropna(subset=["rating"])
    print(f"{len(d)} ratings | mean rating {d['rating'].mean():.2f}/2 | "
          f"relevant (>=1): {(d['rating'] >= 1).mean():.1%} | clearly relevant (2): {(d['rating'] == 2).mean():.1%}")
    print(d.groupby("rank")["rating"].mean().round(2).rename("mean rating by rank").to_string())


# ------------------------------------------------------------ mood evaluation
MOOD_SOURCES = ["model (mood ranking)", "baseline: random from mood pool", "baseline: random from collection"]


def mood_sheet(rec, sessions=8, k=5):
    """Blind rating sheet: model ranks (in blocks of k per session) plus random baselines, shuffled together.

    Ratings: 0 = does not fit the mood, 1 = somewhat fits, 2 = clearly fits.
    Raters should judge the artwork against the mood description and ignore the `source` column.
    """
    rng = np.random.default_rng(SEED + 2)
    rows = []
    for mood in MOODS:
        pool = rec.mood_pool(mood)
        if len(pool) < k:
            print(f"  skipping {mood}: only {len(pool)} artworks in pool")
            continue
        ranked = rec.recommend_mood(mood, k * sessions).index.to_numpy()   # deterministic ranking
        for s in range(1, sessions + 1):
            block = ranked[(s - 1) * k: s * k]          # session 1 = the grid's top 5, then ranks 6-10, ...
            picks = {
                MOOD_SOURCES[0]: [(int(i), r) for r, i in enumerate(block, (s - 1) * k + 1)],
                MOOD_SOURCES[1]: [(int(i), None) for i in rng.choice(pool, k, replace=False)],
                MOOD_SOURCES[2]: [(int(i), None) for i in rng.choice(len(rec.df), k, replace=False)],
            }
            for src, items in picks.items():
                for i, rank in items:
                    r = rec.df.iloc[i]
                    rows.append({"mood": mood, "session": s, "source": src, "rank": rank or "",
                                 "object_id": r["object_id"], "title": r["title"], "artist": r["artist"],
                                 "medium": r["medium"], "tags": r["tags"].replace("|", ", "), "rating": ""})
    d = pd.DataFrame(rows).sample(frac=1, random_state=SEED).reset_index(drop=True)
    d.insert(0, "row_id", range(1, len(d) + 1))
    OUTPUTS.mkdir(exist_ok=True)
    path = OUTPUTS / "mood_eval_sheet.csv"
    d.to_csv(path, index=False)
    print(f"Wrote {path} ({len(d)} rows). Rate 0 = no fit, 1 = somewhat, 2 = clearly fits.")


def score_mood(path):
    d = pd.read_csv(path, keep_default_na=False)
    d["rating"] = pd.to_numeric(d["rating"], errors="coerce")
    d = d.dropna(subset=["rating"])
    print(f"{len(d)} ratings. Mean rating by source (0-2):")
    print(d.groupby("source")["rating"].agg(["mean", "count"]).round(2).to_string())
    print("\nShare rated 'clearly fits' (2) by mood and source:")
    t = d.assign(fit=d["rating"].eq(2)).pivot_table(index="mood", columns="source", values="fit", aggfunc="mean").round(3)
    print(t.to_string())
    print("\nAgreement is not computed here: export two raters' sheets and compare them with Cohen's kappa.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--k", type=int, default=10)
    p.add_argument("--manual-sheet", action="store_true", help="similar-artwork rating sheet")
    p.add_argument("--score-manual", metavar="CSV", help="score a completed similar-artwork sheet")
    p.add_argument("--mood-sheet", action="store_true", help="blind rating sheet for mood discovery")
    p.add_argument("--score-mood", metavar="CSV", help="score a completed mood sheet")
    a = p.parse_args()
    if a.score_mood:
        score_mood(a.score_mood)
    elif a.score_manual:
        score_manual(a.score_manual)
    elif a.mood_sheet:
        mood_sheet(Recommender.load())
    elif a.manual_sheet:
        manual_sheet(Recommender.load())
    else:
        quantitative(Recommender.load(), k=a.k)
