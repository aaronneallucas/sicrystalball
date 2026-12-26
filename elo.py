"""Hindsight ratings + forecast log.

Run after build_data.py:  python3 elo.py [YYYY-MM-DD]   (date the forecasts are made; default: today in Chicago)

Each team has one rating. On any day, every team's rating is refit from ALL of this season's games played before
that day at once, so each result is judged against what we now know about the opponent:
    minimize  sum over games ( capped margin - (r_home - r_away + home court) )^2  +  lam * sum over teams (r - prior)^2
The prior is last season's final rating, kept at `carry` of its distance from average (twice across a missing season);
a team new to the data has prior 0 (average). Ratings are shown on a 1500 scale: S rating points = 1 scoreboard point.
Settings were tuned on every game from 2024-25 through Dec. 18, 2026 (2022-23 as warm-up) and frozen Dec. 23, 2026.
Forecasts for a game use only results dated before it, and saved forecasts are never rewritten once game day comes.
"""
import json, math, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
P = {"model": "hindsight", "lam": 0.6, "HCA_pts": 1, "cap": 50, "carry": 0.95, "S": 20}
P["HCA"] = P["HCA_pts"] * P["S"]          # home court in rating points
FROZEN = "2026-12-23"
TUNED_THROUGH = "2026-12-18"
# The season simulations can't refit every team after every simulated game 10,000 times, so inside a simulated
# season ratings move by a simple step after each game instead (miss = margin - predicted, capped). This is less
# predictive than the full refit and is explained on the site.
SIM = {"K0": 0.77, "K1": 0.112, "tau": 4, "cap": 25, "carryGames": 3}
CHAIN = [("prev3_games", "2022-23", 0), ("prev2_games", "2024-25", 2), ("prev_games", "2025-26", 1), ("games", "2026-27", 1)]

def win_p(gap): return 1 / (1 + 10 ** (-gap / 400))

def fit(games, prior, teams=None):
    """Ratings in scoreboard points (0 = average) from `games` (all of one season, before some day), pulled toward prior."""
    teams = sorted({t for g in games for t in (g["home"], g["away"])} | set(prior) | set(teams or []))
    ix = {t: i for i, t in enumerate(teams)}; n = len(teams)
    p = np.array([prior.get(t, 0.0) for t in teams])
    if not games: return {t: float(p[ix[t]]) for t in teams}
    hi = np.array([ix[g["home"]] for g in games]); ai = np.array([ix[g["away"]] for g in games])
    r = np.clip(np.array([g["hs"] - g["as"] for g in games], float), -P["cap"], P["cap"]) - P["HCA_pts"] * np.array([g["site"] == "home" for g in games], float)
    M = P["lam"] * np.eye(n); b = P["lam"] * p.copy(); w = np.ones(len(games))
    np.add.at(M, (hi, hi), w); np.add.at(M, (ai, ai), w); np.add.at(M, (hi, ai), -w); np.add.at(M, (ai, hi), -w)
    np.add.at(b, hi, r); np.add.at(b, ai, -r)
    x = np.linalg.solve(M, b)
    return {t: float(x[ix[t]]) for t in teams}

def chain_priors(data, upto_key):
    """Prior (in points) for the season `upto_key`: each earlier season's final fit, carried forward."""
    prior = {}
    for key, name, gap in CHAIN:
        if key == upto_key: return prior
        games = data.get(key, [])
        if not games: continue
        fin = fit(games, prior)
        nxt = CHAIN[[c[0] for c in CHAIN].index(key) + 1][2]   # seasons between this one and the next
        prior = {t: v * P["carry"] ** nxt for t, v in fin.items()}
    return prior

def to_rating(pts): return {t: 1500 + P["S"] * v for t, v in pts.items()}

def run(data):
    """Current ratings (1500 scale) from every game in data["games"], and points per rating point."""
    prior = chain_priors(data, "games")
    pts = fit(data.get("games", []), prior)
    G = {t: SIM["carryGames"] for t in prior}
    for g in data.get("games", []):
        for t in (g["home"], g["away"]): G[t] = G.get(t, 0) + 1
    run.G = G   # games-played counts (carried teams start 3 games in), for the simulations' in-run steps
    return to_rating(pts), 1 / P["S"]

def ratings_before(data, key, cutoff):
    """1500-scale ratings using season `key`'s games before `cutoff` (and earlier seasons as the prior)."""
    prior = chain_priors(data, key)
    games = [g for g in data.get(key, []) if g["date"] < cutoff]
    G = {t: SIM["carryGames"] for t in prior}
    for g in games:
        for t in (g["home"], g["away"]): G[t] = G.get(t, 0) + 1
    return to_rating(fit(games, prior)), G

def sim_step(gap, margin, gh, ga):
    """In-simulation rating step for the home side (rating points); numbers or numpy arrays."""
    k = SIM["K1"] + (SIM["K0"] - SIM["K1"]) * np.exp(-((gh + ga) / 2) / SIM["tau"])
    return k * np.clip(margin - gap / P["S"], -SIM["cap"], SIM["cap"]) * P["S"]

def walk(data):
    """Walk-forward table for every season. For each game: the rating gap before it (built only from games on earlier
    days), both teams' ratings just before and just after that day's refit, and how much of each team's change came
    from that game itself (the rest of a day's change is the refit learning from other teams' games). Also every
    team's rating after each day's refit, for the rating charts. Past values never change unless an earlier score
    itself is corrected."""
    out = {}
    for key, name, gap in CHAIN:
        games = sorted(data.get(key, []), key=lambda g: g["date"])
        if not games: continue
        prior = chain_priors(data, key)
        teams = sorted({t for g in games for t in (g["home"], g["away"])} | set(prior))
        ix = {t: i for i, t in enumerate(teams)}; n = len(teams)
        p = np.array([prior.get(t, 0.0) for t in teams])
        M = P["lam"] * np.eye(n); b = P["lam"] * p.copy()
        resid = lambda g: float(np.clip(g["hs"] - g["as"], -P["cap"], P["cap"]) - (P["HCA_pts"] if g["site"] == "home" else 0))
        dates = sorted({g["date"] for g in games}); rows = []; k = 0
        x = p.copy(); first = {}; daily = {}
        for di, D in enumerate(dates):
            j = k
            while j < len(games) and games[j]["date"] == D: j += 1
            Minv = np.linalg.inv(M)
            for g in games[k:j]:
                h, a = ix[g["home"]], ix[g["away"]]
                z = Minv[:, h] - Minv[:, a]; dx = z * (resid(g) - (x[h] - x[a])) / (1 + z[h] - z[a])   # this game alone
                g["_own"] = (dx[h] * P["S"], dx[a] * P["S"])
            for g in games[k:j]:
                h, a = ix[g["home"]], ix[g["away"]]; r = resid(g)
                M[h, h] += 1; M[a, a] += 1; M[h, a] -= 1; M[a, h] -= 1; b[h] += r; b[a] -= r
            xa = np.linalg.solve(M, b)
            for g in games[k:j]:
                h, a = ix[g["home"]], ix[g["away"]]
                gp = (x[h] - x[a]) * P["S"] + (P["HCA"] if g["site"] == "home" else 0)
                oh, oa = g.pop("_own")
                rows.append([g["date"], g["home"], g["away"], round(gp, 1), round(1500 + P["S"] * x[h], 1), round(1500 + P["S"] * x[a], 1),
                             round(1500 + P["S"] * xa[h], 1), round(1500 + P["S"] * xa[a], 1), round(oh, 1), round(oa, 1)])
                for t in (g["home"], g["away"]): first.setdefault(t, di)
            for t, i0 in first.items(): daily.setdefault(t, [i0]).append(round(1500 + P["S"] * xa[ix[t]]))
            x = xa; k = j
        out[name] = {"prior": {t: round(1500 + P["S"] * v, 1) for t, v in prior.items()}, "games": rows,
                     "final": {t: round(1500 + P["S"] * x[ix[t]], 1) for t in teams}, "days": dates, "daily": daily}
        if name == "2025-26":   # weekly snapshots last season, for the "how settled" check
            from datetime import date, timedelta
            weekly, d0 = [], date.fromisoformat(dates[0])
            while d0.isoformat() <= dates[-1]:
                idx = max([i for i, x_ in enumerate(dates) if x_ < d0.isoformat()], default=-1)
                r = {t: (v[idx - v[0] + 1] if idx >= v[0] else 1500 + P["S"] * prior.get(t, 0)) for t, v in daily.items()}
                weekly.append({"date": d0.isoformat(), "r": r}); d0 += timedelta(days=7)
            out["snap_2025_26"] = weekly
    return out

def points(data):
    pf, pa, n = {}, {}, {}
    for g in data["games"]:
        for t, f, a in ((g["home"], g["hs"], g["as"]), (g["away"], g["as"], g["hs"])):
            pf[t] = pf.get(t, 0) + f; pa[t] = pa.get(t, 0) + a; n[t] = n.get(t, 0) + 1
    L = sum(pf.values()) / sum(n.values())
    shr = lambda s, t: (s.get(t, 0) + 2 * L) / (n.get(t, 0) + 2)   # 2 games of league average
    return lambda t: (shr(pf, t), shr(pa, t)), L

def forecast(R, ppe, pts, home, away, neutral=False):
    gap = R.get(home, 1500) + (0 if neutral else P["HCA"]) - R.get(away, 1500)
    p, m = win_p(gap), gap * ppe
    (hf, ha), (af, aa) = pts(home), pts(away)
    total = (hf + aa) / 2 + (af + ha) / 2
    return {"p": round(p, 4), "margin": round(m, 1),
            "hs_pred": round(total / 2 + m / 2), "as_pred": round(total / 2 - m / 2)}

if __name__ == "__main__":
    # Append-only log. Every update adds a new version of the forecast for every game not yet played.
    # A version is "pre-game" for a game when the results it was built from end before the game's date.
    # Old versions are never edited or removed; a game's saved forecast stops changing once its day comes.
    from datetime import datetime; from zoneinfo import ZoneInfo
    made = sys.argv[1] if len(sys.argv) > 1 else datetime.now(ZoneInfo("America/Chicago")).strftime("%Y-%m-%d")
    path = os.path.join(ROOT, "app", "data.json")
    data = json.load(open(path))
    through = data["updated"]
    logp = os.path.join(ROOT, "forecast_log.json")
    log = json.load(open(logp)) if os.path.exists(logp) else []
    kept = {(f["date"], f["home"], f["away"]): f for f in log if f["data_through"] == through}
    log = [f for f in log if f["data_through"] != through]
    R, ppe = run(data)
    pts, L = points(data)
    upcoming = [dict(s, conf=True) for s in data["schedule"] if not s["played"]] + \
               [dict(s, conf=False) for s in data["nonconf"]]
    new = []
    now = datetime.now(ZoneInfo("UTC")).strftime("%Y-%m-%dT%H:%MZ")
    for s in sorted(upcoming, key=lambda s: s["date"]):
        if s["date"] <= through: continue
        old = kept.get((s["date"], s["home"], s["away"]))
        if old and s["date"] <= made:   # game day has come: never rewrite its saved forecast
            new.append(old); continue
        f = forecast(R, ppe, pts, s["home"], s["away"], neutral=s.get("neutral", False))
        same = old and abs(old["p"] - f["p"]) < 5e-4 and abs(old["margin"] - f["margin"]) < 0.15
        stamp = {"made": old["made"], "made_at": old.get("made_at")} if same else {"made": made, "made_at": now}
        if not stamp["made_at"]: stamp.pop("made_at")
        new.append({**stamp, "data_through": through, "date": s["date"], "home": s["home"], "away": s["away"],
                    "conf": s["conf"], "neutral": bool(s.get("neutral")), "rated": s["home"] in R and s["away"] in R, **f})
    log = log + new
    # Versions built from data we no longer use (results after `through`, e.g. the archived Sun-Times days) and
    # forecasts for future games that are no longer on any schedule (e.g. archived hsbball.com games) are voided:
    # kept in the log for the record, but off the site.
    live = {(s["date"], s["home"], s["away"]) for s in upcoming}
    for f in log:
        if f.get("void"): continue
        if f["data_through"] > through: f["void"] = "data archived"
        elif f["date"] > through and (f["date"], f["home"], f["away"]) not in live: f["void"] = "game no longer scheduled"
    json.dump(log, open(logp, "w"), indent=1)
    data["forecasts"] = [v for v in log if not v.get("void")]  # games that were never played stay in the log, off the site
    data["hind"] = walk(data)
    data["ratings"] = {t: round(v, 1) for t, v in R.items()}
    data["model"] = {"settings": P, "frozen": FROZEN, "tuned_through": TUNED_THROUGH, "sim": SIM, "ppe": round(ppe, 5), "league_ppg": round(L, 2)}
    json.dump(data, open(path, "w"), separators=(",", ":"))
    games = {(f["date"], f["home"], f["away"]) for f in log}
    print(f"{len(log)} versions for {len(games)} games; {len(new)} added with results through {through}")
