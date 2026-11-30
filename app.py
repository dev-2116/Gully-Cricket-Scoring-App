"""Gully Cricket Scoring App — Streamlit Entrypoint."""

from __future__ import annotations

import streamlit as st

from engine.storage import load_active_match
from ui.innings_view import render_innings_break_view
from ui.live_view import render_live_view
from ui.setup_view import render_setup_view
from ui.styles import inject_mobile_css
from ui.summary_view import render_summary_view

st.set_page_config(
    page_title="Gully Cricket Scorer",
    page_icon=":material/sports_cricket:",
    layout="centered",
    initial_sidebar_state="collapsed",
)

inject_mobile_css()

# Initialize session state from SQLite on cold start
if "match" not in st.session_state:
    st.session_state["match"] = load_active_match()
if "show_analytics" not in st.session_state:
    st.session_state["show_analytics"] = False

match = st.session_state["match"]

# Compact Top Header
st.html(
    """
    <div class="gc-topbar">
        <div class="gc-brand">🏏 Gully Cricket</div>
        <span class="gc-pill-badge">Offline-First</span>
    </div>
    """
)

if match is None or match.phase == "setup":
    render_setup_view()
elif match.phase in ("live_1", "live_2"):
    render_live_view(match)
elif match.phase == "innings_break":
    render_innings_break_view(match)
elif match.phase == "completed":
    render_summary_view(match)
