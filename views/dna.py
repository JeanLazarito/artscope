"""Artwork DNA: one artwork's characteristics, the moods it fits, and its nearest neighbours."""
import pandas as pd
import streamlit as st
from common import get_rec
import ui
from moods import MOODS, matched_keywords, tag_list


def render():
    rec = get_rec()
    df = rec.df

    q = st.text_input("Find an artwork by title or artist", placeholder="e.g. Monet, Hokusai, or a title")
    mask = pd.Series(True, index=df.index)
    if q:
        mask = (df["title"].str.contains(q, case=False, na=False) |
                df["artist"].str.contains(q, case=False, na=False))
    options = df[mask].index.tolist()[:300]
    if not options:
        st.warning("No artworks match that search.")
        return
    pick = st.selectbox(f"{int(mask.sum()):,} artworks match (showing up to 300)", options,
                        format_func=lambda i: f"{df.at[i, 'title'][:60]} · {df.at[i, 'artist'] or 'Unknown artist'}")
    a = df.loc[pick]

    left, right = st.columns([1, 1.2], gap="large")
    with left:
        st.image(a["image"], width="stretch")
        st.caption(f"{a['artist'] or 'Unknown artist'} · {a['date_text'] or 'Date not recorded'}")
        st.link_button("Open on the Met ↗", a["met_url"])
    with right:
        st.subheader(a["title"])
        st.write(f"**Department:** {a['department']}")
        st.write(f"**Classification:** {a['classification'] or 'Unclassified'}")
        st.write(f"**Object name:** {a['object_name'] or 'Not recorded'}")
        st.write(f"**Medium:** {a['medium'] or 'Not recorded'}")
        st.write(f"**Culture:** {a['culture'] or 'Not recorded'}")
        st.write(f"**Century:** {int(a['century']) if pd.notna(a['century']) else 'Unknown'}")

        st.markdown("**Tags**")
        tags = tag_list(a["tags"])
        st.write(" · ".join(tags) if tags else "No tags recorded.")

        st.markdown("**Moods this artwork fits**")
        fits = {m: matched_keywords(a["tags"], m) for m in MOODS}
        fits = {m: kws for m, kws in fits.items() if kws}
        if fits:
            for m, kws in fits.items():
                st.markdown(f"<span class='mood-inline'>{ui.icon_svg(MOODS[m]['icon'])}</span> "
                            f"**{m}**: {', '.join(kws)}", unsafe_allow_html=True)
        else:
            st.write("No mood keywords in this artwork's tags. It won't appear in Mood Discovery.")

    st.divider()
    st.subheader("Nearest neighbours")
    st.write("Artworks with the most similar metadata, using the same TF-IDF model as Similar Artworks.")
    recs = rec.recommend(pick, 5)
    cols = st.columns(5)
    for col, (_, r) in zip(cols, recs.iterrows()):
        with col:
            st.image(r["image"], width="stretch")
            st.markdown(f"**{r['title'][:50]}**")
            st.caption(f"{r['artist'] or 'Unknown artist'} · {r['score']:.0%} similar")
