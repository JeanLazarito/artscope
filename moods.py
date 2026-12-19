"""Mood definitions and tag matching.

Moods describe a viewing experience, not a psychological state. The keywords are
starting assumptions that the evaluation (evaluate.py --mood-sheet and human ratings)
is designed to test. Each keyword must match a whole tag in the Met `Tags` column.
"""
import pandas as pd

MOODS = {
    "Calm": {
        "icon": "quill_calm",
        "color": "#5C5011",
        "text": "#EBD48F",
        "button": "#EBD48F",
        "button_text": "#421A05",
        "description": "I want something peaceful and relaxing.",
        "keywords": ["Seas", "Rivers", "Lakes", "Clouds", "Sky", "Landscapes", "Mountains"],
    },
    "Peaceful": {
        "icon": "forest_peaceful",
        "color": "#8A7424",
        "text": "#421A05",
        "button": "#421A05",
        "button_text": "#EBD48F",
        "description": "I want something serene and rural.",
        "keywords": ["Gardens", "Trees", "Parks", "Farms", "Houses"],
    },
    "Comforting": {
        "icon": "lamp_comforting",
        "color": "#A43108",
        "text": "#EBD48F",
        "button": "#D59F3F",
        "button_text": "#421A05",
        "description": "I want something warm and familiar.",
        "keywords": ["Children", "Infants", "Dogs", "Family"],
    },
    "Reflective": {
        "icon": "thought",
        "color": "#CF6811",
        "text": "#421A05",
        "button": "#5C5011",
        "button_text": "#FFF7EE",
        "description": "I want something meaningful and thought-provoking.",
        "keywords": ["Death", "Allegory", "Saints", "Christ", "Crucifixion", "Cross",
                     "Buddhism", "Buddha", "Bodhisattvas"],
    },
    "Uplifting": {
        "icon": "sparkles",
        "color": "#421A05",
        "text": "#EBD48F",
        "button": "#CF6811",
        "button_text": "#FFF7EE",
        "description": "I want something bright and joyful.",
        "keywords": ["Music", "Dancing", "Dancers", "Birds", "Flowers"],
    },
    "Dramatic": {
        "icon": "drama",
        "color": "#D59F3F",
        "text": "#421A05",
        "button": "#A43108",
        "button_text": "#FFF7EE",
        "description": "I want something bold and intense.",
        "keywords": ["Storms", "Shipwrecks", "Battles", "Fire"],
    },
    "Wistful": {
        "icon": "moon-fog",
        "color": "#EBD48F",
        "text": "#421A05",
        "button": "#8A7424",
        "button_text": "#FFF7EE",
        "description": "I want something quiet and nostalgic.",
        "keywords": ["Ruins", "Night", "Rain", "Winter"],
    },
}

# Normalised keyword sets, lower-case for whole-tag comparison.
_KW = {m: {k.lower() for k in v["keywords"]} for m, v in MOODS.items()}


def tag_list(pipe_tags) -> list[str]:
    """Split the Met's pipe-separated Tags string into clean tags."""
    if not isinstance(pipe_tags, str) or not pipe_tags.strip():
        return []
    return [t.strip() for t in pipe_tags.split("|") if t.strip()]


def matched_keywords(pipe_tags, mood: str) -> list[str]:
    """Mood keywords (in their canonical spelling) found as whole tags on one artwork."""
    tags = {t.lower(): t for t in tag_list(pipe_tags)}
    return [k for k in MOODS[mood]["keywords"] if k.lower() in tags]


def mood_mask(df: pd.DataFrame, mood: str) -> pd.Series:
    """Boolean mask of artworks carrying at least one keyword for the mood."""
    kws = _KW[mood]
    return df["tags"].apply(lambda t: any(x.lower() in kws for x in tag_list(t)))


def explain(pipe_tags, mood: str) -> str:
    """Plain-English reason shown with each recommendation."""
    found = matched_keywords(pipe_tags, mood)
    if found:
        return f"Tagged {', '.join(found[:3]).lower()}, which fit the {mood} preference."
    return f"Close to the {mood} picks on overall subject, medium and classification."


def mood_coverage(df: pd.DataFrame) -> pd.DataFrame:
    """How many artworks in the model each mood can reach."""
    rows = []
    any_mood = pd.Series(False, index=df.index)
    for m in MOODS:
        mask = mood_mask(df, m)
        any_mood |= mask
        rows.append({"mood": m, "artworks": int(mask.sum()), "share": round(mask.mean(), 3)})
    rows.append({"mood": "any mood", "artworks": int(any_mood.sum()), "share": round(any_mood.mean(), 3)})
    return pd.DataFrame(rows)
