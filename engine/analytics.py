"""Match calculations, analytics datasets, and Player of the Match ranking."""

from __future__ import annotations

from dataclasses import dataclass

from engine.models import InningsState, MatchState


@dataclass
class PlayerImpact:
    name: str
    team: str
    runs: int
    balls: int
    fours: int
    sixes: int
    wickets: int
    runs_conceded: int
    overs: str
    points: float
    summary: str


def projected_score(innings: InningsState, total_overs: int) -> int:
    if innings.legal_balls == 0:
        return 0
    return round((innings.total_runs / (innings.legal_balls / 6.0)) * total_overs)


def chase_summary(match: MatchState) -> dict[str, int | float]:
    """Return runs_needed, balls_remaining, and rrr for 2nd innings."""
    inn = match.innings_2
    target = match.target or 0
    if inn is None:
        return {"runs_needed": target, "balls_remaining": match.total_overs * 6, "rrr": 0.0}
    runs_needed = max(0, target - inn.total_runs)
    balls_remaining = max(0, (match.total_overs * 6) - inn.legal_balls)
    if balls_remaining == 0:
        rrr = float("inf") if runs_needed > 0 else 0.0
    else:
        rrr = round(runs_needed / (balls_remaining / 6.0), 2)
    return {
        "runs_needed": runs_needed,
        "balls_remaining": balls_remaining,
        "rrr": rrr,
    }


def required_run_rate(target: int, total_overs: int) -> float:
    if total_overs <= 0:
        return 0.0
    return round(target / float(total_overs), 2)


def per_over_progression(innings: InningsState) -> list[dict[str, int | float | str]]:
    """Build per-over cumulative runs and over runs for worm/bar charts."""
    if not innings.deliveries:
        return []
    max_over = max(d.over_number for d in innings.deliveries)
    rows: list[dict[str, int | float | str]] = []
    cum_runs = 0
    cum_wkts = 0
    for ov in range(max_over + 1):
        ov_deliveries = [d for d in innings.deliveries if d.over_number == ov]
        ov_runs = sum(d.total_runs for d in ov_deliveries)
        ov_wkts = sum(1 for d in ov_deliveries if d.is_wicket)
        cum_runs += ov_runs
        cum_wkts += ov_wkts
        rows.append(
            {
                "over": ov + 1,
                "over_label": f"Ov {ov + 1}",
                "over_runs": ov_runs,
                "cumulative_runs": cum_runs,
                "wickets": ov_wkts,
                "cumulative_wickets": cum_wkts,
                "team": innings.batting_team,
            }
        )
    return rows


def run_distribution(innings: InningsState) -> dict[str, int]:
    """Count runs by category (Dots, Singles/2s/3s, 4s, 6s, Extras)."""
    dots = 0
    singles_twos_threes = 0
    fours = 0
    sixes = 0
    extras = innings.total_extras

    for d in innings.deliveries:
        if d.extra_type in ("WD", "B", "LB"):
            continue
        if d.runs_off_bat == 0 and d.extra_type == "":
            dots += 1
        elif d.runs_off_bat in (1, 2, 3):
            singles_twos_threes += d.runs_off_bat
        elif d.runs_off_bat == 4:
            fours += 4
        elif d.runs_off_bat == 6:
            sixes += 6

    return {
        "Dots (balls)": dots,
        "1s / 2s / 3s": singles_twos_threes,
        "Fours (runs)": fours,
        "Sixes (runs)": sixes,
        "Extras": extras,
    }


def rank_best_performers(match: MatchState) -> list[PlayerImpact]:
    """Rank all players across both innings by match impact points."""
    players: dict[tuple[str, str], PlayerImpact] = {}

    def _get(name: str, team: str) -> PlayerImpact:
        key = (name, team)
        if key not in players:
            players[key] = PlayerImpact(
                name=name,
                team=team,
                runs=0,
                balls=0,
                fours=0,
                sixes=0,
                wickets=0,
                runs_conceded=0,
                overs="0.0",
                points=0.0,
                summary="",
            )
        return players[key]

    for inn in (match.innings_1, match.innings_2):
        if inn is None:
            continue
        for b in inn.batters.values():
            if b.balls == 0 and b.runs == 0:
                continue
            p = _get(b.name, inn.batting_team)
            p.runs += b.runs
            p.balls += b.balls
            p.fours += b.fours
            p.sixes += b.sixes
            # Batting points: 1 pt/run + boundary bonuses + strike rate bonus
            bat_pts = b.runs + (b.fours * 1.0) + (b.sixes * 2.0)
            if b.runs >= 30:
                bat_pts += 10.0
            if b.runs >= 50:
                bat_pts += 15.0
            if b.balls >= 6 and b.strike_rate >= 150.0:
                bat_pts += 6.0
            p.points += bat_pts

        for bw in inn.bowlers.values():
            if bw.legal_balls == 0 and bw.wides == 0 and bw.no_balls == 0:
                continue
            p = _get(bw.name, inn.bowling_team)
            p.wickets += bw.wickets
            p.runs_conceded += bw.runs_conceded
            p.overs = bw.overs_str
            # Bowling points: 22 pts/wicket + dot ball bonus + economy bonus
            bowl_pts = (bw.wickets * 22.0) + (bw.dots * 1.0)
            if bw.wickets >= 3:
                bowl_pts += 12.0
            if bw.legal_balls >= 6 and bw.economy <= 6.0:
                bowl_pts += 8.0
            p.points += bowl_pts

    ranked = list(players.values())
    for p in ranked:
        parts: list[str] = []
        if p.balls > 0 or p.runs > 0:
            parts.append(f"{p.runs}({p.balls})")
        if p.wickets > 0 or p.overs != "0.0":
            parts.append(f"{p.wickets}/{p.runs_conceded} ({p.overs} ov)")
        p.summary = " • ".join(parts) if parts else "Played"
        p.points = round(p.points, 1)

    ranked.sort(key=lambda x: (-x.points, -x.wickets, -x.runs))
    return ranked
