"""Match Setup screen."""

from __future__ import annotations

import streamlit as st

from engine.scoring import start_match
from engine.storage import save_active_match
from ui.dialogs import dialog_history
from ui.player_picker import pick_team_player


def render_setup_view() -> None:
    st.markdown("### New Gully Cricket Match")
    st.caption("Quick setup — no squad lists required. Leave player names blank for auto-names.")

    with st.container(border=True):
        col1, col2 = st.columns(2)
        team_a = col1.text_input("Team 1", value="Alpha", max_chars=24, key="setup_team_a")
        team_b = col2.text_input("Team 2", value="Beta", max_chars=24, key="setup_team_b")

        t_a_label = team_a.strip() or "Alpha"
        t_b_label = team_b.strip() or "Beta"
        if t_a_label.lower() == t_b_label.lower():
            t_b_label = f"{t_b_label} 2"

        c_bat, c_ov = st.columns([3, 2])
        batting_first = c_bat.segmented_control(
            "Batting first",
            [t_a_label, t_b_label],
            default=t_a_label,
            key="setup_batting_first",
        )
        total_overs = c_ov.number_input(
            "Total overs",
            min_value=1,
            max_value=50,
            value=6,
            step=1,
            key="setup_overs",
        )

    bat_team = batting_first or t_a_label
    bowl_team = t_b_label if bat_team == t_a_label else t_a_label

    with st.container(border=True):
        st.markdown("**Opening Players** *(optional)*")
        p1, p2 = st.columns(2)
        with p1:
            striker = pick_team_player(
                "Striker",
                bat_team,
                key_prefix="setup_striker",
                placeholder="Batter 1",
            )
        with p2:
            non_striker = pick_team_player(
                "Non-Striker",
                bat_team,
                key_prefix="setup_non_striker",
                placeholder="Batter 2",
                exclude_names={striker} if striker else None,
            )
        opening_bowler = pick_team_player(
            "Opening Bowler",
            bowl_team,
            key_prefix="setup_bowler",
            placeholder="Bowler 1",
        )

    b1, b2 = st.columns([2, 1])
    if b1.button("Start Match", type="primary", icon=":material/sports_cricket:", key="btn_start_match", width="stretch"):
        match = start_match(
            team_a=t_a_label,
            team_b=t_b_label,
            batting_first=bat_team,
            total_overs=int(total_overs),
            striker=striker,
            non_striker=non_striker,
            opening_bowler=opening_bowler,
        )
        st.session_state["match"] = match
        st.session_state["show_analytics"] = False
        st.session_state["bowler_modal_dismissed_over"] = -1
        save_active_match(match)
        st.rerun()

    if b2.button("History", icon=":material/history:", key="btn_open_history", width="stretch"):
        dialog_history()
