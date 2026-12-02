"""Streamlit-cached data loaders so Neon Postgres is queried once and reused across reruns."""

import streamlit as st

from src.data import load_asean_trade
from src.db import load_table


@st.cache_data(ttl=600, show_spinner="Memuat data dari Neon Postgres...")
def get_table(table: str):
    return load_table(table)


@st.cache_data(ttl=600, show_spinner="Memuat data perdagangan ASEAN...")
def get_asean_trade():
    return load_asean_trade()
