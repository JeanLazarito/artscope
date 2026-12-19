import streamlit as st
import ui
from config import ARTIFACT, LOGO

# Must be the first Streamlit call.
st.set_page_config(page_title="ArtScope", page_icon=str(LOGO), layout="wide")
st.markdown(ui.css(), unsafe_allow_html=True)   # styles for every page

if not ARTIFACT.exists():
    st.error("Model not found. Run prepare.py, fetch_images.py and build.py first.")
    st.stop()

from views import home, similar, mood, dna, insights  # noqa: E402

pages = [
    st.Page(home.render, title="Home", icon="🏠", default=True),
    st.Page(similar.render, title="Similar Artworks", icon="🖼️", url_path="similar"),
    st.Page(mood.render, title="Mood Discovery", icon="💭", url_path="mood"),
    st.Page(dna.render, title="Artwork DNA", icon="🧬", url_path="dna"),
    st.Page(insights.render, title="Collection Insights", icon="📊", url_path="insights"),
]
st.navigation(pages).run()
