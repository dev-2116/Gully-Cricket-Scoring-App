"""Core data models for the Gully Cricket Scoring App."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class BatterStats:
    name: str
    runs: int = 0
    balls: int = 0
    fours: int = 0
    sixes: int = 0
    is_out: bool = False
    is_retired_hurt: bool = False
    dismissal_text: str = "not out"
    order: int = 0

    @property
    def strike_rate(self) -> float:
        if self.balls == 0:
            return 0.0
        return round((self.runs / self.balls) * 100.0, 2)


@dataclass
class BowlerStats:
    name: str
    legal_balls: int = 0
    runs_conceded: int = 0
    wickets: int = 0
    wides: int = 0
    no_balls: int = 0
    dots: int = 0

    @property
    def overs_str(self) -> str:
        return f"{self.legal_balls // 6}.{self.legal_balls % 6}"

    @property
    def economy(self) -> float:
        if self.legal_balls == 0:
            return 0.0
        return round(self.runs_conceded / (self.legal_balls / 6.0), 2)


@dataclass
class Delivery:
    over_number: int          # 0-indexed over number
    ball_in_over: int         # 1..6 for legal balls, or current legal ball count for extras
    batter: str
    bowler: str
    runs_off_bat: int = 0
    extra_runs: int = 0
    extra_type: str = ""      # "", "WD", "NB", "B", "LB"
    is_legal: bool = True
    is_wicket: bool = False
    wicket_type: str = ""
    dismissed_batter: str = ""
    display_label: str = "0"  # e.g., "0", "4", "WD", "NB+4", "W"

    @property
    def total_runs(self) -> int:
        return self.runs_off_bat + self.extra_runs


@dataclass
class InningsState:
    batting_team: str
    bowling_team: str
    total_runs: int = 0
    wickets: int = 0
    legal_balls: int = 0
    extras_wides: int = 0
    extras_no_balls: int = 0
    extras_byes: int = 0
    extras_leg_byes: int = 0
    striker: str = ""
    non_striker: str = ""
    current_bowler: str = ""
    need_new_bowler: bool = False
    is_completed: bool = False
    batters: dict[str, BatterStats] = field(default_factory=dict)
    bowlers: dict[str, BowlerStats] = field(default_factory=dict)
    retired_hurt: list[str] = field(default_factory=list)
    deliveries: list[Delivery] = field(default_factory=list)
    fall_of_wickets: list[str] = field(default_factory=list)

    @property
    def total_extras(self) -> int:
        return (
            self.extras_wides
            + self.extras_no_balls
            + self.extras_byes
            + self.extras_leg_byes
        )

    @property
    def overs_str(self) -> str:
        return f"{self.legal_balls // 6}.{self.legal_balls % 6}"

    @property
    def crr(self) -> float:
        if self.legal_balls == 0:
            return 0.0
        return round(self.total_runs / (self.legal_balls / 6.0), 2)

    @property
    def current_over_index(self) -> int:
        return self.legal_balls // 6

    @property
    def current_over_legal_balls(self) -> int:
        return self.legal_balls % 6

    def current_over_deliveries(self) -> list[Delivery]:
        """Return only the deliveries belonging to the active over."""
        if not self.deliveries:
            return []
        target_over = self.current_over_index
        return [d for d in self.deliveries if d.over_number == target_over]


@dataclass
class MatchState:
    match_id: str
    team_a: str = "Alpha"
    team_b: str = "Beta"
    batting_first: str = "Alpha"
    total_overs: int = 6
    phase: str = "setup"  # "setup" | "live_1" | "innings_break" | "live_2" | "completed"
    innings_1: InningsState | None = None
    innings_2: InningsState | None = None
    target: int | None = None
    result_text: str = ""
    undo_stack: list[dict[str, Any]] = field(default_factory=list)
    created_at: str = ""
    updated_at: str = ""

    def active_innings(self) -> InningsState | None:
        if self.phase == "live_1":
            return self.innings_1
        if self.phase == "live_2":
            return self.innings_2
        return None

    def to_dict(self, include_undo: bool = True) -> dict[str, Any]:
        data = asdict(self)
        if not include_undo:
            data["undo_stack"] = []
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MatchState:
        def _parse_innings(raw: dict[str, Any] | None) -> InningsState | None:
            if raw is None:
                return None
            batters = {k: BatterStats(**v) for k, v in raw.get("batters", {}).items()}
            bowlers = {k: BowlerStats(**v) for k, v in raw.get("bowlers", {}).items()}
            deliveries = [Delivery(**d) for d in raw.get("deliveries", [])]
            return InningsState(
                batting_team=raw["batting_team"],
                bowling_team=raw["bowling_team"],
                total_runs=raw.get("total_runs", 0),
                wickets=raw.get("wickets", 0),
                legal_balls=raw.get("legal_balls", 0),
                extras_wides=raw.get("extras_wides", 0),
                extras_no_balls=raw.get("extras_no_balls", 0),
                extras_byes=raw.get("extras_byes", 0),
                extras_leg_byes=raw.get("extras_leg_byes", 0),
                striker=raw.get("striker", ""),
                non_striker=raw.get("non_striker", ""),
                current_bowler=raw.get("current_bowler", ""),
                need_new_bowler=raw.get("need_new_bowler", False),
                is_completed=raw.get("is_completed", False),
                batters=batters,
                bowlers=bowlers,
                retired_hurt=list(raw.get("retired_hurt", [])),
                deliveries=deliveries,
                fall_of_wickets=list(raw.get("fall_of_wickets", [])),
            )

        return cls(
            match_id=data["match_id"],
            team_a=data.get("team_a", "Alpha"),
            team_b=data.get("team_b", "Beta"),
            batting_first=data.get("batting_first", "Alpha"),
            total_overs=data.get("total_overs", 6),
            phase=data.get("phase", "setup"),
            innings_1=_parse_innings(data.get("innings_1")),
            innings_2=_parse_innings(data.get("innings_2")),
            target=data.get("target"),
            result_text=data.get("result_text", ""),
            undo_stack=list(data.get("undo_stack", [])),
            created_at=data.get("created_at", ""),
            updated_at=data.get("updated_at", ""),
        )
