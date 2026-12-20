"""Backtest of the season simulations.

For past seasons with complete schedules, stop the clock at a few dates, rebuild the ratings from only the
games played before that date, simulate the rest of that season (the games that were actually played), and
compare with what happened:
  - league and division titles: title chances vs. who actually won (or shared) the title
  - win totals: each team's simulated wins over its remaining games vs. its actual wins
Run after elo.py:  python3 sim_backtest.py   (adds "simtest" to app/data.json)
"""
import json, math, os
import numpy as np
import elo

ROOT = os.path.dirname(os.path.abspath(__file__))
P = elo.P
N = 4000
rng = np.random.default_rng(20261220)
SEASONS = [("prev3_games", "2022-23", 0), ("prev2_games", "2024-25", 2), ("prev_games", "2025-26", 1), ("games", "2026-27", 1)]
CHECKS = {"2022-23": ["2022-12-20", "2023-01-10", "2023-01-31"],
          "2024-25": ["2024-12-20", "2025-01-10"],            # the archived copy stops Jan. 24: win totals only
          "2025-26": ["2025-12-20", "2026-01-10", "2026-01-31"]}
TITLE_SEASONS = {"2022-23", "2025-26"}   # seasons whose regular season is complete in the data

def ratings_at(data, season, cutoff):
    """Replay every season up to `cutoff` in the target season, exactly like elo.run()."""
    R, G = {}, {}
    sxy = sxx = 0.0
    started = False
    for key, name, gap in SEASONS:
        games = sorted(data.get(key, []), key=lambda g: g["date"])
        if not games: continue
        if started:
            for t in R: R[t] = 1500 + P["carry"] ** gap * (R[t] - 1500); G[t] = P["carryGames"]
        for g in games:
            if name == season and g["date"] >= cutoff: break
            for t in (g["home"], g["away"]): R.setdefault(t, 1500.0); G.setdefault(t, 0)
            gp = R[g["home"]] + (P["HCA"] if g["site"] == "home" else 0) - R[g["away"]]
            p, res, mov = elo.win_p(gp), (1 if g["hs"] > g["as"] else 0), abs(g["hs"] - g["as"])
            k = P["K1"] + (P["K0"] - P["K1"]) * math.exp(-((G[g["home"]] + G[g["away"]]) / 2) / P["tau"])
            d = k * ((mov + 3) ** 0.8) / (7.5 + 0.006 * (gp if res else -gp)) * (res - p)
            R[g["home"]] += d; R[g["away"]] -= d; G[g["home"]] += 1; G[g["away"]] += 1
            sxy += gp * (g["hs"] - g["as"]); sxx += gp * gp
        started = True
        if name == season: break
    return R, G, (sxy / sxx if sxx else 0.03)

def inv_norm(p):
    a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01, -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00]
    dd = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00]
    p = np.clip(p, 1e-6, 1 - 1e-6); out = np.empty_like(p)
    lo, hi = p < 0.02425, p > 1 - 0.02425; mid = ~(lo | hi)
    q = np.sqrt(-2 * np.log(p[lo])); out[lo] = (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((dd[0]*q+dd[1])*q+dd[2])*q+dd[3])*q+1)
    q = np.sqrt(-2 * np.log(1 - p[hi])); out[hi] = -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((dd[0]*q+dd[1])*q+dd[2])*q+dd[3])*q+1)
    q = p[mid] - 0.5; r = q * q
    out[mid] = (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)
    return out

def simulate(R0, G0, ppe, games):
    """Hot simulation of `games` (in date order); returns {game index: bool array home-won}."""
    teams = sorted(set(R0) | {t for g in games for t in (g["home"], g["away"])})
    ix = {t: i for i, t in enumerate(teams)}
    R = np.tile(np.array([R0.get(t, 1500.0) for t in teams])[:, None], (1, N))
    G = np.tile(np.array([float(G0.get(t, 0)) for t in teams])[:, None], (1, N))
    cols = np.arange(N); out = []
    for g in games:
        h, a = ix[g["home"]], ix[g["away"]]
        gap = R[h] + (P["HCA"] if g["site"] == "home" else 0.0) - R[a]
        p = 1 / (1 + 10 ** (-gap / 400)); m = gap * ppe; z = inv_norm(p)
        sd = np.where(np.abs(z) > 0.05, np.clip(np.abs(m) / np.maximum(np.abs(z), 1e-9), 8.0, 25.0), 14.0)
        d = m + sd * rng.standard_normal(N); won = d > 0
        mov = np.maximum(1.0, np.abs(np.round(d)))
        k = P["K1"] + (P["K0"] - P["K1"]) * np.exp(-((G[h] + G[a]) / 2) / P["tau"])
        delta = k * ((mov + 3) ** 0.8) / (7.5 + 0.006 * np.where(won, gap, -gap)) * (won.astype(float) - p)
        R[h] += delta; R[a] -= delta; G[h] += 1; G[a] += 1
        out.append(won)
    return out

def units_for(data):
    us = []
    for c in data["conferences"]:
        if c["name"] == "Independents": continue
        mem = {t: dv["name"] for dv in c["divisions"] for t in dv["teams"]}
        named = any(dv["name"] for dv in c["divisions"])
        for dv in c["divisions"]:
            us.append({"conf": c["name"], "div": dv["name"] if named else "", "teams": set(dv["teams"]), "mem": mem, "by_div": named})
    return us

def counts(u, g):
    if g["site"] == "neutral": return False
    h, a = g["home"], g["away"]
    if h not in u["mem"] or a not in u["mem"]: return False
    if u["by_div"] and u["mem"][h] != u["mem"][a]: return False
    return h in u["teams"] or a in u["teams"]

def main():
    data = json.load(open(os.path.join(ROOT, "app", "data.json")))
    units = units_for(data)
    races, wins_rows = [], []
    for key, season, _ in SEASONS:
        if season not in CHECKS: continue
        allg = sorted(data[key], key=lambda g: g["date"])
        for cut in CHECKS[season]:
            before = [g for g in allg if g["date"] < cut]; after = [g for g in allg if g["date"] >= cut]
            if len(after) < 20: continue
            R0, G0, ppe = ratings_at(data, season, cut)
            won = simulate(R0, G0, ppe, after)
            # ---- win totals over each team's remaining games ----
            sim_w, act_w, ng = {}, {}, {}
            for g, w in zip(after, won):
                for t, ww, aw in ((g["home"], w, g["hs"] > g["as"]), (g["away"], ~w, g["as"] > g["hs"])):
                    sim_w[t] = sim_w.get(t, 0) + ww.astype(np.int16); act_w[t] = act_w.get(t, 0) + int(aw); ng[t] = ng.get(t, 0) + 1
            for t in sim_w:
                if ng[t] < 3: continue
                x = sim_w[t]; a = act_w[t]
                pit = float(np.mean(x < a) + 0.5 * np.mean(x == a))   # where the real total fell in the simulated spread
                wins_rows.append({"season": season, "cut": cut, "team": t, "games": ng[t], "proj": round(float(x.mean()), 2), "actual": a,
                                  "lo50": int(np.percentile(x, 25)), "hi50": int(np.percentile(x, 75)), "pit": round(pit, 4)})
            # ---- titles ----
            if season not in TITLE_SEASONS: continue
            for u in units:
                rec_now = {}; rec_end = {}
                for g in before:
                    if counts(u, g):
                        for t, ww in ((g["home"], g["hs"] > g["as"]), (g["away"], g["as"] > g["hs"])):
                            if t in u["teams"]: rec_now.setdefault(t, [0, 0])[0 if ww else 1] += 1
                left = [(g, w) for g, w in zip(after, won) if counts(u, g)]
                if not left: continue
                ts = sorted({t for g, _ in left for t in (g["home"], g["away"]) if t in u["teams"]} | set(rec_now))
                if len(ts) < 3: continue
                for g in allg:
                    if counts(u, g):
                        for t, ww in ((g["home"], g["hs"] > g["as"]), (g["away"], g["as"] > g["hs"])):
                            if t in u["teams"]: rec_end.setdefault(t, [0, 0])[0 if ww else 1] += 1
                W = {t: np.full(N, rec_now.get(t, [0, 0])[0], dtype=np.int16) for t in ts}
                L = {t: np.full(N, rec_now.get(t, [0, 0])[1], dtype=np.int16) for t in ts}
                for g, w in left:
                    for t, ww in ((g["home"], w), (g["away"], ~w)):
                        if t in W: W[t] = W[t] + ww; L[t] = L[t] + ~ww
                pct = np.stack([W[t] / np.maximum(W[t] + L[t], 1) for t in ts])
                top = np.isclose(pct, pct.max(axis=0)[None, :])
                prob = {t: float(top[i].mean()) for i, t in enumerate(ts)}
                endp = {t: (rec_end.get(t, [0, 0])[0] / max(1, sum(rec_end.get(t, [0, 0])))) for t in ts}
                best = max(endp.values()); champs = [t for t in ts if abs(endp[t] - best) < 1e-9]
                nowp = {t: (rec_now.get(t, [0, 0])[0] / max(1, sum(rec_now.get(t, [0, 0])))) if sum(rec_now.get(t, [0, 0])) else None for t in ts}
                played = [v for v in nowp.values() if v is not None]
                leaders = [t for t in ts if played and nowp[t] is not None and abs(nowp[t] - max(played)) < 1e-9]
                name = u["conf"] + (f" {u['div']}" if u["div"] else "")
                races.append({"season": season, "cut": cut, "race": name, "teams": len(ts), "left": len(left),
                              "probs": {t: round(p, 4) for t, p in sorted(prob.items(), key=lambda kv: -kv[1])},
                              "champs": champs, "leaders": leaders})
    # ---- summaries ----
    def brier(r, kind):
        n = r["teams"]; ts = list(r["probs"])
        if kind == "model": p = r["probs"]
        elif kind == "equal": p = {t: 1 / n for t in ts}
        else: p = {t: (1 / len(r["leaders"]) if t in r["leaders"] else 0.0) for t in ts} if r["leaders"] else {t: 1 / n for t in ts}
        # with shared titles more than one team can be "1"; score each team's title as its own yes/no event
        return sum((p[t] - (1 if t in r["champs"] else 0)) ** 2 for t in ts) / n
    tb = {k: round(float(np.mean([brier(r, k) for r in races])), 4) if races else None for k in ("model", "equal", "leader")}
    fav_won = sum(1 for r in races if next(iter(r["probs"])) in r["champs"])
    bins = []
    pairs = [(p, 1 if t in r["champs"] else 0) for r in races for t, p in r["probs"].items()]
    for lo, hi in [(0, 0.05), (0.05, 0.2), (0.2, 0.4), (0.4, 0.6), (0.6, 0.8), (0.8, 1.01)]:
        xs = [(p, o) for p, o in pairs if lo <= p < hi]
        if xs: bins.append({"lo": lo, "hi": hi, "n": len(xs), "said": round(sum(p for p, _ in xs) / len(xs), 4), "won": round(sum(o for _, o in xs) / len(xs), 4)})
    pits = [w["pit"] for w in wins_rows]
    wsum = {"n": len(wins_rows), "mae": round(float(np.mean([abs(w["proj"] - w["actual"]) for w in wins_rows])), 2) if wins_rows else None,
            "below": sum(1 for x in pits if x < 0.25), "inside": sum(1 for x in pits if 0.25 <= x <= 0.75), "above": sum(1 for x in pits if x > 0.75),
            "by_season": {s: {"n": sum(1 for w in wins_rows if w["season"] == s), "mae": round(float(np.mean([abs(w["proj"] - w["actual"]) for w in wins_rows if w["season"] == s])), 2)} for s in sorted({w["season"] for w in wins_rows})}}
    # simple baseline for win totals: the team's win rate so far times its remaining games
    data["simtest"] = {"n": N, "checks": CHECKS, "titles": {"races": races, "brier": tb, "fav_won": fav_won, "bins": bins},
                       "wins": wsum, "win_rows": wins_rows}
    json.dump(data, open(os.path.join(ROOT, "app", "data.json"), "w"), separators=(",", ":"))
    print(f"title races: {len(races)}, Brier model {tb['model']} vs equal {tb['equal']} vs leader {tb['leader']}, favorite won {fav_won}")
    print("bins", bins)
    print(f"win totals: {wsum['n']} team-checkpoints, MAE {wsum['mae']}, below/in/above {wsum['below']}/{wsum['inside']}/{wsum['above']}")

if __name__ == "__main__":
    main()
