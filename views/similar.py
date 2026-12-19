"""Similar Artworks: choose one artwork, see its nearest neighbours in the TF-IDF space."""
import random
import pandas as pd
import streamlit as st
from common import get_rec

GRID_COLS = 4


def _surprise():
    opts = st.session_state.get("_options")
    if opts:
        st.session_state["pick"] = random.choice(opts)


def render():
    rec = get_rec()
    df = rec.df

    with st.sidebar:
        st.subheader("Search")
        q = st.text_input("Search by title or artist", placeholder="Title or artist",
                          label_visibility="collapsed")

        st.subheader("Filters")
        depts = st.multiselect("Department", sorted(df["department"].unique()),
                               default=sorted(df["department"].unique()))
        cmin, cmax = int(df["century"].min()), int(df["century"].max())
        c_range = st.slider("Century", cmin, cmax, (cmin, cmax))

        st.subheader("Display")
        k = st.slider("Matches to show", 4, 20, 8, step=4)
        no_same = st.toggle("Hide works by the same artist")

        mask = df["department"].isin(depts) & (df["century"].isna() | df["century"].between(*c_range))
        if q:
            mask &= (df["title"].str.contains(q, case=False, na=False) |
                     df["artist"].str.contains(q, case=False, na=False))
        options = df[mask].index.tolist()[:500]
        if not options:
            st.warning("No artworks match. Clear the search or widen the century range.")
            st.stop()
        st.session_state["_options"] = options

        st.subheader("Your pick")
        pick = st.selectbox(f"{mask.sum():,} artworks match (showing up to 500)", options, key="pick",
                            format_func=lambda i: f"{df.at[i, 'title'][:45]}, {df.at[i, 'artist'] or 'Unknown artist'}")
        st.button("Surprise me", on_click=_surprise, type="primary", width="stretch")
        st.caption(f"{mask.sum():,} artworks match · {len(depts)} department(s) on · {k} matches shown")

    a = df.loc[pick]
    century = f"{int(a['century'])}th century" if pd.notna(a["century"]) else "Century unknown"

    st.title(a["title"][:90])
    st.write(f"{a['artist'] or 'Unknown artist'} · {a['date_text'] or 'Date not recorded'}")
    img_col, info_col = st.columns([1, 1])
    with img_col:
        st.image(a["image"], width="stretch")
    with info_col:
        st.write(f"**Period:** {century}")
        st.write(f"**Department:** {a['department']}")
        st.write(f"**Classification:** {a['classification'] or 'Unclassified'}")
        st.link_button("Open on the Met ↗", a["met_url"])

    st.subheader("More like this")
    recs = rec.recommend(pick, k, exclude_same_artist=no_same)
    rows = [r for _, r in recs.iterrows()]
    for start in range(0, len(rows), GRID_COLS):
        cols = st.columns(GRID_COLS)
        for i, (col, r) in enumerate(zip(cols, rows[start:start + GRID_COLS]), start=start):
            with col:
                with st.container(border=True, key=f"similar_card_{i}"):
                    st.image(r["image"], width="stretch")
                    st.markdown(f"**{r['title'][:60]}**")
                    st.caption(f"{r['artist'] or 'Unknown artist'} · {r['score']:.0%} match")
                    st.link_button("Open on the Met ↗", r["met_url"], width="stretch")
