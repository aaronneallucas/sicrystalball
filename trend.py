"""Tournament odds over time: for each simulated tournament, the chance each team wins it as it stood on every
results day from three weeks before the tournament to its end, using only the results reported by then.
Each day: refit ratings from games through that day, fix the tournament games already played, and simulate the
rest of the tournament (ratings move inside each run by the same simple step the season simulations use).
The last point is replaced by the full season simulation's number, so the chart ends where the page's table does."""
from datetime import date, timedelta
import numpy as np
import elo

N = 3000
P = elo.P
SD = 1.702 * 400 / (np.log(10) * P["S"])   # spread that matches the win-chance formula (about 15 points)

def pair(d, a, b): return (d, frozenset((a, b)))

def sim_one(tr, R0, G0, results, rng):
    teams = sorted({t for g in tr["games"] for t in (g["a"], g["b"]) if ":" not in t})
    ix = {t: i for i, t in enumerate(teams)}
    R = np.tile(np.array([R0.get(t, 1500.0) for t in teams])[:, None], (1, N)); G = np.tile(np.array([float(G0.get(t, 0)) for t in teams])[:, None], (1, N))
    cols = np.arange(N); W, L, place = {}, {}, {}
    wins = np.zeros((len(teams), N)); losses = np.zeros((len(teams), N))
    for g in sorted(tr["games"], key=lambda g: g["date"]):
        side = lambda s: W[s[2:]] if s.startswith("W:") else L[s[2:]] if s.startswith("L:") else np.full(N, ix[s])
        A, B = side(g["a"]), side(g["b"])
        host = ix.get(g.get("host") or tr.get("host"), -1)
        hcol = np.where(B == host, B, A); acol = np.where(B == host, A, B)
        neutral = ~((hcol == host) | (acol == host))
        gap = R[hcol, cols] + np.where(neutral, 0.0, P["HCA"]) - R[acol, cols]
        d = gap / P["S"] + SD * rng.standard_normal(N); won = d > 0
        fixed = results.get(pair(g["date"], teams[A[0]], teams[B[0]])) if (A == A[0]).all() and (B == B[0]).all() else None
        if fixed:
            won = np.full(N, (fixed["hs"] > fixed["as"]) == (fixed["home"] == teams[hcol[0]]))
        else:
            d = np.where(won, np.maximum(1.0, np.round(d)), np.minimum(-1.0, np.round(d)))
            step = elo.sim_step(gap, d, G[hcol, cols], G[acol, cols])
            np.add.at(R, (hcol, cols), step); np.add.at(R, (acol, cols), -step)
        np.add.at(G, (hcol, cols), 1); np.add.at(G, (acol, cols), 1)
        Wn = np.where(won, hcol, acol); Ln = np.where(won, acol, hcol)
        W[g["id"]], L[g["id"]] = Wn, Ln
        np.add.at(wins, (Wn, cols), 1); np.add.at(losses, (Ln, cols), 1)
        if "place" in g: place[g["place"]] = Wn; place[g["place"] + 1] = Ln
    if tr.get("kind") == "rr":   # best record, ties included
        pc = wins / np.maximum(wins + losses, 1); top = np.isclose(pc, pc.max(axis=0)[None, :])
        return {t: float(top[ix[t]].mean()) for t in teams}
    if 1 in place: return {t: float(np.mean(place[1] == ix[t])) for t in teams}
    final = tr["bracket"]["rounds"][-1]["games"][-1] if tr.get("bracket") else tr["games"][-1]["id"]
    return {t: float(np.mean(W[final] == ix[t])) for t in teams}

def build(data, tours, page):
    rng = np.random.default_rng(20261223)
    days = data["hind"]["2026-27"]["days"]; today = data["updated"]
    results = {pair(g["date"], g["home"], g["away"]): g for g in data["games"]}
    out = {}
    for tr in tours:
        ds = sorted(g["date"] for g in tr["games"]); start, end = ds[0], ds[-1]
        lo = (date.fromisoformat(start) - timedelta(days=21)).isoformat()
        pts = [d for d in days if lo <= d < start] or [max([d for d in days if d < start], default=lo)]
        pts += [d for d in days if start <= d <= min(end, today)]
        series = {}
        for d in pts:
            nxt = (date.fromisoformat(d) + timedelta(days=1)).isoformat()
            R, G = elo.ratings_before(data, "games", nxt)
            fixed = {k: v for k, v in results.items() if k[0] <= d}
            for t, p in sim_one(tr, R, G, fixed, rng).items(): series.setdefault(t, []).append(round(p, 4))
        # end where the page's table does
        row = page.get(tr["slug"], {})
        for t in series:
            if t in row: series[t][-1] = row[t]
        out[tr["slug"]] = {"days": pts, "p": series}
    return out
