"""Artwork feedback for the Calm Gallery. Stored as an append-only CSV in outputs/.

Responses describe the viewing experience the artwork gave the person. They are not
measures of any therapeutic effect.
"""
import csv
from datetime import datetime, timezone
import pandas as pd
from config import FEEDBACK

QUESTION = "How would you describe this artwork's viewing experience?"

# Label -> plain definition shown to the user. "Calming" replaces "Peaceful" to avoid
# confusion with the Peaceful mood; this is a deliberate change to the earlier spec.
RESPONSES = {
    "Calming": "The artwork gives me a calm, unhurried feeling.",
    "Enjoyable": "I enjoyed looking at this artwork.",
    "Interesting": "The artwork caught my attention.",
    "Inspiring": "The artwork gave me something to think about.",
    "Neutral": "I don't have a particular impression.",
}

_FIELDS = ["timestamp_utc", "object_id", "mood", "response"]


def save(object_id, mood: str, response: str) -> None:
    if response not in RESPONSES:
        raise ValueError(f"Unknown response: {response}")
    FEEDBACK.parent.mkdir(exist_ok=True)
    new = not FEEDBACK.exists()
    with open(FEEDBACK, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(_FIELDS)
        w.writerow([datetime.now(timezone.utc).isoformat(timespec="seconds"), int(object_id), mood, response])


def load() -> pd.DataFrame:
    if not FEEDBACK.exists():
        return pd.DataFrame(columns=_FIELDS)
    return pd.read_csv(FEEDBACK)
