"""Live Scoring screen."""

from __future__ import annotations

import streamlit as st

from engine.models import MatchState
from engine.scoring import (
    can_switch_batting_team,
    edit_total_overs,
    end_current_innings,
    min_allowed_overs,
    record_ball,
    swap_strike,
    switch_batting_team,
    undo_last_action,
)
from engine.storage import clear_active_match, save_active_match
from ui.dialogs import (
    dialog_byes,
    dialog_next_bowler,
    dialog_noball,
    dialog_retired_hurt,
    dialog_wicket,
    dialog_wide,
)
from ui.styles import (
    render_crease_card,
    render_current_over_tracker,
    render_hero_scoreboard,
)


def _save_and_rerun(match: MatchState) -> None:
    st.session_state["match"] = match
    save_active_match(match)
    st.rerun()


def render_live_view(match: MatchState) -> None:
    inn = match.active_innings()
    if inn is None:
        return

    # Top controls: Dynamic Overs (+/-) ONLY in 1st innings; Switch Team only at 0.0 overs
    if match.phase == "live_1":
        if can_switch_batting_team(match):
            top_cols = st.columns([1, 2, 1, 2])
            min_ov = min_allowed_overs(match)
            if top_cols[0].button("− Ov", key="btn_dec_overs", disabled=match.total_overs <= min_ov, width="stretch"):
                _save_and_rerun(edit_total_overs(match, delta=-1))
            top_cols[1].markdown(
                f"<div style='text-align:center; padding-top:10px; font-weight:700; font-size:0.9rem;'>Overs: {match.total_overs}</div>",
                unsafe_allow_html=True,
            )
            if top_cols[2].button("+ Ov", key="btn_inc_overs", disabled=match.total_overs >= 50, width="stretch"):
                _save_and_rerun(edit_total_overs(match, delta=1))
            if top_cols[3].button("Switch Team", icon=":material/swap_horiz:", key="btn_switch_team", width="stretch"):
                _save_and_rerun(switch_batting_team(match))
        else:
            top_cols = st.columns([1, 2, 1])
            min_ov = min_allowed_overs(match)
            if top_cols[0].button("− Ov", key="btn_dec_overs", disabled=match.total_overs <= min_ov, width="stretch"):
                _save_and_rerun(edit_total_overs(match, delta=-1))
            top_cols[1].markdown(
                f"<div style='text-align:center; padding-top:10px; font-weight:700; font-size:0.9rem;'>Overs: {match.total_overs}</div>",
                unsafe_allow_html=True,
            )
            if top_cols[2].button("+ Ov", key="btn_inc_overs", disabled=match.total_overs >= 50, width="stretch"):
                _save_and_rerun(edit_total_overs(match, delta=1))

    # Active dialog persistence check
    active_dialog = st.query_params.get("dialog") or st.session_state.get("active_dialog")
    if active_dialog == "wide":
        dialog_wide(match)
    elif active_dialog == "noball":
        dialog_noball(match)
    elif active_dialog == "byes":
        dialog_byes(match)
    elif active_dialog == "retired_hurt":
        dialog_retired_hurt(match)
    elif active_dialog == "wicket":
        dialog_wicket(match)

    # Hero Scoreboard, Crease & Current Over Tracker
    render_hero_scoreboard(match, inn)
    render_crease_card(inn)
    render_current_over_tracker(inn)

    # Next Bowler Gate at end of over
    if inn.need_new_bowler:
        dismissed_ov = st.session_state.get("bowler_modal_dismissed_over", -1)
        if dismissed_ov != inn.current_over_index:
            st.session_state["bowler_modal_dismissed_over"] = inn.current_over_index
            dialog_next_bowler(match)

        st.warning(f"Over {inn.current_over_index} complete. Select the next bowler to continue.")
        nb_c1, nb_c2 = st.columns(2)
        if nb_c1.button("Select Next Bowler", type="primary", key="btn_select_next_bowler", width="stretch"):
            dialog_next_bowler(match)
        if nb_c2.button("Undo Last Ball", icon=":material/undo:", key="btn_undo_over_gate", width="stretch"):
            _save_and_rerun(undo_last_action(match))
        return

    # Scoring Keypad (Large touch-friendly buttons)
    r1 = st.columns(4)
    for col, run in zip(r1, [0, 1, 2, 3]):
        if col.button(str(run), key=f"score_{run}", width="stretch"):
            _save_and_rerun(record_ball(match, runs_off_bat=run))

    r2 = st.columns(4)
    if r2[0].button("4", type="primary", key="score_4", width="stretch"):
        _save_and_rerun(record_ball(match, runs_off_bat=4))
    if r2[1].button("6", type="primary", key="score_6", width="stretch"):
        _save_and_rerun(record_ball(match, runs_off_bat=6))
    if r2[2].button("WD", key="score_wd", width="stretch"):
        st.session_state["active_dialog"] = "wide"
        dialog_wide(match)
    if r2[3].button("NB", key="score_nb", width="stretch"):
        st.session_state["active_dialog"] = "noball"
        dialog_noball(match)

    r3 = st.columns([1, 1.35, 1, 1])
    if r3[0].button("B/LB", key="score_blb", width="stretch"):
        st.session_state["active_dialog"] = "byes"
        dialog_byes(match)
    if r3[1].button("RETIRED HURT", key="score_ret_hurt", width="stretch"):
        st.session_state["active_dialog"] = "retired_hurt"
        dialog_retired_hurt(match)
    if r3[2].button("WKT", type="primary", key="score_wkt", width="stretch"):
        st.session_state["active_dialog"] = "wicket"
        dialog_wicket(match)
    if r3[3].button("UNDO", key="score_undo", disabled=len(match.undo_stack) == 0, width="stretch"):
        _save_and_rerun(undo_last_action(match))

    # Secondary Controls
    st.space("small")
    ctrl_cols = st.columns(3)
    if ctrl_cols[0].button("Swap Strike", icon=":material/sync_alt:", key="btn_swap_strike", width="stretch"):
        _save_and_rerun(swap_strike(match))
    if ctrl_cols[1].button("End Innings", icon=":material/flag:", key="btn_end_innings", width="stretch"):
        _save_and_rerun(end_current_innings(match))
    if ctrl_cols[2].button("New Match", icon=":material/restart_alt:", key="btn_reset_live", width="stretch"):
        clear_active_match()
        st.session_state["match"] = None
        st.rerun()
