# app/main.py

import sys, os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
import time
from streamlit_autorefresh import st_autorefresh

from data.fetcher import get_stock_data_cached
from ui.dashboard import render_dashboard

# Upgraded Page Config for a wider, more professional look
st.set_page_config(page_title="Pro Investment Terminal", page_icon="📈", layout="wide", initial_sidebar_state="expanded")

# Initialize session state for custom tickers
if "custom_tickers" not in st.session_state:
    st.session_state["custom_tickers"] = []

# Initialize Trade Journal for Broker
if "trade_journal" not in st.session_state:
    st.session_state["trade_journal"] = []

st.sidebar.title("📈 Pro Terminal")
st.sidebar.caption("Advanced Market Intelligence")

# --- SIDEBAR SETTINGS ---
st.sidebar.header("⚙️ Refresh Settings")
refresh_rate = st.sidebar.slider("Refresh Interval (seconds)", 10, 120, 30)

# Auto refresh (increased default time to avoid hitting API limits with heavy data)
st_autorefresh(interval=refresh_rate * 1000, key="refresh")

if st.sidebar.button("🔄 Force Sync Now", use_container_width=True):
    st.rerun()

st.sidebar.caption(f"Last synced: {time.strftime('%H:%M:%S')}")
st.sidebar.divider()

# --- TICKER MANAGEMENT ---
st.sidebar.header("📊 Watchlist Manager")
default_tickers = ["RELIANCE.NS", "TCS.NS", "INFY.NS"]

# Add new tickers
user_input = st.sidebar.text_input("Add to Watchlist (e.g. AAPL, TATAMOTORS.NS)", placeholder="Enter ticker...")

if user_input:
    clean_input = user_input.upper().strip()
    if clean_input and clean_input not in st.session_state["custom_tickers"] and clean_input not in default_tickers:
        st.session_state["custom_tickers"].append(clean_input)

# Remove existing custom tickers
if st.session_state["custom_tickers"]:
    updated_custom_tickers = st.sidebar.multiselect(
        "Active Custom Tickers (Click 'X' to drop):",
        options=st.session_state["custom_tickers"],
        default=st.session_state["custom_tickers"]
    )
    st.session_state["custom_tickers"] = updated_custom_tickers

# Combine lists for fetching
tickers = default_tickers + st.session_state["custom_tickers"]

st.sidebar.divider()
st.sidebar.info("💡 **Pro Tip:** The data gathered here is structured to be fed into your AI Assistant in the next update.")

# Fetch data
with st.spinner("Aggregating live market data, fundamentals, and news..."):
    stock_data = get_stock_data_cached(tickers)

# Render UI
render_dashboard(stock_data)