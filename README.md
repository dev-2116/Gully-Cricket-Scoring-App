# Gully Cricket Scorer (Offline-First)

A modern, mobile-first **Gully Cricket Scoring Web App** built with **Python + Streamlit**. Designed for quick street and turf matches with zero squad setup upfront, offline SQLite persistence, accurate cricket rules, persistent player registries, and one-tap PDF/PNG scorecard export.

## Features

- **Quick Match Setup:** Editable team names (default `Alpha` vs `Beta`), batting-first selection, editable overs, and opening player selectors (reusing saved team players or auto-names).
- **Mobile-First Scoring Keypad:**
  - Standard runs: `0`, `1`, `2`, `3`, `4`, `6`.
  - Extras: `WD` (wide with additional run selector), `NB` (no-ball with bat runs selector), `B/LB` (byes & leg byes).
  - Dedicated **`RETIRED HURT`** button: Retires active batter without adding a wicket and saves them for later resumption.
  - Dismissals: **`WKT`** (bowler wickets, run out with completed runs & dismissed batter, hit wicket, etc. without requiring fielder names).
  - Free Strike Swap and exact state snapshot **`UNDO`**.
- **Current-Over Ball Tracker:** Displays only the active over's deliveries with empty slots for remaining legal balls.
- **Dynamic Overs:** Adjust total overs (`+`/`-`) during the 1st innings and at the innings break.
- **Second Innings Chasing Scoreboard:** Prominently highlights the Target, current score, runs required, required run rate (RRR), balls remaining, and a live calculation banner (`Need X runs in Y balls`).
- **Team Name Typography:** Batting team is displayed significantly larger and bolder with a dedicated `BAT` badge to distinguish it at a glance from the bowling team.
- **Team Player Registry:** Remembers all players entered per team and offers them in quick-pick dropdowns across innings and future matches.
- **Innings Break & Summary:** Full batting/bowling figures, ranked Player of the Match and Best Performers, hidden-by-default Analytics charts, and one-tap **PDF / PNG** scorecard downloads.
- **Offline-First:** All active match state and completed match history are automatically stored locally in SQLite (`data/gully_cricket.db`).

## Setup & Run

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Launch the application:**
   ```bash
   streamlit run app.py
   ```
