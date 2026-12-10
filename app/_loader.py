"""Streamlit-cached data loaders (Neon Postgres with CSV fallback)."""

import streamlit as st

from src.data import load_asean_trade
from src.db import load_table
from src.db_monthly import load_monthly_table, load_forecast_log


@st.cache_data(ttl=600, show_spinner="Memuat data...")
def get_table(table: str):
    return load_table(table)


@st.cache_data(ttl=600, show_spinner="Memuat data bulanan...")
def get_monthly_table(table: str):
    return load_monthly_table(table)


@st.cache_data(ttl=600, show_spinner="Memuat forecast log...")
def get_forecast_log(kind: str = "live"):
    return load_forecast_log(kind)


@st.cache_data(ttl=600, show_spinner="Memuat data perdagangan ASEAN...")
def get_asean_trade():
    return load_asean_trade()
