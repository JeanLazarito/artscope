# ArtScope

A museum collection explorer and artwork recommender built on the Metropolitan Museum of Art's
Open Access CSV. It has three parts:

- **Similar Artworks:** pick one artwork and find others with similar titles, tags, media and classification (TF-IDF + cosine similarity).
- **Mood Discovery:** choose a viewing experience (Calm, Peaceful, Comforting, Reflective, Uplifting, Dramatic, Wistful) and see artworks that fit it. The **Calm Gallery** mode shows them one at a time, with optional feedback.
- **Artwork DNA and Collection Insights:** explore one artwork's characteristics, and the collection's statistics, mood coverage and evaluation results.

Mood keywords are starting assumptions, not established psychological relationships. The evaluation
tests them with people (see below).

## Setup

1. `pip install -r requirements.txt`
2. Put `MetObjects.csv` in `data/raw/` (from the Met's Open Access repository).
3. `python prepare.py`         # department quotas, candidates.csv (offline)
4. `python fetch_images.py`    # image URLs from the Met API (needs internet; resumable)
5. `python build.py`           # TF-IDF features + model artifact
6. `python evaluate.py`        # similarity results vs random and same-department baselines
7. `python evaluate.py --mood-sheet`   # blind rating sheet for Mood Discovery
8. `streamlit run app.py`
9. `python -m pytest tests -q`        # engine test suite (optional, no browser needed)

**Current status:** the v11 configuration includes Asian Art, but the image file has not been fetched for its candidates yet, so a build made now contains only European Paintings and Drawings and Prints (5,758 records). Run step 4 for the Asian Art candidates, then steps 3 to 5 again.

Re-run steps 3 to 5 whenever `config.py` changes. Step 4 only fetches images that are not cached yet.

## Configuration

- `config.py`: `DEPARTMENTS` sets the department mix and quotas. European Paintings takes all available objects,
  and Drawings and Prints and Asian Art take 3,800 each. Quotas are targets, not guarantees, because some objects have no image.
- `moods.py`: the seven moods and their keywords. Each keyword must match a whole tag in the Met's `Tags` column.
  `python -c "from moods import mood_coverage; import joblib; print(mood_coverage(joblib.load('models/artscope.joblib')['df']))"`
  shows how many artworks each mood reaches.
- `feedback.py`: feedback options. Responses are stored in `outputs/feedback.csv`.

## Tests

`tests/test_app.py` is the engine test suite (29 tests) and uses Streamlit's AppTest harness. It covers the mood definitions, whole-tag matching, the recommender, the feedback rules, every page, and the mood and Calm Gallery flows. Feedback writes go to a temporary file, so `outputs/feedback.csv` is not changed by a test run.

The browser tests (89 cases in the latest run, including the 29 engine tests) and the concurrent-session stress test are in the separate `artscope_selenium` project. See its README for setup and commands. Stress test results are in QA_Stress_Test_Report.docx.

## Evaluation

- **Similar Artworks:** `evaluate.py` compares the model against random and same-department baselines, using artist, culture and century as signals that the model never sees.
- **Mood Discovery:** keyword matching is circular here, because mood results come only from artworks that carry a mood keyword, so keyword precision is always 100%. The primary measure is human judgement. `evaluate.py --mood-sheet` writes a blind sheet that mixes the model's ranked results with two random baselines. Raters score each artwork 0 (no fit), 1 (somewhat) or 2 (clearly fits) without seeing the source. Score the completed sheet with `python evaluate.py --score-mood outputs/mood_eval_sheet.csv`. Measure agreement between two raters with Cohen's kappa.
- `python evaluate.py --k 5` gives Precision@5. The mood sheet for v11 has 838 rows; the Dramatic pool has only 38 artworks, so its model source contributes 38 rows.
- Feedback in the Calm Gallery describes personal viewing experience. It is not evidence of any therapeutic effect.

ArtScope is an artwork discovery and appreciation platform. Its recommendations are based on artwork characteristics and personal preferences. It is not a substitute for professional mental health care.