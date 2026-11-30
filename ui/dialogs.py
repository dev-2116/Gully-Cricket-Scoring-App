"""Modal dialogs for extras, retired hurt, wickets, next bowler, and match history."""

from __future__ import annotations

import streamlit as st

from engine.models import InningsState, MatchState
from engine.scoring import (
    record_ball,
    record_wicket,
    retire_hurt,
    set_next_bowler,
    undo_last_action,
)
from engine.storage import get_team_players, list_match_history, load_history_match, save_active_match
from ui.player_picker import pick_team_player


def _commit(match: MatchState) -> None:
    st.session_state["active_dialog"] = None
    st.session_state["match"] = match
    save_active_match(match)
    st.rerun()


def _close_dialog() -> None:
    st.session_state["active_dialog"] = None
    st.rerun()


def _unavailable_batters(inn: InningsState) -> set[str]:
    """Batters currently at the crease or already dismissed cannot be picked as new."""
    blocked = {inn.striker, inn.non_striker}
    for name, b in inn.batters.items():
        if b.is_out or b.is_retired_hurt:
            blocked.add(name)
    return blocked


@st.dialog("Wide Ball (WD)")
def dialog_wide(match: MatchState) -> None:
    st.caption("Select total wide runs (1 base wide + any runs completed):")
    cols = st.columns(5)
    options = [(0, "WD\n(1)"), (1, "WD+1\n(2)"), (2, "WD+2\n(3)"), (3, "WD+3\n(4)"), (4, "WD+4\n(5)")]
    for col, (extra, label) in zip(cols, options):
        if col.button(label, key=f"wd_opt_{extra}", width="stretch"):
            _commit(record_ball(match, extra_type="WD", extra_runs=extra))
    st.space("small")
    if st.button("Close (X)", key="close_wd_modal", width="stretch"):
        _close_dialog()


@st.dialog("No-Ball (NB)")
def dialog_noball(match: MatchState) -> None:
    st.caption("Select runs scored off the bat on this No-Ball (+1 NB extra):")
    opts = [0, 1, 2, 3, 4, 6]
    row1 = st.columns(3)
    row2 = st.columns(3)
    for idx, r in enumerate(opts):
        target_col = row1[idx] if idx < 3 else row2[idx - 3]
        lbl = "NB + 0" if r == 0 else f"NB + {r}"
        if target_col.button(lbl, key=f"nb_opt_{r}", width="stretch"):
            _commit(record_ball(match, runs_off_bat=r, extra_type="NB"))
    st.space("small")
    if st.button("Close (X)", key="close_nb_modal", width="stretch"):
        _close_dialog()


@st.dialog("Byes / Leg Byes (B / LB)")
def dialog_byes(match: MatchState) -> None:
    inn = match.active_innings()
    if inn is None:
        return

    mode = st.segmented_control(
        "Select extra type",
        ["Byes (B)", "Leg Byes (LB)"],
        default="Byes (B)",
        key="blb_mode_seg",
    )

    extra_type = "B" if mode == "Byes (B)" else "LB"
    st.caption(f"Select {mode} runs (credited to team extras only):")
    cols = st.columns(4)
    for idx, r in enumerate([1, 2, 3, 4]):
        if cols[idx].button(f"{extra_type} +{r}", key=f"bye_opt_{extra_type}_{r}", width="stretch"):
            _commit(record_ball(match, extra_type=extra_type, extra_runs=r))
    st.space("small")
    if st.button("Close (X)", key="close_blb_modal", width="stretch"):
        _close_dialog()


@st.dialog("Retired Hurt")
def dialog_retired_hurt(match: MatchState) -> None:
    inn = match.active_innings()
    if inn is None:
        return

    st.caption("Retires the batter without adding a wicket. The player is saved and can resume later.")
    who = st.segmented_control(
        "Which batter is retiring hurt?",
        [f"Striker ({inn.striker})", f"Non-Striker ({inn.non_striker})"],
        default=f"Striker ({inn.striker})",
        key="rh_who_seg",
    )
    batter_role = "striker" if not who or who.startswith("Striker") else "non_striker"

    retired_list = list(inn.retired_hurt)
    resume_choice: str | None = None
    new_batter = ""
    if retired_list:
        resume_pick = st.selectbox(
            "Or resume another Retired Hurt batter",
            ["-- Select/add batter --"] + retired_list,
            key="rh_resume_pick",
        )
        if resume_pick != "-- Select/add batter --":
            resume_choice = resume_pick

    if not resume_choice:
        new_batter = pick_team_player(
            "Replacement batter",
            inn.batting_team,
            key_prefix="rh_new_batter",
            placeholder=f"Batter {len(inn.batters) + 1}",
            exclude_names=_unavailable_batters(inn),
        )

    c1, c2 = st.columns(2)
    if c1.button("Confirm Retired Hurt", type="primary", key="confirm_rh", width="stretch"):
        _commit(
            retire_hurt(
                match,
                batter_role=batter_role,
                new_batter_name=new_batter,
                resume_retired_name=resume_choice,
            )
        )
    if c2.button("Close (X)", key="close_rh_modal", width="stretch"):
        _close_dialog()


dialog_byes_or_retired = dialog_byes


@st.dialog("Wicket (WKT)")
def dialog_wicket(match: MatchState) -> None:
    inn = match.active_innings()
    if inn is None:
        return

    mode = st.segmented_control(
        "Select wicket category",
        ["Bowler Wicket", "Team Wicket"],
        default="Bowler Wicket",
        key="wkt_mode_seg",
    )

    retired_list = list(inn.retired_hurt)
    resume_choice: str | None = None

    if mode == "Bowler Wicket":
        dismissal = st.selectbox(
            "Dismissal type",
            ["Bowled", "Caught", "LBW", "Stumped", "Hit Wicket"],
            key="wkt_bowler_type",
        )
        all_out = st.checkbox("End innings (All Out / No more batters)", key="wkt_bowler_allout")
        new_batter = ""
        if not all_out:
            if retired_list:
                resume_pick = st.selectbox(
                    "Resume Retired Hurt batter (optional)",
                    ["-- Select/add batter --"] + retired_list,
                    key="wkt_resume_bowler",
                )
                if resume_pick != "-- Select/add batter --":
                    resume_choice = resume_pick
            if not resume_choice:
                new_batter = pick_team_player(
                    "New batter",
                    inn.batting_team,
                    key_prefix="wkt_new_batter_bowler",
                    placeholder=f"Batter {len(inn.batters) + 1}",
                    exclude_names=_unavailable_batters(inn),
                )

        c1, c2 = st.columns(2)
        if c1.button("Confirm Wicket", type="primary", key="confirm_bowler_wkt", width="stretch"):
            _commit(
                record_wicket(
                    match,
                    category="bowler",
                    dismissal_type=dismissal,
                    new_batter_name=new_batter,
                    resume_retired_name=resume_choice,
                    end_innings_all_out=all_out,
                )
            )
        if c2.button("Close (X)", key="close_wkt_1", width="stretch"):
            _close_dialog()

    else:
        dismissal = st.selectbox(
            "Dismissal type",
            ["Run Out", "Hit Wicket (Team)", "Obstructing Field", "Timed Out", "Other"],
            key="wkt_team_type",
        )
        runs_comp = 0
        dismissed_role = "striker"
        if dismissal == "Run Out":
            runs_comp = st.segmented_control(
                "Runs completed before Run Out",
                [0, 1, 2],
                default=0,
                key="ro_runs_seg",
            )
            who = st.segmented_control(
                "Who is dismissed?",
                [f"Striker ({inn.striker})", f"Non-Striker ({inn.non_striker})"],
                default=f"Striker ({inn.striker})",
                key="ro_who_seg",
            )
            dismissed_role = "striker" if not who or who.startswith("Striker") else "non_striker"

        all_out = st.checkbox("End innings (All Out / No more batters)", key="wkt_team_allout")
        new_batter = ""
        if not all_out:
            if retired_list:
                resume_pick = st.selectbox(
                    "Resume Retired Hurt batter (optional)",
                    ["-- Select/add batter --"] + retired_list,
                    key="wkt_resume_team",
                )
                if resume_pick != "-- Select/add batter --":
                    resume_choice = resume_pick
            if not resume_choice:
                new_batter = pick_team_player(
                    "New batter",
                    inn.batting_team,
                    key_prefix="wkt_new_batter_team",
                    placeholder=f"Batter {len(inn.batters) + 1}",
                    exclude_names=_unavailable_batters(inn),
                )

        c1, c2 = st.columns(2)
        if c1.button("Confirm Wicket", type="primary", key="confirm_team_wkt", width="stretch"):
            _commit(
                record_wicket(
                    match,
                    category="team",
                    dismissal_type=dismissal,
                    new_batter_name=new_batter,
                    resume_retired_name=resume_choice,
                    runs_completed=int(runs_comp or 0),
                    dismissed_role=dismissed_role,
                    end_innings_all_out=all_out,
                )
            )
        if c2.button("Close (X)", key="close_wkt_2", width="stretch"):
            _close_dialog()


@st.dialog("Over Complete — Select Next Bowler")
def dialog_next_bowler(match: MatchState) -> None:
    inn = match.active_innings()
    if inn is None:
        return
    st.info(f"Over {inn.current_over_index} completed! Strike rotated automatically.")

    # Combine current-innings previous bowlers + saved team players
    saved_team = get_team_players(inn.bowling_team)
    quick_options: list[str] = []
    for name in list(inn.bowlers.keys()) + saved_team:
        if name != inn.current_bowler and name not in quick_options:
            quick_options.append(name)

    if quick_options:
        st.caption(f"Quick-select {inn.bowling_team} player:")
        cols = st.columns(min(3, len(quick_options)))
        for idx, bname in enumerate(quick_options[:6]):
            if cols[idx % len(cols)].button(bname, key=f"pick_prev_bw_{idx}", width="stretch"):
                _commit(set_next_bowler(match, bname))

    new_bowler = st.text_input(
        "Or enter new bowler name",
        placeholder=f"Bowler {len(inn.bowlers) + 1}",
        key="next_bowler_input",
    )

    c1, c2 = st.columns(2)
    if c1.button("Start Next Over", type="primary", key="confirm_next_bowler", width="stretch"):
        _commit(set_next_bowler(match, new_bowler))
    if c2.button("Undo Last Ball", key="undo_from_bowler_modal", width="stretch"):
        _commit(undo_last_action(match))

    if st.button("Close (X)", key="close_next_bowler_modal", width="stretch"):
        st.rerun()


@st.dialog("Saved Match History")
def dialog_history() -> None:
    history = list_match_history()
    if not history:
        st.info("No completed matches saved locally yet.")
    else:
        for item in history:
            with st.container(border=True):
                st.markdown(f"**{item['team_a']} vs {item['team_b']}** ({item['total_overs']} ov)")
                st.caption(f"{item['result_text']} • {item['updated_at'][:16]}")
                if st.button("View Scorecard", key=f"load_hist_{item['match_id']}", width="stretch"):
                    loaded = load_history_match(item["match_id"])
                    if loaded is not None:
                        st.session_state["match"] = loaded
                        st.rerun()
    if st.button("Close (X)", key="close_history_modal", width="stretch"):
        st.rerun()
