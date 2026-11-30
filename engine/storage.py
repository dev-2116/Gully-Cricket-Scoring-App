"""SQLite local persistence for offline-first active match and match history."""

from __future__ import annotations

from datetime import datetime
import json
import os
import re
import sqlite3
from pathlib import Path
from typing import Any

from engine.models import MatchState

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "gully_cricket.db"
_AUTO_NAME_RE = re.compile(r"^(Batter|Bowler)\s+\d+$", re.IGNORECASE)


def _connect(db_path: Path | str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS active_match (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            match_id TEXT NOT NULL,
            state_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS match_history (
            match_id TEXT PRIMARY KEY,
            team_a TEXT NOT NULL,
            team_b TEXT NOT NULL,
            result_text TEXT NOT NULL,
            total_overs INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            state_json TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS team_players (
            team_name TEXT NOT NULL,
            player_name TEXT NOT NULL,
            last_used TEXT NOT NULL,
            PRIMARY KEY (team_name, player_name)
        )
        """
    )
    conn.commit()
    return conn


def _is_real_player_name(name: str) -> bool:
    cleaned = (name or "").strip()
    if not cleaned:
        return False
    return _AUTO_NAME_RE.match(cleaned) is None


def register_team_player(
    team_name: str,
    player_name: str,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> None:
    t_name = (team_name or "").strip()
    p_name = (player_name or "").strip()
    if not t_name or not _is_real_player_name(p_name):
        return
    conn = _connect(db_path)
    try:
        now = datetime.now().isoformat(timespec="seconds")
        conn.execute(
            """
            INSERT INTO team_players (team_name, player_name, last_used)
            VALUES (?, ?, ?)
            ON CONFLICT(team_name, player_name) DO UPDATE SET
                last_used = excluded.last_used
            """,
            (t_name, p_name, now),
        )
        conn.commit()
    finally:
        conn.close()


def get_team_players(
    team_name: str,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> list[str]:
    t_name = (team_name or "").strip()
    if not t_name or not os.path.exists(db_path):
        return []
    conn = _connect(db_path)
    try:
        rows = conn.execute(
            """
            SELECT player_name
            FROM team_players
            WHERE LOWER(team_name) = LOWER(?)
            ORDER BY last_used DESC, player_name ASC
            """,
            (t_name,),
        ).fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()


def _sync_match_players(conn: sqlite3.Connection, match: MatchState) -> None:
    now = datetime.now().isoformat(timespec="seconds")
    for inn in (match.innings_1, match.innings_2):
        if inn is None:
            continue
        for b_name in inn.batters.keys():
            if _is_real_player_name(b_name):
                conn.execute(
                    """
                    INSERT INTO team_players (team_name, player_name, last_used)
                    VALUES (?, ?, ?)
                    ON CONFLICT(team_name, player_name) DO UPDATE SET
                        last_used = excluded.last_used
                    """,
                    (inn.batting_team, b_name.strip(), now),
                )
        for bw_name in inn.bowlers.keys():
            if _is_real_player_name(bw_name):
                conn.execute(
                    """
                    INSERT INTO team_players (team_name, player_name, last_used)
                    VALUES (?, ?, ?)
                    ON CONFLICT(team_name, player_name) DO UPDATE SET
                        last_used = excluded.last_used
                    """,
                    (inn.bowling_team, bw_name.strip(), now),
                )


def save_active_match(match: MatchState, db_path: Path | str = DEFAULT_DB_PATH) -> None:
    conn = _connect(db_path)
    try:
        payload = json.dumps(match.to_dict(include_undo=True))
        conn.execute(
            """
            INSERT INTO active_match (id, match_id, state_json, updated_at)
            VALUES (1, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                match_id = excluded.match_id,
                state_json = excluded.state_json,
                updated_at = excluded.updated_at
            """,
            (match.match_id, payload, match.updated_at),
        )
        if match.phase == "completed":
            history_payload = json.dumps(match.to_dict(include_undo=False))
            conn.execute(
                """
                INSERT INTO match_history (
                    match_id, team_a, team_b, result_text, total_overs,
                    created_at, updated_at, state_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(match_id) DO UPDATE SET
                    result_text = excluded.result_text,
                    total_overs = excluded.total_overs,
                    updated_at = excluded.updated_at,
                    state_json = excluded.state_json
                """,
                (
                    match.match_id,
                    match.team_a,
                    match.team_b,
                    match.result_text,
                    match.total_overs,
                    match.created_at,
                    match.updated_at,
                    history_payload,
                ),
            )
        _sync_match_players(conn, match)
        conn.commit()
    finally:
        conn.close()


def load_active_match(db_path: Path | str = DEFAULT_DB_PATH) -> MatchState | None:
    if not os.path.exists(db_path):
        return None
    conn = _connect(db_path)
    try:
        row = conn.execute("SELECT state_json FROM active_match WHERE id = 1").fetchone()
        if not row:
            return None
        return MatchState.from_dict(json.loads(row[0]))
    finally:
        conn.close()


def clear_active_match(db_path: Path | str = DEFAULT_DB_PATH) -> None:
    if not os.path.exists(db_path):
        return
    conn = _connect(db_path)
    try:
        conn.execute("DELETE FROM active_match WHERE id = 1")
        conn.commit()
    finally:
        conn.close()


def list_match_history(db_path: Path | str = DEFAULT_DB_PATH, limit: int = 20) -> list[dict[str, Any]]:
    if not os.path.exists(db_path):
        return []
    conn = _connect(db_path)
    try:
        rows = conn.execute(
            """
            SELECT match_id, team_a, team_b, result_text, total_overs, created_at, updated_at
            FROM match_history
            ORDER BY updated_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [
            {
                "match_id": r[0],
                "team_a": r[1],
                "team_b": r[2],
                "result_text": r[3],
                "total_overs": r[4],
                "created_at": r[5],
                "updated_at": r[6],
            }
            for r in rows
        ]
    finally:
        conn.close()


def load_history_match(match_id: str, db_path: Path | str = DEFAULT_DB_PATH) -> MatchState | None:
    if not os.path.exists(db_path):
        return None
    conn = _connect(db_path)
    try:
        row = conn.execute(
            "SELECT state_json FROM match_history WHERE match_id = ?",
            (match_id,),
        ).fetchone()
        if not row:
            return None
        return MatchState.from_dict(json.loads(row[0]))
    finally:
        conn.close()
