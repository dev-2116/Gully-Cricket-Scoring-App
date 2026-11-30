"""Reusable team-aware player selector with persistent SQLite registry."""

from __future__ import annotations

import streamlit as st

from engine.storage import get_team_players


def pick_team_player(
    label: str,
    team_name: str,
    key_prefix: str,
    placeholder: str,
    exclude_names: set[str] | None = None,
) -> str:
    """Let user select from saved team players or enter a new player name."""
    excluded = {n.strip().lower() for n in (exclude_names or set()) if n}
    saved = [
        p for p in get_team_players(team_name)
        if p.strip().lower() not in excluded
    ]
    if not saved:
        return st.text_input(
            label,
            value="",
            placeholder=placeholder,
            max_chars=24,
            key=f"{key_prefix}_new",
        )

    choice = st.selectbox(
        label,
        options=["+ Add new player"] + saved,
        index=0,
        key=f"{key_prefix}_sel",
    )
    if choice == "+ Add new player":
        return st.text_input(
            f"New {label}",
            value="",
            placeholder=placeholder,
            max_chars=24,
            key=f"{key_prefix}_new",
            label_visibility="collapsed",
        )
    return str(choice)
