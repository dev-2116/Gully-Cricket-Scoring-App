"""Innings Break screen."""

from __future__ import annotations

import streamlit as st

from engine.analytics import required_run_rate
from engine.models import MatchState
from engine.scoring import edit_total_overs, start_second_innings, undo_last_action
from engine.storage import save_active_match
from ui.player_picker import pick_team_player
from ui.styles import render_innings_scorecard


def _commit(match: MatchState) -> None:
    st.session_state["match"] = match
    save_active_match(match)
    st.rerun()


def render_innings_break_view(match: MatchState) -> None:
    inn1 = match.innings_1
    if inn1 is None:
        return

    target = match.target or (inn1.total_runs + 1)
    rrr = required_run_rate(target, match.total_overs)

    st.html(
        f"""
        <div class="gc-result-banner">
            <div style="font-size:0.85rem; opacity:0.9; font-weight:600;">INNINGS BREAK</div>
            <div style="font-size:1.75rem; font-weight:800; margin:4px 0;">Target: {target}</div>
            <div style="font-size:0.95rem;">
                {inn1.bowling_team} need <b>{target}</b> runs in <b>{match.total_overs}</b> overs
                (RRR: <b>{rrr:.2f}</b>)
            </div>
        </div>
        """
    )

    # Edit Overs control right beside the target before starting 2nd innings
    with st.container(border=True):
        st.markdown("**Adjust 2nd Innings Overs** *(updates RRR live)*")
        ov_cols = st.columns([1, 2, 1])
        if ov_cols[0].button("− Overs", key="ib_dec_ov", disabled=match.total_overs <= 1, width="stretch"):
            _commit(edit_total_overs(match, delta=-1))
        ov_cols[1].markdown(
            f"<div style='text-align:center; padding-top:8px; font-weight:700;'>"
            f"{match.total_overs} Overs · RRR {rrr:.2f}</div>",
            unsafe_allow_html=True,
        )
        if ov_cols[2].button("+ Overs", key="ib_inc_ov", disabled=match.total_overs >= 50, width="stretch"):
            _commit(edit_total_overs(match, delta=1))

    # 2nd Innings Opening Players (reusing saved team players!)
    with st.container(border=True):
        st.markdown(f"**{inn1.bowling_team} — Opening Players** *(optional)*")
        c1, c2 = st.columns(2)
        with c1:
            striker = pick_team_player(
                "Striker",
                inn1.bowling_team,
                key_prefix="inn2_striker",
                placeholder="Batter 1",
            )
        with c2:
            non_striker = pick_team_player(
                "Non-Striker",
                inn1.bowling_team,
                key_prefix="inn2_non_striker",
                placeholder="Batter 2",
                exclude_names={striker} if striker else None,
            )
        bowler = pick_team_player(
            "Opening Bowler",
            inn1.batting_team,
            key_prefix="inn2_bowler",
            placeholder="Bowler 1",
        )

        b1, b2 = st.columns([2, 1])
        if b1.button("Start 2nd Innings", type="primary", icon=":material/play_arrow:", key="btn_start_inn2", width="stretch"):
            _commit(start_second_innings(match, striker=striker, non_striker=non_striker, opening_bowler=bowler))
        if b2.button("Undo Last Ball", icon=":material/undo:", key="btn_undo_ib", disabled=len(match.undo_stack) == 0, width="stretch"):
            _commit(undo_last_action(match))

    # Full 1st Innings Scorecard
    render_innings_scorecard(inn1, "1st Innings Scorecard")
