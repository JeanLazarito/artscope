from pathlib import Path

ROOT = Path(__file__).parent
RAW_CSV = ROOT / "data" / "raw" / "MetObjects.csv"      # put the Met CSV here
CANDIDATES = ROOT / "data" / "candidates.csv"
IMAGES = ROOT / "data" / "images.jsonl"
ARTIFACT = ROOT / "models" / "artscope.joblib"
OUTPUTS = ROOT / "outputs"
LOGO = ROOT / "static" / "logo.png"          # browser tab icon
FEEDBACK = OUTPUTS / "feedback.csv"

# Department -> number of records in the final dataset.
# None = take every public-domain object in that department that has an image.
# Quotas are targets, not guarantees: European Paintings has only ~2,367 public-domain objects.
DEPARTMENTS = {
    "European Paintings": None,
    "Drawings and Prints": 3_800,
    "Asian Art": 3_800,
}
OVERSAMPLE = 1.3        # prepare.py fetches extra candidates because some objects have no image
SEED = 42

# Relative weight of each metadata field in the TF-IDF feature matrix.
# artist / culture / period are deliberately NOT features: they are evaluation signals.
FIELD_WEIGHTS = {"title": 1.0, "tags": 1.5, "medium": 1.0, "classification": 0.7}

API_URL = "https://collectionapi.metmuseum.org/public/collection/v1/objects/{}"
