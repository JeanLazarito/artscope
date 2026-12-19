"""Step 3: merge images, apply department quotas, build TF-IDF features, save the model artifact."""
import joblib
import pandas as pd
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize
from config import *
from prepare import select_candidates

# Which dataframe column each weighted field is vectorised from.
# Tags stay pipe-separated in `tags` (mood matching needs them); `tags_text` is the TF-IDF view.
FIELD_COLUMNS = {"title": "title", "tags": "tags_text", "medium": "medium", "classification": "classification"}


def make_vectorizers():
    return {
        "title": TfidfVectorizer(ngram_range=(1, 2), min_df=2, stop_words="english", sublinear_tf=True),
        "tags": TfidfVectorizer(min_df=2, sublinear_tf=True),
        "medium": TfidfVectorizer(ngram_range=(1, 2), min_df=2, stop_words="english", sublinear_tf=True),
        "classification": TfidfVectorizer(min_df=1, sublinear_tf=True),
    }


if __name__ == "__main__":
    text_cols = ["title", "artist", "culture", "period", "medium", "classification",
                 "tags", "date_text", "object_name", "department", "met_url"]
    cand = pd.read_csv(CANDIDATES).fillna({c: "" for c in text_cols})   # numeric columns keep NaN
    imgs = pd.read_json(IMAGES, lines=True).drop_duplicates("object_id", keep="last")
    df = cand.merge(imgs, on="object_id", how="inner")
    df = df[df["image"].fillna("") != ""]
    print(f"{len(df):,} candidates have an image")

    quotas = {d: n for d, n in DEPARTMENTS.items()}
    df = select_candidates(df, quotas)
    df["tags"] = df["tags"].fillna("")
    assert df["century"].dtype.kind == "f", "century must be numeric"
    df["tags_text"] = df["tags"].str.replace("|", " ", regex=False)
    print(f"Final dataset: {len(df):,} records")
    print(df["department"].value_counts().to_string())

    vecs, blocks = make_vectorizers(), []
    for field, vec in vecs.items():
        m = vec.fit_transform(df[FIELD_COLUMNS[field]])
        print(f"  {field:<15} vocab={m.shape[1]:>6}  non-empty rows={(m.getnnz(axis=1) > 0).mean():.1%}")
        blocks.append(FIELD_WEIGHTS[field] * m)
    X = normalize(hstack(blocks).tocsr())            # unit rows -> dot product = cosine similarity

    ARTIFACT.parent.mkdir(exist_ok=True)
    joblib.dump({"df": df.reset_index(drop=True), "X": X, "vectorizers": vecs}, ARTIFACT)
    print(f"Saved model -> {ARTIFACT}")
