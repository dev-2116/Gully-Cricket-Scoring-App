"""Mobile-first CSS and HTML card renderers for the Gully Cricket app."""

from __future__ import annotations

import html
import streamlit as st

from engine.analytics import chase_summary, projected_score
from engine.models import Delivery, InningsState, MatchState


def inject_mobile_css() -> None:
    st.html(
        """
        <style>
        /* Mobile-first app shell */
        .block-container {
            max-width: 560px !important;
            padding-top: 0.9rem !important;
            padding-bottom: 3rem !important;
            padding-left: 0.85rem !important;
            padding-right: 0.85rem !important;
        }
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        header[data-testid="stHeader"] {
            background: transparent;
            height: 2.2rem;
        }

        /* Touch-friendly buttons and mobile horizontal row preservation */
        div[data-testid="stHorizontalBlock"] {
            display: flex !important;
            flex-direction: row !important;
            flex-wrap: nowrap !important;
            gap: 6px !important;
            width: 100% !important;
        }
        div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"],
        div[data-testid="stHorizontalBlock"] > div[data-testid="column"] {
            min-width: 0 !important;
            flex: 1 1 0% !important;
            width: auto !important;
        }
        div.stButton > button,
        div.stDownloadButton > button {
            min-height: 44px !important;
            border-radius: 12px !important;
            font-weight: 700 !important;
            font-size: 0.84rem !important;
            padding: 0 4px !important;
            white-space: nowrap !important;
            transition: transform 0.08s ease, box-shadow 0.12s ease !important;
        }
        div.stButton > button:active {
            transform: scale(0.97) !important;
        }

        /* App Header Bar */
        .gc-topbar {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 8px 4px 12px 4px;
        }
        .gc-brand {
            display: flex;
            align-items: center;
            gap: 8px;
            font-weight: 800;
            font-size: 1.15rem;
            color: #0F7B45;
            letter-spacing: -0.02em;
        }
        .gc-pill-badge {
            background: #ECFDF5;
            color: #065F46;
            border: 1px solid #A7F3D0;
            border-radius: 999px;
            padding: 3px 10px;
            font-size: 0.75rem;
            font-weight: 700;
        }

        /* Hero Scoreboard Card */
        .gc-hero {
            background: linear-gradient(135deg, #0D6B3C 0%, #094D2B 100%);
            color: #FFFFFF;
            border-radius: 18px;
            padding: 16px 18px;
            box-shadow: 0 8px 22px rgba(15, 123, 69, 0.20);
            margin-bottom: 12px;
        }
        .gc-hero-top {
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            gap: 8px;
            margin-bottom: 8px;
        }
        .gc-hero-teams {
            display: flex;
            align-items: baseline;
            flex-wrap: wrap;
            gap: 6px;
            line-height: 1.25;
        }
        .gc-team-batting {
            font-size: 1.45rem;
            font-weight: 900;
            color: #FFFFFF;
            letter-spacing: -0.02em;
            text-shadow: 0 1px 3px rgba(0, 0, 0, 0.25);
        }
        .gc-hero-vs {
            font-weight: 500;
            font-size: 0.85rem;
            color: #A7F3D0;
            opacity: 0.75;
            margin: 0 2px;
        }
        .gc-team-bowling {
            font-size: 0.95rem;
            font-weight: 500;
            color: #D1FAE5;
            opacity: 0.85;
        }
        .gc-batting-tag {
            background: #F59E0B;
            color: #451A03;
            font-size: 0.62rem;
            font-weight: 800;
            padding: 2px 6px;
            border-radius: 4px;
            letter-spacing: 0.05em;
            margin-left: 2px;
            vertical-align: middle;
        }
        .gc-hero-inn-badge {
            background: rgba(255, 255, 255, 0.16);
            color: #ECFDF5;
            padding: 3px 9px;
            border-radius: 999px;
            font-size: 0.76rem;
            font-weight: 700;
            white-space: nowrap;
        }
        .gc-score-row {
            display: flex;
            align-items: baseline;
            justify-content: space-between;
            gap: 10px;
        }
        .gc-score-main {
            font-size: 2.35rem;
            font-weight: 800;
            line-height: 1.05;
            letter-spacing: -0.03em;
        }
        .gc-overs-main {
            font-size: 1.05rem;
            font-weight: 600;
            color: #A7F3D0;
        }
        .gc-stats-strip {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            margin-top: 10px;
            padding-top: 10px;
            border-top: 1px solid rgba(255, 255, 255, 0.16);
            font-size: 0.82rem;
            color: #ECFDF5;
        }
        .gc-stat-chip {
            background: rgba(255, 255, 255, 0.13);
            padding: 4px 9px;
            border-radius: 8px;
            font-weight: 600;
        }

        /* Second Innings Target-Chasing Scoreboard */
        .gc-hero-chase {
            background: linear-gradient(135deg, #064E3B 0%, #022C22 100%);
            color: #FFFFFF;
            border-radius: 18px;
            padding: 16px 18px;
            box-shadow: 0 8px 26px rgba(6, 78, 59, 0.32);
            margin-bottom: 12px;
            border: 1.5px solid rgba(52, 211, 153, 0.25);
        }
        .gc-chase-header-row {
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            gap: 12px;
            margin-bottom: 10px;
        }
        .gc-target-box {
            background: linear-gradient(135deg, #F59E0B 0%, #D97706 100%);
            color: #FFFFFF;
            padding: 6px 14px;
            border-radius: 12px;
            text-align: center;
            box-shadow: 0 4px 14px rgba(217, 119, 6, 0.38);
            min-width: 86px;
        }
        .gc-target-box-lbl {
            font-size: 0.65rem;
            font-weight: 800;
            letter-spacing: 0.08em;
            color: #FEF3C7;
            text-transform: uppercase;
        }
        .gc-target-box-val {
            font-size: 1.6rem;
            font-weight: 900;
            line-height: 1.05;
            color: #FFFFFF;
        }
        .gc-calc-banner {
            background: rgba(245, 158, 11, 0.18);
            border: 1px solid rgba(245, 158, 11, 0.5);
            color: #FEF3C7;
            border-radius: 10px;
            padding: 8px 12px;
            font-size: 0.98rem;
            font-weight: 600;
            text-align: center;
            margin: 10px 0 12px 0;
            letter-spacing: 0.01em;
        }
        .gc-calc-banner b {
            color: #FFFFFF;
            font-size: 1.12rem;
            font-weight: 800;
        }
        .gc-chase-grid {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 8px;
            padding-top: 10px;
            border-top: 1px solid rgba(255, 255, 255, 0.15);
        }
        .gc-chase-metric {
            background: rgba(255, 255, 255, 0.08);
            border-radius: 8px;
            padding: 6px 4px;
            text-align: center;
        }
        .gc-cm-label {
            font-size: 0.66rem;
            color: #A7F3D0;
            font-weight: 600;
            margin-bottom: 2px;
            text-transform: uppercase;
            letter-spacing: 0.02em;
        }
        .gc-cm-val {
            font-size: 1.05rem;
            font-weight: 800;
            color: #FFFFFF;
        }
        .gc-cm-gold {
            color: #FCD34D;
        }

        /* Crease & Bowler Card */
        .gc-crease-card {
            background: #FFFFFF;
            border: 1px solid #E5E7EB;
            border-radius: 14px;
            padding: 12px 14px;
            margin-bottom: 12px;
            box-shadow: 0 2px 8px rgba(17, 24, 39, 0.04);
        }
        .gc-player-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 5px 0;
            font-size: 0.92rem;
        }
        .gc-player-row + .gc-player-row {
            border-top: 1px dashed #F3F4F6;
        }
        .gc-striker-dot {
            display: inline-block;
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #0F7B45;
            margin-right: 6px;
        }
        .gc-bowler-row {
            margin-top: 6px;
            padding-top: 7px;
            border-top: 1px solid #E5E7EB;
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-size: 0.88rem;
            color: #374151;
        }

        /* Current Over Ball Tracker */
        .gc-over-card {
            background: #FFFFFF;
            border: 1px solid #E5E7EB;
            border-radius: 14px;
            padding: 10px 14px;
            margin-bottom: 12px;
        }
        .gc-over-header {
            font-size: 0.78rem;
            font-weight: 700;
            color: #6B7280;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            margin-bottom: 8px;
        }
        .gc-balls-wrap {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            align-items: center;
        }
        .gc-ball {
            min-width: 38px;
            height: 38px;
            padding: 0 8px;
            border-radius: 999px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-weight: 800;
            font-size: 0.82rem;
            border: 1.5px solid transparent;
        }
        .gc-ball-0 { background: #F3F4F6; color: #4B5563; border-color: #E5E7EB; }
        .gc-ball-run { background: #ECFDF5; color: #065F46; border-color: #A7F3D0; }
        .gc-ball-4 { background: #DBEAFE; color: #1D4ED8; border-color: #93C5FD; }
        .gc-ball-6 { background: #EDE9FE; color: #6D28D9; border-color: #C4B5FD; }
        .gc-ball-wkt { background: #FEE2E2; color: #B91C1C; border-color: #FCA5A5; }
        .gc-ball-ext { background: #FEF3C7; color: #B45309; border-color: #FCD34D; }
        .gc-ball-empty {
            width: 38px;
            height: 38px;
            border-radius: 999px;
            border: 1.5px dashed #D1D5DB;
            background: #FAFAFA;
        }

        /* Scorecard Tables */
        .gc-table {
            width: 100%;
            border-collapse: collapse;
            font-size: 0.85rem;
            background: #FFFFFF;
            border-radius: 12px;
            overflow: hidden;
            border: 1px solid #E5E7EB;
            margin-bottom: 12px;
        }
        .gc-table th {
            background: #1F2937;
            color: #FFFFFF;
            text-align: left;
            padding: 8px 10px;
            font-weight: 600;
            font-size: 0.78rem;
        }
        .gc-table td {
            padding: 8px 10px;
            border-bottom: 1px solid #F3F4F6;
            color: #111827;
        }
        .gc-table tr:last-child td {
            border-bottom: none;
        }
        .gc-num {
            text-align: right !important;
            font-variant-numeric: tabular-nums;
        }
        .gc-dismissal {
            font-size: 0.74rem;
            color: #6B7280;
            display: block;
        }

        /* Result & POTM cards */
        .gc-result-banner {
            background: linear-gradient(135deg, #0F7B45 0%, #065F46 100%);
            color: #FFFFFF;
            border-radius: 16px;
            padding: 18px;
            text-align: center;
            margin-bottom: 14px;
            box-shadow: 0 8px 20px rgba(15, 123, 69, 0.22);
        }
        .gc-potm-card {
            background: #FFFBEB;
            border: 1.5px solid #FCD34D;
            border-radius: 14px;
            padding: 14px 16px;
            margin-bottom: 12px;
        }
        </style>
        """
    )


def render_hero_scoreboard(match: MatchState, inn: InningsState) -> None:
    team = html.escape(inn.batting_team)
    vs_team = html.escape(inn.bowling_team)
    crr = f"{inn.crr:.2f}"

    # Dedicated Second Innings Target-Chasing Scoreboard
    if match.phase == "live_2" and match.target is not None:
        chase = chase_summary(match)
        runs_needed = int(chase["runs_needed"])
        balls_remaining = int(chase["balls_remaining"])
        rrr_val = chase["rrr"]
        rrr_str = "∞" if rrr_val == float("inf") else f"{rrr_val:.2f}"

        if runs_needed > 0:
            calc_text = f"Need <b>{runs_needed}</b> runs in <b>{balls_remaining}</b> balls"
        else:
            calc_text = "<b>Target Reached!</b> Innings Complete"

        st.html(
            f"""
            <div class="gc-hero-chase">
                <div class="gc-chase-header-row">
                    <div>
                        <div class="gc-hero-teams">
                            <span class="gc-team-batting">{team}</span>
                            <span class="gc-batting-tag">BAT</span>
                            <span class="gc-hero-vs">vs</span>
                            <span class="gc-team-bowling">{vs_team}</span>
                        </div>
                        <div class="gc-hero-inn-badge" style="display:inline-block; margin-top:4px;">2nd Innings · Chase</div>
                    </div>
                    <div class="gc-target-box">
                        <div class="gc-target-box-lbl">TARGET</div>
                        <div class="gc-target-box-val">{match.target}</div>
                    </div>
                </div>
                <div class="gc-score-row">
                    <div class="gc-score-main">{inn.total_runs}/{inn.wickets}</div>
                    <div class="gc-overs-main">{inn.overs_str} / {match.total_overs} ov</div>
                </div>
                <div class="gc-calc-banner">
                    {calc_text}
                </div>
                <div class="gc-chase-grid">
                    <div class="gc-chase-metric">
                        <div class="gc-cm-label">Runs Req</div>
                        <div class="gc-cm-val gc-cm-gold">{runs_needed}</div>
                    </div>
                    <div class="gc-chase-metric">
                        <div class="gc-cm-label">Balls Left</div>
                        <div class="gc-cm-val">{balls_remaining}</div>
                    </div>
                    <div class="gc-chase-metric">
                        <div class="gc-cm-label">RRR</div>
                        <div class="gc-cm-val">{rrr_str}</div>
                    </div>
                    <div class="gc-chase-metric">
                        <div class="gc-cm-label">CRR</div>
                        <div class="gc-cm-val">{crr}</div>
                    </div>
                </div>
            </div>
            """
        )
        return

    # First Innings Scoreboard
    inn_num = "1st Innings"
    proj = projected_score(inn, match.total_overs)
    chips = [
        f"<span class='gc-stat-chip'>CRR: {crr}</span>",
        f"<span class='gc-stat-chip'>Projected: {proj}</span>",
        f"<span class='gc-stat-chip'>Extras: {inn.total_extras}</span>",
    ]

    st.html(
        f"""
        <div class="gc-hero">
            <div class="gc-hero-top">
                <div class="gc-hero-teams">
                    <span class="gc-team-batting">{team}</span>
                    <span class="gc-batting-tag">BAT</span>
                    <span class="gc-hero-vs">vs</span>
                    <span class="gc-team-bowling">{vs_team}</span>
                </div>
                <span class="gc-hero-inn-badge">{inn_num}</span>
            </div>
            <div class="gc-score-row">
                <div class="gc-score-main">{inn.total_runs}/{inn.wickets}</div>
                <div class="gc-overs-main">{inn.overs_str} / {match.total_overs} ov</div>
            </div>
            <div class="gc-stats-strip">
                {''.join(chips)}
            </div>
        </div>
        """
    )


def render_crease_card(inn: InningsState) -> None:
    s = inn.batters.get(inn.striker)
    ns = inn.batters.get(inn.non_striker)
    bw = inn.bowlers.get(inn.current_bowler)

    s_name = html.escape(inn.striker)
    ns_name = html.escape(inn.non_striker)
    bw_name = html.escape(inn.current_bowler)

    s_stat = f"<b>{s.runs}</b> ({s.balls})" if s else "<b>0</b> (0)"
    ns_stat = f"<b>{ns.runs}</b> ({ns.balls})" if ns else "<b>0</b> (0)"
    bw_stat = (
        f"<b>{bw.wickets}-{bw.runs_conceded}</b> ({bw.overs_str} ov · Econ {bw.economy:.1f})"
        if bw
        else "<b>0-0</b> (0.0 ov)"
    )

    st.html(
        f"""
        <div class="gc-crease-card">
            <div class="gc-player-row">
                <span><span class="gc-striker-dot"></span><b>{s_name}*</b></span>
                <span>{s_stat}</span>
            </div>
            <div class="gc-player-row">
                <span style="padding-left:14px; color:#4B5563;">{ns_name}</span>
                <span style="color:#4B5563;">{ns_stat}</span>
            </div>
            <div class="gc-bowler-row">
                <span>Bowler: <b>{bw_name}</b></span>
                <span>{bw_stat}</span>
            </div>
        </div>
        """
    )


def _ball_css_class(d: Delivery) -> str:
    if d.is_wicket:
        return "gc-ball-wkt"
    if d.extra_type in ("WD", "NB", "B", "LB"):
        return "gc-ball-ext"
    if d.runs_off_bat == 4:
        return "gc-ball-4"
    if d.runs_off_bat == 6:
        return "gc-ball-6"
    if d.runs_off_bat == 0:
        return "gc-ball-0"
    return "gc-ball-run"


def render_current_over_tracker(inn: InningsState) -> None:
    deliveries = inn.current_over_deliveries()
    remaining_legal = max(0, 6 - inn.current_over_legal_balls)
    over_num = inn.current_over_index + 1

    pills: list[str] = []
    for d in deliveries:
        cls = _ball_css_class(d)
        lbl = html.escape(d.display_label)
        pills.append(f"<span class='gc-ball {cls}'>{lbl}</span>")

    for _ in range(remaining_legal):
        pills.append("<span class='gc-ball-empty'></span>")

    st.html(
        f"""
        <div class="gc-over-card">
            <div class="gc-over-header">Over {over_num} — This Over Only</div>
            <div class="gc-balls-wrap">{''.join(pills)}</div>
        </div>
        """
    )


def render_innings_scorecard(inn: InningsState, title: str) -> None:
    st.markdown(f"#### {title} — {inn.batting_team} ({inn.total_runs}/{inn.wickets} in {inn.overs_str} ov)")

    bat_rows: list[str] = []
    for b in sorted(inn.batters.values(), key=lambda x: x.order):
        if b.balls == 0 and b.runs == 0 and not b.is_out and not b.is_retired_hurt:
            continue
        name = html.escape(b.name)
        dismissal = html.escape(b.dismissal_text)
        bat_rows.append(
            f"<tr>"
            f"<td><b>{name}</b><span class='gc-dismissal'>{dismissal}</span></td>"
            f"<td class='gc-num'><b>{b.runs}</b></td>"
            f"<td class='gc-num'>{b.balls}</td>"
            f"<td class='gc-num'>{b.fours}</td>"
            f"<td class='gc-num'>{b.sixes}</td>"
            f"<td class='gc-num'>{b.strike_rate:.1f}</td>"
            f"</tr>"
        )

    st.html(
        f"""
        <table class="gc-table">
            <thead>
                <tr>
                    <th>Batter</th>
                    <th class="gc-num">R</th>
                    <th class="gc-num">B</th>
                    <th class="gc-num">4s</th>
                    <th class="gc-num">6s</th>
                    <th class="gc-num">SR</th>
                </tr>
            </thead>
            <tbody>{''.join(bat_rows)}</tbody>
        </table>
        """
    )

    st.caption(
        f"Extras: **{inn.total_extras}** (WD {inn.extras_wides}, NB {inn.extras_no_balls}, "
        f"B {inn.extras_byes}, LB {inn.extras_leg_byes})  •  CRR: **{inn.crr:.2f}**"
    )

    bowl_rows: list[str] = []
    for bw in inn.bowlers.values():
        if bw.legal_balls == 0 and bw.wides == 0 and bw.no_balls == 0:
            continue
        name = html.escape(bw.name)
        bowl_rows.append(
            f"<tr>"
            f"<td><b>{name}</b></td>"
            f"<td class='gc-num'>{bw.overs_str}</td>"
            f"<td class='gc-num'>{bw.runs_conceded}</td>"
            f"<td class='gc-num'><b>{bw.wickets}</b></td>"
            f"<td class='gc-num'>{bw.economy:.2f}</td>"
            f"</tr>"
        )

    if bowl_rows:
        st.html(
            f"""
            <table class="gc-table">
                <thead>
                    <tr>
                        <th>Bowler</th>
                        <th class="gc-num">O</th>
                        <th class="gc-num">R</th>
                        <th class="gc-num">W</th>
                        <th class="gc-num">Econ</th>
                    </tr>
                </thead>
                <tbody>{''.join(bowl_rows)}</tbody>
            </table>
            """
        )
