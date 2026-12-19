"""Collection Insights: statistics, mood coverage, feedback summary, and evaluation results."""
import pandas as pd
import streamlit as st
import feedback
from common import get_rec
from config import OUTPUTS
from moods import mood_coverage

# ArtScope palette. Charts use the mid-tones so bars stay visible on a light background.
OLIVE, OCHRE, RUST, ORANGE, ESPRESSO, GOLD, STRAW = (
    "#5C5011", "#8A7424", "#A43108", "#CF6811", "#421A05", "#D59F3F", "#EBD48F")
PRIMARY, SECONDARY, TERTIARY, QUATERNARY = RUST, ORANGE, OCHRE, GOLD


def render():
    rec = get_rec()
    df = rec.df

    m1, m2, m3 = st.columns(3)
    m1.metric("Artworks", f"{len(df):,}")
    m2.metric("Artists", f"{df['artist'].replace('', pd.NA).nunique():,}")
    m3.metric("Departments", f"{df['department'].nunique()}")

    left, right = st.columns(2, gap="large")
    with left:
        st.write("Artworks by department")
        st.bar_chart(df["department"].value_counts(), color=PRIMARY)
    with right:
        st.write("Artworks per century")
        st.bar_chart(df["century"].dropna().astype(int).value_counts().sort_index(), color=SECONDARY)

    st.write("How complete is each field?")
    completeness = {c: (df[c].astype(str) != "").mean() for c in
                    ["title", "artist", "culture", "medium", "classification", "tags"]}
    st.bar_chart(pd.Series(completeness, name="share filled"), color=TERTIARY)

    st.write("Most common classifications")
    st.bar_chart(df["classification"].replace("", "Unclassified").value_counts().head(15), color=QUATERNARY)

    st.divider()
    st.subheader("Mood coverage")
    st.write("How many artworks in the model each mood can reach. Moods with few artworks give small, "
             "less varied Mood Discovery results.")
    st.dataframe(mood_coverage(df), hide_index=True, width="stretch")

    st.subheader("Calm Gallery feedback")
    fb = feedback.load()
    if fb.empty:
        st.info("No feedback yet. Responses appear here after people use the Calm Gallery.")
    else:
        st.write(f"{len(fb):,} responses so far.")
        table = (fb.groupby(["mood", "response"]).size().unstack(fill_value=0)
                 .reindex(columns=list(feedback.RESPONSES), fill_value=0))
        st.dataframe(table, width="stretch")
        st.caption("Responses describe personal viewing experience. They are not evidence of any "
                   "therapeutic effect.")

    st.divider()
    st.subheader("How well the model performs")
    f = OUTPUTS / "eval_results.csv"
    if f.exists():
        st.write("Share of recommendations that match the original artwork on artist, culture or century. "
                 "The model never sees these fields, so the test is fair.")
        st.dataframe(pd.read_csv(f), width="stretch")
    else:
        st.info("No similarity results yet. Run `python evaluate.py`.")
    st.write("Mood Discovery is rated by people, not by its keywords. Run `python evaluate.py --mood-sheet` "
             "to create a blind rating sheet, then `python evaluate.py --score-mood <file>` after rating.")
