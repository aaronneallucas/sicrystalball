"""Frozen model (settings fixed 2026-12-19) + forecast log.

Run after build_data.py:  python3 elo.py YYYY-MM-DD   (date the forecasts are made)
- replays every past season (2022-23 on) and this season exactly as the app does
- writes a forecast (win chance, margin, predicted score) for every unplayed game on/after that date
- forecasts for games already dated before that day are never changed, so the log stays honest
"""
import json, math, os, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
# Margin-based ratings (switched on 2026-12-22). Settings tuned on every game from 2024-25 through Dec. 18, 2026
# (2022-23 as warm-up) and frozen Dec. 22; the forward test runs from Dec. 19 on.
# Ratings are on the familiar 1500 scale: S rating points = 1 point on the scoreboard. A game's expected
# margin is (rating gap incl. home court) / S; after it, both teams move by K x (actual margin - expected),
# with the miss capped at +-cap points, so a team that beats its expected margin goes up even in a loss.
P = {"model": "margin", "K0": 0.77, "K1": 0.112, "tau": 4, "HCA_pts": 1, "cap": 25, "carry": 0.95, "carryGames": 3, "S": 18.5}
P["HCA"] = P["HCA_pts"] * P["S"]          # home court in rating points
FROZEN = "2026-12-22"
SWITCHED = "2026-12-22"
FWD = "2026-12-19"   # forward test start: games from here on are graded on the margin model's forecasts
# the win/loss Elo used for saved forecasts before the switch (kept for the record)
P_OLD = {"model": "elo", "K0": 130, "K1": 60, "tau": 8, "HCA": 60, "carry": 0.7, "carryGames": 3, "frozen": "2026-12-19"}

def delta(gap, margin, gh, ga):
    """Rating change for the home side. gap: home rating - away rating (+ home court); margin: home - away points.
    Works on numbers or numpy arrays."""
    import numpy as np
    k = P["K1"] + (P["K0"] - P["K1"]) * np.exp(-((gh + ga) / 2) / P["tau"])
    miss = np.clip(margin - gap / P["S"], -P["cap"], P["cap"])
    return k * miss * P["S"]

def win_p(gap): return 1 / (1 + 10 ** (-gap / 400))

def run(data):
    R, G = {}, {}
    def update(g):
        gap = R[g["home"]] + (P["HCA"] if g["site"] == "home" else 0) - R[g["away"]]
        d = float(delta(gap, g["hs"] - g["as"], G[g["home"]], G[g["away"]]))
        R[g["home"]] += d; R[g["away"]] -= d; G[g["home"]] += 1; G[g["away"]] += 1
        return gap
    # oldest season first; "gap" = seasons since the one before it (2023-24 is missing, so 2022-23 -> 2024-25 is 2)
    chain = [("prev3_games", 0), ("prev2_games", 2), ("prev_games", 1)]
    started = False
    for key, gap in chain:
        games = data.get(key, [])
        if not games: continue
        if started:
            for t in R: R[t] = 1500 + P["carry"] ** gap * (R[t] - 1500); G[t] = P["carryGames"]
        for g in sorted(games, key=lambda g: g["date"]):
            for t in (g["home"], g["away"]): R.setdefault(t, 1500); G.setdefault(t, 0)
            update(g)
        started = True
    if started:
        for t in R: R[t] = 1500 + P["carry"] * (R[t] - 1500); G[t] = P["carryGames"]
    sxy = sxx = 0
    for g in sorted(data["games"], key=lambda g: g["date"]):
        for t in (g["home"], g["away"]):
            if t not in R: R[t] = 1500; G[t] = 0
        gap = update(g)
        sxy += gap * (g["hs"] - g["as"]); sxx += gap * gap
    run.G = G   # games-played counts, for the simulations
    return R, 1 / P["S"]   # points per rating point is fixed by the model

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
    # A version is "pre-game" for a game when the results it was built from end before the game's date
    # (data_through < game date). Old versions are never edited or removed.
    # the day the forecasts are saved, in Southern Illinois time (a game on this same day isn't graded live)
    from datetime import datetime; from zoneinfo import ZoneInfo
    made = sys.argv[1] if len(sys.argv) > 1 else datetime.now(ZoneInfo("America/Chicago")).strftime("%Y-%m-%d")
    path = os.path.join(ROOT, "app", "data.json")
    data = json.load(open(path))
    through = data["updated"]
    logp = os.path.join(ROOT, "forecast_log.json")
    log = json.load(open(logp)) if os.path.exists(logp) else []
    # forward-test regrade: margin-model forecasts for games from Dec. 19 through today, each built only from
    # results dated before that game (the settings were tuned through Dec. 18). Made once, then kept as they are.
    retro = [f for f in log if f.get("retro")]; log = [f for f in log if not f.get("retro")]
    for f in log: f.setdefault("data_through", "2026-12-18")   # first batch (made Dec. 19) used results through Dec. 18
    # rerunning with the same results replaces only that same version, so reruns don't stack duplicates
    # a game whose forecast comes out the same keeps the save date it first had
    kept = {(f["date"], f["home"], f["away"]): f for f in log if f["data_through"] == through}
    log = [f for f in log if f["data_through"] != through]
    R, ppe = run(data)
    pts, L = points(data)
    upcoming = [dict(s, conf=True) for s in data["schedule"] if not s["played"]] + \
               [dict(s, conf=False) for s in data["nonconf"]]
    new = []
    for s in sorted(upcoming, key=lambda s: s["date"]):
        if s["date"] <= through: continue
        f = forecast(R, ppe, pts, s["home"], s["away"], neutral=s.get("neutral", False))
        old = kept.get((s["date"], s["home"], s["away"]))
        same = old and abs(old["p"] - f["p"]) < 5e-4 and abs(old["margin"] - f["margin"]) < 0.15
        if old and s["date"] <= made:
            # a game on or before today already has its saved forecast for these results; a rerun
            # (for example after adding older seasons' scores) never rewrites it once tip-off day has come
            new.append(old); continue
        stamp = {"made": old["made"], "made_at": old.get("made_at")} if same else {"made": made, "made_at": datetime.now(ZoneInfo("UTC")).strftime("%Y-%m-%dT%H:%MZ")}
        if not stamp["made_at"]: stamp.pop("made_at")
        new.append({**stamp, "data_through": through, "date": s["date"], "home": s["home"], "away": s["away"],
                    "conf": s["conf"], "neutral": bool(s.get("neutral")), "rated": s["home"] in R and s["away"] in R, "model": P["model"], **f})
    log = log + new
    have = {(f["date"], f["home"], f["away"]) for f in retro}
    want = sorted({(f["date"], f["home"], f["away"], f["conf"], f["neutral"]) for f in log
                   if FWD <= f["date"] <= made and not f.get("void")})
    for date, home, away, conf, neu in want:
        if (date, home, away) in have: continue
        before = dict(data, games=[g for g in data["games"] if g["date"] < date])
        Rb, ppe_b = run(before)
        ptsb, _ = points(before)
        thr = max(g["date"] for g in before["games"])
        f = forecast(Rb, ppe_b, ptsb, home, away, neutral=neu)
        retro.append({"made": made, "made_at": datetime.now(ZoneInfo("UTC")).strftime("%Y-%m-%dT%H:%MZ"), "data_through": thr,
                      "date": date, "home": home, "away": away, "conf": conf, "neutral": neu,
                      "rated": home in Rb and away in Rb, "model": P["model"], "retro": True, **f})
    log = log + retro
    json.dump(log, open(logp, "w"), indent=1)
    data["forecasts"] = [v for v in log if not v.get("void")]  # games that were never played stay in the log, off the site
    data["model"] = {"settings": P, "frozen": FROZEN, "switched": SWITCHED, "old": P_OLD, "ppe": round(ppe, 5), "league_ppg": round(L, 2)}
    json.dump(data, open(path, "w"), indent=1)
    games = {(f["date"], f["home"], f["away"]) for f in log}
    print(f"{len(log)} versions for {len(games)} games; {len(new)} added with results through {through}")
