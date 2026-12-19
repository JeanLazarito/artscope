import joblib
import numpy as np
from config import ARTIFACT
from moods import mood_mask


class Recommender:
    def __init__(self, df, X):
        self.df = df.reset_index(drop=True)
        self.X = X.tocsr()
        self._mood_idx = {}

    @classmethod
    def load(cls, path=ARTIFACT):
        a = joblib.load(path)
        return cls(a["df"], a["X"])

    def scores(self, idx):
        return (self.X @ self.X[idx].T).toarray().ravel()

    def recommend(self, idx, k=10, exclude_same_artist=False):
        s = self.scores(idx)
        s[idx] = -1
        artist = self.df.at[idx, "artist"].strip().lower()
        if exclude_same_artist and artist:
            s[(self.df["artist"].str.strip().str.lower() == artist).to_numpy()] = -1
        k = min(k, len(s) - 1)
        top = np.argpartition(-s, k)[:k]
        top = top[np.argsort(-s[top])]
        out = self.df.iloc[top].copy()
        out["score"] = s[top]
        return out

    # ------------------------------------------------------------ mood discovery
    def mood_pool(self, mood):
        """Row indices of artworks carrying at least one keyword for the mood (cached)."""
        if mood not in self._mood_idx:
            self._mood_idx[mood] = np.flatnonzero(mood_mask(self.df, mood).to_numpy())
        return self._mood_idx[mood]

    def recommend_mood(self, mood, k=5):
        """Rank a mood's pool by cosine similarity to the pool's own TF-IDF centroid.

        The centroid is the average metadata profile of artworks that fit the mood, so
        the top results are the pool members most typical of it. Score is cosine similarity.
        """
        idx = self.mood_pool(mood)
        if len(idx) == 0:
            return self.df.iloc[[]].assign(score=[])
        centroid = np.asarray(self.X[idx].mean(axis=0)).ravel()
        norm = np.linalg.norm(centroid)
        if norm == 0:
            return self.df.iloc[[]].assign(score=[])
        s = self.X[idx] @ (centroid / norm)
        s = np.asarray(s).ravel()
        order = np.argsort(-s)[:k]
        out = self.df.iloc[idx[order]].copy()
        out["score"] = s[order]
        return out
