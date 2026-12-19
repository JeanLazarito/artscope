"""Shared loaders and helpers for every page."""
import streamlit as st
from recommender import Recommender


@st.cache_resource
def get_rec():
    return Recommender.load()
