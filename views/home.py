import streamlit as st
import ui
from common import get_rec


def render():
    rec = get_rec()
    df = rec.df
    st.title("ArtScope")
    st.write(
        "ArtScope helps you explore a museum collection through its metadata. "
        "Pick an artwork and see what it resembles, pick a mood and see what fits it, "
        "or browse the collection by its own statistics."
    )
    c1, c2, c3 = st.columns(3)
    with c1:
        st.subheader("Similar Artworks")
        st.write("Start from one artwork and find others with similar titles, tags, media and classification.")
    with c2:
        st.subheader("Mood Discovery")
        st.write("Choose a viewing experience and get artworks that fit it. "
                 "Open the Calm Gallery to look at them one at a time.")
    with c3:
        st.subheader("Artwork DNA")
        st.write("Read one artwork's characteristics and see which moods it fits.")
    st.write("")
    st.metric("Artworks in the archive", f"{len(df):,}")
    st.html(ui.strip(df.sample(6, random_state=7)))
