# Aaron's Crystal Ball

Southern Illinois boys basketball forecasts: margin-based ratings with frozen settings (switched from a win/loss Elo on Dec. 22, 2026; tuned on games through Dec. 18, forward test from Dec. 19),
a versioned forecast log, backtests, and season simulations for league titles and holiday tournaments.

Scores and schedules come from [A Baseline View](https://abaselineview.com).

## How an update works

1. Add new scores as a text file in `scores/` (one game per line, `Winner 60, Loser 50`; `A @ B`
   lines mark home teams; `## neutral` … `## end` blocks mark shootouts and tournament sites).
2. Add new tournament games to `schedules_other/shootouts.txt` and brackets to `sims/tournaments.json`.
3. Push. The **Rebuild forecasts and simulations** workflow then runs:
   - `build_data.py` – parses scores and schedules into `app/data.json`
   - `elo.py` – replays every season and saves a new forecast version for every unplayed game
     into `forecast_log.json` (older versions are never changed)
   - `sims.py` – plays out the rest of the season 10,000 times for titles and simulated tournaments, and saves that run's odds to `sim_log.json` for grading later
   - `sim_backtest.py` – tests the simulations on past seasons (titles and win totals)
   It commits the results; GitHub Pages serves the site from the main branch, so that commit updates the live site at https://aaronneallucas.github.io/sicrystalball/.

## Honest grading

A forecast is graded live only if it was saved before tip-off: built from earlier results, and saved
before game day or before noon on game day (each new version records the time it was saved).
Forecasts logged after a game had started are flagged `"late": true` in `forecast_log.json` and count
only in the backtest. Nine Dec. 19 shootout and tournament games, plus two daytime Kaskaskia games,
carry that flag. (Centralia vs. Cahokia, the last Kaskaskia game, was unflagged: it was logged about 4 p.m.,
hours before its evening tip.)

## Run it yourself

```
pip install numpy
python build_data.py && python elo.py && python sims.py
cd app && python -m http.server
```
