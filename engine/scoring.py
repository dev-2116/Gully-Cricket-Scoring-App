"""Pure cricket scoring state machine and rules engine."""

from __future__ import annotations

from datetime import datetime
import uuid

from engine.models import (
    BatterStats,
    BowlerStats,
    Delivery,
    InningsState,
    MatchState,
)


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _clean_name(value: str, fallback: str) -> str:
    cleaned = (value or "").strip()
    return cleaned if cleaned else fallback


def _unique_batter_name(innings: InningsState, desired: str) -> str:
    """Ensure a new batter name doesn't collide with an existing batter."""
    base = desired.strip()
    if not base:
        idx = len(innings.batters) + 1
        while f"Batter {idx}" in innings.batters:
            idx += 1
        return f"Batter {idx}"
    if base not in innings.batters:
        return base
    suffix = 2
    while f"{base} ({suffix})" in innings.batters:
        suffix += 1
    return f"{base} ({suffix})"


def _push_undo(match: MatchState) -> None:
    snapshot = match.to_dict(include_undo=False)
    match.undo_stack.append(snapshot)
    if len(match.undo_stack) > 250:
        match.undo_stack = match.undo_stack[-250:]


def _ensure_bowler(innings: InningsState, bowler_name: str) -> BowlerStats:
    if bowler_name not in innings.bowlers:
        innings.bowlers[bowler_name] = BowlerStats(name=bowler_name)
    return innings.bowlers[bowler_name]


def _ensure_batter(innings: InningsState, batter_name: str) -> BatterStats:
    if batter_name not in innings.batters:
        innings.batters[batter_name] = BatterStats(
            name=batter_name,
            order=len(innings.batters) + 1,
        )
    return innings.batters[batter_name]


def _create_innings(
    batting_team: str,
    bowling_team: str,
    striker: str,
    non_striker: str,
    bowler: str,
) -> InningsState:
    s_name = _clean_name(striker, "Batter 1")
    ns_name = _clean_name(non_striker, "Batter 2")
    if s_name.lower() == ns_name.lower():
        ns_name = f"{ns_name} (2)"
    b_name = _clean_name(bowler, "Bowler 1")

    innings = InningsState(
        batting_team=batting_team,
        bowling_team=bowling_team,
        striker=s_name,
        non_striker=ns_name,
        current_bowler=b_name,
    )
    _ensure_batter(innings, s_name)
    _ensure_batter(innings, ns_name)
    _ensure_bowler(innings, b_name)
    return innings


def start_match(
    team_a: str,
    team_b: str,
    batting_first: str,
    total_overs: int,
    striker: str = "",
    non_striker: str = "",
    opening_bowler: str = "",
) -> MatchState:
    t_a = _clean_name(team_a, "Alpha")
    t_b = _clean_name(team_b, "Beta")
    if t_a.lower() == t_b.lower():
        t_b = f"{t_b} 2"

    overs = max(1, min(50, int(total_overs)))
    bat_first = t_a if batting_first == t_a or batting_first == "team_a" else t_b
    bowl_first = t_b if bat_first == t_a else t_a

    innings_1 = _create_innings(
        batting_team=bat_first,
        bowling_team=bowl_first,
        striker=striker,
        non_striker=non_striker,
        bowler=opening_bowler,
    )
    now = _now_iso()
    return MatchState(
        match_id=uuid.uuid4().hex[:12],
        team_a=t_a,
        team_b=t_b,
        batting_first=bat_first,
        total_overs=overs,
        phase="live_1",
        innings_1=innings_1,
        created_at=now,
        updated_at=now,
    )


def can_switch_batting_team(match: MatchState) -> bool:
    if match.phase != "live_1" or match.innings_1 is None:
        return False
    return match.innings_1.legal_balls == 0 and len(match.innings_1.deliveries) == 0


def switch_batting_team(match: MatchState) -> MatchState:
    if not can_switch_batting_team(match) or match.innings_1 is None:
        return match
    _push_undo(match)
    inn = match.innings_1
    inn.batting_team, inn.bowling_team = inn.bowling_team, inn.batting_team
    match.batting_first = inn.batting_team
    match.updated_at = _now_iso()
    return match


def swap_strike(match: MatchState) -> MatchState:
    inn = match.active_innings()
    if inn is None or inn.is_completed:
        return match
    _push_undo(match)
    inn.striker, inn.non_striker = inn.non_striker, inn.striker
    match.updated_at = _now_iso()
    return match


def min_allowed_overs(match: MatchState) -> int:
    inn = match.active_innings()
    if inn is None:
        return 1
    if inn.legal_balls == 0:
        return 1
    if inn.legal_balls % 6 == 0:
        return max(1, inn.legal_balls // 6)
    return (inn.legal_balls // 6) + 1


def edit_total_overs(match: MatchState, delta: int | None = None, new_overs: int | None = None) -> MatchState:
    if match.phase not in ("live_1", "innings_break", "live_2"):
        return match
    target_val = new_overs if new_overs is not None else (match.total_overs + (delta or 0))
    min_ov = min_allowed_overs(match) if match.phase in ("live_1", "live_2") else 1
    target_val = max(min_ov, min(50, int(target_val)))
    if target_val == match.total_overs:
        return match

    _push_undo(match)
    match.total_overs = target_val
    _check_innings_completion(match)
    match.updated_at = _now_iso()
    return match


def set_next_bowler(match: MatchState, bowler_name: str) -> MatchState:
    inn = match.active_innings()
    if inn is None or inn.is_completed:
        return match
    _push_undo(match)
    clean_b = _clean_name(bowler_name, f"Bowler {len(inn.bowlers) + 1}")
    _ensure_bowler(inn, clean_b)
    inn.current_bowler = clean_b
    inn.need_new_bowler = False
    match.updated_at = _now_iso()
    return match


def _finalize_match_result(match: MatchState) -> None:
    if match.innings_1 is None or match.innings_2 is None:
        return
    r1 = match.innings_1.total_runs
    r2 = match.innings_2.total_runs
    w2 = match.innings_2.wickets
    if r2 > r1:
        wkts_left = max(1, 10 - w2) if w2 < 10 else 1
        if w2 < 10:
            match.result_text = (
                f"{match.innings_2.batting_team} won by {wkts_left} "
                f"wicket{'s' if wkts_left != 1 else ''}"
            )
        else:
            match.result_text = f"{match.innings_2.batting_team} won"
    elif r1 > r2:
        diff = r1 - r2
        match.result_text = (
            f"{match.innings_1.batting_team} won by {diff} "
            f"run{'s' if diff != 1 else ''}"
        )
    else:
        match.result_text = "Match Tied!"


def _check_innings_completion(match: MatchState) -> None:
    inn = match.active_innings()
    if inn is None:
        return

    # 2nd innings target chased
    if match.phase == "live_2" and match.target is not None:
        if inn.total_runs >= match.target:
            inn.is_completed = True
            inn.need_new_bowler = False
            match.phase = "completed"
            _finalize_match_result(match)
            return

    # Overs completed
    if inn.legal_balls >= match.total_overs * 6:
        inn.is_completed = True
        inn.need_new_bowler = False
        if match.phase == "live_1":
            match.target = inn.total_runs + 1
            match.phase = "innings_break"
        elif match.phase == "live_2":
            match.phase = "completed"
            _finalize_match_result(match)


def _post_legal_ball_over_check(match: MatchState, inn: InningsState) -> None:
    _check_innings_completion(match)
    if inn.is_completed:
        return
    if inn.legal_balls > 0 and inn.legal_balls % 6 == 0:
        # End of over: rotate strike and prompt for next bowler
        inn.striker, inn.non_striker = inn.non_striker, inn.striker
        inn.need_new_bowler = True


def record_ball(
    match: MatchState,
    runs_off_bat: int = 0,
    extra_type: str = "",
    extra_runs: int = 0,
) -> MatchState:
    """Record a non-wicket delivery (0,1,2,3,4,6, WD, NB, B, LB)."""
    inn = match.active_innings()
    if inn is None or inn.is_completed or inn.need_new_bowler:
        return match

    _push_undo(match)

    striker = _ensure_batter(inn, inn.striker)
    bowler = _ensure_bowler(inn, inn.current_bowler)

    over_idx = inn.current_over_index
    is_legal = extra_type not in ("WD", "NB")

    if extra_type == "WD":
        # Wide: 1 base wide + any additional runs run (all wides/extras)
        total_wides = 1 + extra_runs
        inn.total_runs += total_wides
        inn.extras_wides += total_wides
        bowler.runs_conceded += total_wides
        bowler.wides += 1
        label = "WD" if extra_runs == 0 else f"WD+{extra_runs}"
        # Odd additional runs rotate strike
        if extra_runs % 2 == 1:
            inn.striker, inn.non_striker = inn.non_striker, inn.striker
        inn.deliveries.append(
            Delivery(
                over_number=over_idx,
                ball_in_over=inn.current_over_legal_balls,
                batter=inn.striker,
                bowler=inn.current_bowler,
                runs_off_bat=0,
                extra_runs=total_wides,
                extra_type="WD",
                is_legal=False,
                display_label=label,
            )
        )
    elif extra_type == "NB":
        # No-Ball: 1 NB extra + runs_off_bat
        inn.total_runs += 1 + runs_off_bat
        inn.extras_no_balls += 1
        striker.runs += runs_off_bat
        striker.balls += 1
        if runs_off_bat == 4:
            striker.fours += 1
        elif runs_off_bat == 6:
            striker.sixes += 1
        bowler.runs_conceded += 1 + runs_off_bat
        bowler.no_balls += 1
        label = "NB" if runs_off_bat == 0 else f"NB+{runs_off_bat}"
        inn.deliveries.append(
            Delivery(
                over_number=over_idx,
                ball_in_over=inn.current_over_legal_balls,
                batter=inn.striker,
                bowler=inn.current_bowler,
                runs_off_bat=runs_off_bat,
                extra_runs=1,
                extra_type="NB",
                is_legal=False,
                display_label=label,
            )
        )
        if runs_off_bat % 2 == 1:
            inn.striker, inn.non_striker = inn.non_striker, inn.striker
    elif extra_type in ("B", "LB"):
        # Byes / Leg Byes: legal delivery, team extras, no batter runs, no bowler runs
        inn.total_runs += extra_runs
        if extra_type == "B":
            inn.extras_byes += extra_runs
        else:
            inn.extras_leg_byes += extra_runs
        inn.legal_balls += 1
        striker.balls += 1
        bowler.legal_balls += 1
        label = f"{extra_type}+{extra_runs}" if extra_runs > 1 else f"{extra_type}1"
        if extra_type == "B":
            label = f"B{extra_runs}"
        else:
            label = f"LB{extra_runs}"
        inn.deliveries.append(
            Delivery(
                over_number=over_idx,
                ball_in_over=((inn.legal_balls - 1) % 6) + 1,
                batter=inn.striker,
                bowler=inn.current_bowler,
                runs_off_bat=0,
                extra_runs=extra_runs,
                extra_type=extra_type,
                is_legal=True,
                display_label=label,
            )
        )
        if extra_runs % 2 == 1:
            inn.striker, inn.non_striker = inn.non_striker, inn.striker
    else:
        # Standard legal delivery
        inn.total_runs += runs_off_bat
        inn.legal_balls += 1
        striker.runs += runs_off_bat
        striker.balls += 1
        if runs_off_bat == 4:
            striker.fours += 1
        elif runs_off_bat == 6:
            striker.sixes += 1
        bowler.legal_balls += 1
        bowler.runs_conceded += runs_off_bat
        if runs_off_bat == 0:
            bowler.dots += 1
        inn.deliveries.append(
            Delivery(
                over_number=over_idx,
                ball_in_over=((inn.legal_balls - 1) % 6) + 1,
                batter=inn.striker,
                bowler=inn.current_bowler,
                runs_off_bat=runs_off_bat,
                extra_runs=0,
                extra_type="",
                is_legal=True,
                display_label=str(runs_off_bat),
            )
        )
        if runs_off_bat % 2 == 1:
            inn.striker, inn.non_striker = inn.non_striker, inn.striker

    if is_legal:
        _post_legal_ball_over_check(match, inn)
    else:
        _check_innings_completion(match)

    match.updated_at = _now_iso()
    return match


def _resolve_incoming_batter(
    inn: InningsState,
    new_batter_name: str,
    resume_retired_name: str | None = None,
) -> str:
    if resume_retired_name and resume_retired_name in inn.retired_hurt:
        inn.retired_hurt.remove(resume_retired_name)
        b = _ensure_batter(inn, resume_retired_name)
        b.is_retired_hurt = False
        b.dismissal_text = "not out"
        return resume_retired_name

    clean = new_batter_name.strip()
    if clean and clean in inn.retired_hurt:
        inn.retired_hurt.remove(clean)
        b = _ensure_batter(inn, clean)
        b.is_retired_hurt = False
        b.dismissal_text = "not out"
        return clean

    final_name = _unique_batter_name(inn, clean)
    _ensure_batter(inn, final_name)
    return final_name


def record_wicket(
    match: MatchState,
    category: str,  # "bowler" | "team"
    dismissal_type: str,  # "Bowled", "Caught", "LBW", "Stumped", "Hit Wicket", "Run Out", etc.
    new_batter_name: str = "",
    resume_retired_name: str | None = None,
    runs_completed: int = 0,
    dismissed_role: str = "striker",  # "striker" | "non_striker"
    end_innings_all_out: bool = False,
) -> MatchState:
    inn = match.active_innings()
    if inn is None or inn.is_completed or inn.need_new_bowler:
        return match

    _push_undo(match)

    over_idx = inn.current_over_index
    striker_stats = _ensure_batter(inn, inn.striker)
    bowler_stats = _ensure_bowler(inn, inn.current_bowler)

    # Counts as a legal ball unless Timed Out / Obstructing? Standard: all active wickets count 1 ball
    inn.legal_balls += 1
    striker_stats.balls += 1
    bowler_stats.legal_balls += 1

    if category == "bowler":
        inn.wickets += 1
        bowler_stats.wickets += 1
        bowler_stats.dots += 1
        dismissed_name = inn.striker
        striker_stats.is_out = True
        striker_stats.dismissal_text = f"{dismissal_type.lower()} b {inn.current_bowler}"
        inn.fall_of_wickets.append(
            f"{inn.total_runs}/{inn.wickets} ({dismissed_name}, {inn.overs_str})"
        )
        inn.deliveries.append(
            Delivery(
                over_number=over_idx,
                ball_in_over=((inn.legal_balls - 1) % 6) + 1,
                batter=dismissed_name,
                bowler=inn.current_bowler,
                is_legal=True,
                is_wicket=True,
                wicket_type=dismissal_type,
                dismissed_batter=dismissed_name,
                display_label="W",
            )
        )
        if not end_innings_all_out:
            inn.striker = _resolve_incoming_batter(inn, new_batter_name, resume_retired_name)
    else:
        # Team Wicket (Run Out, Hit Wicket team, Obstructing Field, etc.)
        completed = max(0, min(3, int(runs_completed))) if dismissal_type == "Run Out" else 0
        if completed > 0:
            inn.total_runs += completed
            striker_stats.runs += completed
            bowler_stats.runs_conceded += completed
        else:
            bowler_stats.dots += 1

        inn.wickets += 1
        dismissed_name = inn.striker if dismissed_role == "striker" else inn.non_striker
        dismissed_stats = _ensure_batter(inn, dismissed_name)
        dismissed_stats.is_out = True
        dismissed_stats.dismissal_text = dismissal_type.lower()

        inn.fall_of_wickets.append(
            f"{inn.total_runs}/{inn.wickets} ({dismissed_name}, {inn.overs_str})"
        )
        label = "W" if completed == 0 else f"W+{completed}"
        inn.deliveries.append(
            Delivery(
                over_number=over_idx,
                ball_in_over=((inn.legal_balls - 1) % 6) + 1,
                batter=inn.striker,
                bowler=inn.current_bowler,
                runs_off_bat=completed,
                is_legal=True,
                is_wicket=True,
                wicket_type=dismissal_type,
                dismissed_batter=dismissed_name,
                display_label=label,
            )
        )
        # Rotate strike if odd runs completed before run out
        if completed % 2 == 1:
            inn.striker, inn.non_striker = inn.non_striker, inn.striker
            # Re-evaluate which slot holds the dismissed batter
            if inn.striker == dismissed_name:
                dismissed_role = "striker"
            else:
                dismissed_role = "non_striker"

        if not end_innings_all_out:
            incoming = _resolve_incoming_batter(inn, new_batter_name, resume_retired_name)
            if dismissed_role == "striker":
                inn.striker = incoming
            else:
                inn.non_striker = incoming

    if end_innings_all_out:
        inn.is_completed = True
        inn.need_new_bowler = False
        if match.phase == "live_1":
            match.target = inn.total_runs + 1
            match.phase = "innings_break"
        elif match.phase == "live_2":
            match.phase = "completed"
            _finalize_match_result(match)
    else:
        _post_legal_ball_over_check(match, inn)

    match.updated_at = _now_iso()
    return match


def retire_hurt(
    match: MatchState,
    batter_role: str = "striker",
    new_batter_name: str = "",
    resume_retired_name: str | None = None,
) -> MatchState:
    inn = match.active_innings()
    if inn is None or inn.is_completed:
        return match

    _push_undo(match)

    retiring_name = inn.striker if batter_role == "striker" else inn.non_striker
    retiring_stats = _ensure_batter(inn, retiring_name)
    retiring_stats.is_retired_hurt = True
    retiring_stats.dismissal_text = "retired hurt"
    if retiring_name not in inn.retired_hurt:
        inn.retired_hurt.append(retiring_name)

    incoming = _resolve_incoming_batter(inn, new_batter_name, resume_retired_name)
    if batter_role == "striker":
        inn.striker = incoming
    else:
        inn.non_striker = incoming

    match.updated_at = _now_iso()
    return match


def end_current_innings(match: MatchState) -> MatchState:
    inn = match.active_innings()
    if inn is None or inn.is_completed:
        return match
    _push_undo(match)
    inn.is_completed = True
    inn.need_new_bowler = False
    if match.phase == "live_1":
        match.target = inn.total_runs + 1
        match.phase = "innings_break"
    elif match.phase == "live_2":
        match.phase = "completed"
        _finalize_match_result(match)
    match.updated_at = _now_iso()
    return match


def start_second_innings(
    match: MatchState,
    striker: str = "",
    non_striker: str = "",
    opening_bowler: str = "",
) -> MatchState:
    if match.phase != "innings_break" or match.innings_1 is None:
        return match
    _push_undo(match)
    inn1 = match.innings_1
    match.target = inn1.total_runs + 1
    match.innings_2 = _create_innings(
        batting_team=inn1.bowling_team,
        bowling_team=inn1.batting_team,
        striker=striker,
        non_striker=non_striker,
        bowler=opening_bowler,
    )
    match.phase = "live_2"
    match.updated_at = _now_iso()
    return match


def undo_last_action(match: MatchState) -> MatchState:
    if not match.undo_stack:
        return match
    prev_snapshot = match.undo_stack.pop()
    restored = MatchState.from_dict(prev_snapshot)
    restored.undo_stack = match.undo_stack
    return restored
