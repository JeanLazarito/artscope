"""Mood Discovery: choose a viewing experience, then see recommendations or open the Calm Gallery."""
import html
import streamlit as st
import feedback
from common import get_rec
from moods import MOODS, explain
import ui

GRID_SIZE = 5           # recommendations in the grid view
GALLERY_SIZE = 30       # artworks available in the Calm Gallery
VIEWS = ["Recommendations", "Calm Gallery"]
CARDS_PER_ROW = 4       # 7 moods show as a row of 4 and a row of 3


def _pick_mood(mood):
    st.session_state["mood"] = mood
    st.session_state["discovered"] = False


def _discover():
    st.session_state["discovered"] = True
    st.session_state["view"] = VIEWS[0]
    st.session_state["gallery_pos"] = 0


def _move(step, n):
    st.session_state["gallery_pos"] = (st.session_state.get("gallery_pos", 0) + step) % n


def _exit_gallery():
    st.session_state["view"] = VIEWS[0]


def _render_mood_cards():
    st.subheader("How are you feeling today?")
    st.caption("Choose the viewing experience you want. These describe the kind of artwork, not how you feel.")
    items = list(MOODS.items())
    for start in range(0, len(items), CARDS_PER_ROW):
        row = items[start:start + CARDS_PER_ROW]
        # Always create a full row of columns so every card keeps the same width,
        # including the final partial row.
        cols = st.columns(CARDS_PER_ROW)
        for col, (name, m) in zip(cols, row):
            with col:
                selected = st.session_state.get("mood") == name
                with st.container(border=True, key=ui.mood_key(name)):
                    st.markdown(f"<h3 class='mood-title'><span class='mood-icon'>{ui.icon_svg(m['icon'])}</span>"
                                f"{html.escape(name)}</h3>", unsafe_allow_html=True)
                    st.caption(m["description"])
                    st.button("Selected" if selected else "Choose", key=f"choose_{name}",
                              on_click=_pick_mood, args=(name,),
                              type="primary" if selected else "secondary", width="stretch")


def _grid(rec, mood):
    recs = rec.recommend_mood(mood, GRID_SIZE)
    st.subheader("Your Art Discovery")
    st.write(f"We selected these artworks based on your preference for a {mood.lower()} viewing experience.")
    cols = st.columns(GRID_SIZE)
    for col, (_, r) in zip(cols, recs.iterrows()):
        with col:
            st.image(r["image"], width="stretch")
            st.markdown(f"**{r['title'][:70]}**")
            st.caption(f"{r['artist'] or 'Unknown artist'} · {r['date_text'] or 'Date not recorded'}")
            st.caption(f"Similarity {r['score']:.0%}")
            st.write(explain(r["tags"], mood))
            st.link_button("Open on the Met ↗", r["met_url"])


def _gallery(rec, mood):
    recs = rec.recommend_mood(mood, GALLERY_SIZE)
    n = len(recs)
    if n == 0:
        st.info("No artworks in the collection match this mood yet.")
        return
    if st.session_state.get("gallery_mood") != mood:
        st.session_state["gallery_mood"] = mood
        st.session_state["gallery_pos"] = 0
    pos = st.session_state.get("gallery_pos", 0) % n
    r = recs.iloc[pos]
    oid = int(r["object_id"])

    st.markdown(f"<div style='text-align:center;opacity:.7'>{pos + 1} of {n} · {html.escape(mood)} gallery</div>",
                unsafe_allow_html=True)
    _, mid, _ = st.columns([1, 3, 1])
    with mid:
        st.image(r["image"], width="stretch")
        st.markdown(f"### {html.escape(r['title'][:90])}")
        st.write(f"{r['artist'] or 'Unknown artist'} · {r['date_text'] or 'Date not recorded'}")

        b1, b2, b3 = st.columns(3)
        b1.button("← Previous", on_click=_move, args=(-1, n), width="stretch")
        b2.button("Next →", on_click=_move, args=(1, n), width="stretch", type="primary")
        b3.button("Exit gallery", on_click=_exit_gallery, width="stretch")

        with st.expander("View details"):
            st.write(f"**Department:** {r['department']}")
            st.write(f"**Classification:** {r['classification'] or 'Unclassified'}")
            st.write(f"**Medium:** {r['medium'] or 'Not recorded'}")
            st.write(f"**Culture:** {r['culture'] or 'Not recorded'}")
            st.write(f"**Tags:** {', '.join(r['tags'].split('|')) if r['tags'] else 'None'}")
            st.write(f"**Why it was recommended:** {explain(r['tags'], mood)}")
            st.write(f"**Similarity to this mood:** {r['score']:.0%}")
            st.link_button("Open on the Met ↗", r["met_url"])

        st.divider()
        _feedback(oid, mood)

    st.write("")
    st.caption("ArtScope is an artwork discovery and appreciation platform. Its recommendations are based on "
               "artwork characteristics and personal preferences. It is not a substitute for professional "
               "mental health care.")


def _feedback(oid, mood):
    saved_key = f"fb_saved_{mood}_{oid}"
    if st.session_state.get(saved_key):
        st.success("Thanks, your response was saved.")
        return
    st.markdown(f"**{feedback.QUESTION}**")
    choice = st.radio("Response", list(feedback.RESPONSES), index=None, horizontal=True,
                      key=f"fb_{mood}_{oid}", label_visibility="collapsed")
    st.caption(" · ".join(f"**{k}**: {v}" for k, v in feedback.RESPONSES.items()))
    if st.button("Save my response", disabled=choice is None, key=f"fbsave_{mood}_{oid}"):
        feedback.save(oid, mood, choice)
        st.session_state[saved_key] = True
        st.rerun()


def render():
    rec = get_rec()
    _render_mood_cards()
    mood = st.session_state.get("mood")
    if mood is None:
        st.info("Choose a mood above to begin.")
        return

    st.write("")
    st.button("Discover My Artworks", type="primary", on_click=_discover)
    if not st.session_state.get("discovered"):
        return

    st.radio("View", VIEWS, horizontal=True, key="view",
             help="Recommendations shows a grid with reasons. Calm Gallery shows one artwork at a time.")
    if st.session_state.get("view") == "Calm Gallery":
        _gallery(rec, mood)
    else:
        _grid(rec, mood)
