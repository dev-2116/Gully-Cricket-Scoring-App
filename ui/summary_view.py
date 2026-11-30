"""End of Match Summary, Best Performers, Analytics Toggle, and Export."""

from __future__ import annotations

import altair as alt
import streamlit as st

from engine.analytics import per_over_progression, rank_best_performers, run_distribution
from engine.export import export_scorecard_pdf, export_scorecard_png
from engine.models import MatchState
from engine.storage import clear_active_match
from ui.dialogs import dialog_history
from ui.styles import render_innings_scorecard


def _render_analytics_panel(match: MatchState) -> None:
    with st.container(border=True):
        hdr_c1, hdr_c2 = st.columns([4, 1])
        hdr_c1.markdown("#### Match Analytics")
        if hdr_c2.button("Close (X)", key="btn_close_analytics", width="stretch"):
            st.session_state["show_analytics"] = False
            st.rerun()

        prog_rows = []
        if match.innings_1:
            prog_rows.extend(per_over_progression(match.innings_1))
        if match.innings_2:
            prog_rows.extend(per_over_progression(match.innings_2))

        if prog_rows:
            st.caption("Cumulative Runs Progression (Worm)")
            worm = (
                alt.Chart(alt.Data(values=prog_rows))
                .mark_line(point=True, strokeWidth=3)
                .encode(
                    x=alt.X("over:Q", title="Over", axis=alt.Axis(tickMinStep=1)),
                    y=alt.Y("cumulative_runs:Q", title="Total Runs"),
                    color=alt.Color("team:N", title="Team"),
                    tooltip=["team:N", "over:Q", "cumulative_runs:Q", "over_runs:Q", "wickets:Q"],
                )
                .properties(height=230)
            )
            st.altair_chart(worm, width="stretch", alt="Cumulative runs progression chart")

            st.caption("Runs Per Over")
            bar = (
                alt.Chart(alt.Data(values=prog_rows))
                .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
                .encode(
                    x=alt.X("over:O", title="Over"),
                    y=alt.Y("over_runs:Q", title="Runs"),
                    color=alt.Color("team:N", title="Team"),
                    xOffset="team:N",
                    tooltip=["team:N", "over:O", "over_runs:Q", "wickets:Q"],
                )
                .properties(height=210)
            )
            st.altair_chart(bar, width="stretch", alt="Runs per over bar chart")

        # Scoring breakdown
        dist_rows = []
        for inn in (match.innings_1, match.innings_2):
            if inn is None:
                continue
            dist = run_distribution(inn)
            for k, v in dist.items():
                if k != "Dots (balls)" and v > 0:
                    dist_rows.append({"team": inn.batting_team, "category": k, "runs": v})

        if dist_rows:
            st.caption("Scoring Breakdown (Runs)")
            dist_chart = (
                alt.Chart(alt.Data(values=dist_rows))
                .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
                .encode(
                    x=alt.X("category:N", title="Category"),
                    y=alt.Y("runs:Q", title="Runs"),
                    color=alt.Color("team:N", title="Team"),
                    xOffset="team:N",
                    tooltip=["team:N", "category:N", "runs:Q"],
                )
                .properties(height=200)
            )
            st.altair_chart(dist_chart, width="stretch", alt="Scoring breakdown chart")


def render_summary_view(match: MatchState) -> None:
    st.html(
        f"""
        <div class="gc-result-banner">
            <div style="font-size:0.85rem; opacity:0.9; font-weight:600;">MATCH COMPLETE</div>
            <div style="font-size:1.65rem; font-weight:800; margin:6px 0;">{match.result_text or 'Match Finished'}</div>
            <div style="font-size:0.9rem;">{match.team_a} vs {match.team_b} · {match.total_overs} Overs</div>
        </div>
        """
    )

    # Player of the Match & Best Performers
    performers = rank_best_performers(match)
    if performers:
        potm = performers[0]
        st.html(
            f"""
            <div class="gc-potm-card">
                <div style="font-size:0.78rem; font-weight:800; color:#92400E; text-transform:uppercase;">
                    🏆 Player of the Match
                </div>
                <div style="font-size:1.15rem; font-weight:800; color:#111827; margin-top:2px;">
                    {potm.name} <span style="font-weight:500; color:#6B7280;">({potm.team})</span>
                </div>
                <div style="font-size:0.88rem; color:#374151; margin-top:2px;">
                    {potm.summary} · <b>{potm.points} pts</b>
                </div>
            </div>
            """
        )

        with st.expander("Top Performers Ranking", expanded=False):
            for idx, p in enumerate(performers[:6], start=1):
                st.markdown(f"**#{idx} {p.name}** ({p.team}) — {p.summary} · `{p.points} pts`")

    # Action Row: Analytics Toggle + Export PDF / PNG
    a1, a2, a3 = st.columns(3)
    if a1.button(
        "Analytics" if not st.session_state.get("show_analytics") else "Hide Analytics",
        icon=":material/analytics:",
        key="btn_toggle_analytics",
        width="stretch",
    ):
        st.session_state["show_analytics"] = not st.session_state.get("show_analytics", False)
        st.rerun()

    pdf_bytes = export_scorecard_pdf(match)
    png_bytes = export_scorecard_png(match)
    a2.download_button(
        "Export PDF",
        data=pdf_bytes,
        file_name=f"{match.team_a}_vs_{match.team_b}_scorecard.pdf",
        mime="application/pdf",
        icon=":material/picture_as_pdf:",
        key="btn_export_pdf",
        width="stretch",
    )
    a3.download_button(
        "Export PNG",
        data=png_bytes,
        file_name=f"{match.team_a}_vs_{match.team_b}_scorecard.png",
        mime="image/png",
        icon=":material/image:",
        key="btn_export_png",
        width="stretch",
    )

    if st.session_state.get("show_analytics", False):
        _render_analytics_panel(match)

    # Full Scorecards
    if match.innings_1:
        render_innings_scorecard(match.innings_1, "1st Innings")
    if match.innings_2:
        render_innings_scorecard(match.innings_2, "2nd Innings")

    # Bottom Navigation
    b1, b2 = st.columns(2)
    if b1.button("Start New Match", type="primary", icon=":material/add_circle:", key="btn_new_match_end", width="stretch"):
        clear_active_match()
        st.session_state["match"] = None
        st.session_state["show_analytics"] = False
        st.rerun()
    if b2.button("Match History", icon=":material/history:", key="btn_history_end", width="stretch"):
        dialog_history()
