"""Season simulations: league/division titles and bracket tournaments.

Run after elo.py:  python3 sims.py
Plays the rest of the schedule N times with the frozen model. Ratings move inside each simulated
season ("hot" simulation), so a team that wins its early simulated games is stronger later in that
same run, which keeps the spread of outcomes honest. Results go into app/data.json under "sims".
"""
import json, math, os
import numpy as np
import elo

ROOT = os.path.dirname(os.path.abspath(__file__))
N = 10000
P = elo.P
TREND_FROM = "2026-12-22"   # first results date simulated with the current (hindsight) ratings
SD_FLOOR, SD_CAP, SD_EVEN = 8.0, 25.0, 14.0   # margin spread around the predicted margin
rng = np.random.default_rng(20261220)

def pair(d, a, b): return (d,) + tuple(sorted((a, b)))

# Finished tournaments from earlier this season: results are in scores/p11232026_tournaments.txt, where
# "## neutral NAME" blocks hold neutral-site games and "A @ Host" lines mark the host's home games.
FINISHED_HOSTS = {"Centralia Christ Our Rock Lutheran": "CORL Turkey Fest", "Cerro Gordo/Bement": "Cerro Gordo Turkey Tournament",
    "Cobden": "Cobden Thanksgiving Tournament", "Danville Schlarman": "Danville Schlarman Topper Classic", "Du Quoin": "Du Quoin Tip-Off Classic",
    "Hamilton County": "Hamilton County Foxes Invitational", "Mt. Pulaski": "Mt. Pulaski Thanksgiving Tournament", "Mulberry Grove": "Mulberry Grove Turkey Tournament",
    "Neoga": "Neoga Mary Sur Thanksgiving Shootout", "New Berlin": "New Berlin Turkey Tournament", "North Greene": "North Greene Spartan Classic",
    "Roxana": "Roxana Hoopsgiving Classic", "Trico": "Trico Pioneer Invitational", "Vienna": "Vienna The Classic Turkey Tournament"}
FINISHED_FILES = ["p11232026_tournaments.txt"]

def completed_tournaments(canon):
    import re
    line_re = re.compile(r"^(.+?)\s+(\d+),\s*(.+?)\s+(\d+)(?:\s*\((\d?OT)\))?\s*$")
    T = {}
    for fn in FINISHED_FILES:
        date = None; block = None; host_next = None
        for raw in open(os.path.join(ROOT, "scores", fn)):
            l = raw.strip()
            if not l: continue
            if l.startswith("# "):
                m, d, y = l[2:].split("/"); date = f"{y}-{m}-{d}"; continue
            if l.startswith("## neutral"): block = re.sub(r"\s*\(at .*\)$", "", l[len("## neutral"):].strip()); continue
            if l.startswith("## end"): block = None; continue
            if " @ " in l and "," not in l:
                host_next = canon(l.split(" @ ")[1].strip()); continue
            m = line_re.match(l)
            if not m: continue
            a, as_, b, bs = canon(m.group(1)), int(m.group(2)), canon(m.group(3)), int(m.group(4))
            if block: name, host = block, None
            elif host_next and host_next in (a, b): name, host = FINISHED_HOSTS.get(host_next), host_next
            else: continue
            host_next = None
            if not name: continue
            t = T.setdefault(name, {"name": name, "games": []})
            t["games"].append({"date": date, "a": a, "b": b, "as": as_, "bs": bs, "host": host})
    out = []
    host_of = {v: canon(k) for k, v in FINISHED_HOSTS.items()}
    for name, t in T.items():
        gs = sorted(t["games"], key=lambda g: g["date"])
        rec = {}
        for g in gs:
            w, l = (g["a"], g["b"]) if g["as"] > g["bs"] else (g["b"], g["a"])
            rec.setdefault(w, [0, 0])[0] += 1; rec.setdefault(l, [0, 0])[1] += 1
        slug = "done-" + "".join(ch.lower() if ch.isalnum() else "-" for ch in name).strip("-")
        out.append({"slug": slug, "name": name, "host": host_of.get(name, ""), "start": gs[0]["date"], "end": gs[-1]["date"],
                    "games": gs, "records": {k: v for k, v in sorted(rec.items(), key=lambda kv: (-kv[1][0], kv[1][1]))}})
    return sorted(out, key=lambda t: (t["end"], t["name"]), reverse=True)

# Shootouts: one-day events of unrelated games at one site. Played ones come from "## neutral NAME" blocks in the
# score files whose name says Shootout or Hoopfest (plus the host's own game on the "A @ Host" line right after
# the block); upcoming ones come from the top of schedules_other/shootouts.txt.
SHOOTOUT_NAMES = {("2026-12-22", "Marion"): "Marion Southern Illinois Shootout", ("2027-01-16", "St. Elmo/Brownstown"): "St. Elmo Shootout",
                  ("2027-02-06", "East Alton-Wood River"): "East Alton-Wood River State Farm Shootout"}
def shootouts(canon):
    import re, glob
    line_re = re.compile(r"^(.+?)\s+(\d+),\s*(.+?)\s+(\d+)(?:\s*\((\d?OT)\))?\s*$")
    slugify = lambda x: "so-" + "".join(ch.lower() if ch.isalnum() else "-" for ch in x).strip("-").replace("--", "-")
    clean = lambda n: re.sub(r"^At\s+", "", re.sub(r"\s*@\s*.*$", "", n)).strip()
    S = {}
    def get(date, name, host=None):
        k = (date, clean(name).lower())
        if k not in S: S[k] = {"name": clean(name), "date": date, "host": host, "games": []}
        if host and not S[k]["host"]: S[k]["host"] = host
        return S[k]
    for path in sorted(glob.glob(os.path.join(ROOT, "scores", "p*.txt"))):
        date = None; block = None; last = None; pend_host = None
        for raw in open(path):
            l = raw.strip()
            if not l: continue
            if l.startswith("# "): m, d, y = l[2:].split("/"); date = f"{y}-{m}-{d}"; last = None; continue
            if l.startswith("## neutral"):
                nm = l[len("## neutral"):].strip()
                block = nm if re.search(r"shootout|hoopfest", nm, re.I) else None
                last = None; continue
            if l.startswith("## end"):
                last = block; block = None; continue
            if " @ " in l and "," not in l:
                pend_host = canon(l.split(" @ ")[1].strip()) if last else None; continue
            m = line_re.match(l)
            if not m: last = None; continue
            a, as_, b, bs = canon(m.group(1)), int(m.group(2)), canon(m.group(3)), int(m.group(4))
            if block: so, host = get(date, block), None
            elif last and pend_host in (a, b): so, host = get(date, last, pend_host), pend_host
            else: last = None; pend_host = None; continue
            pend_host = None
            if not any({g["a"], g["b"]} == {a, b} for g in so["games"]):
                so["games"].append({"date": date, "a": a, "b": b, "as": as_, "bs": bs, "host": host})
            if not block: last = None
    for raw in open(os.path.join(ROOT, "schedules_other", "shootouts.txt")):
        if raw.startswith("# ----"): break          # the rest of the file is tournaments
        if raw.startswith("#") or "|" not in raw: continue
        d, h, mt = [x.strip() for x in raw.split("|")]
        a, b = [canon(x.strip()) for x in mt.split(" vs. ")]
        hc = canon(h)
        name = SHOOTOUT_NAMES.get((d, h)) or (clean(h) if h.lower().endswith("shootout") else f"{clean(h)} Shootout")
        so = get(d, name)
        host = hc if hc in (a, b) else None
        if host and not so["host"]: so["host"] = host
        if not so["host"] and not h.lower().endswith("college"): so["host"] = hc
        if not any({g["a"], g["b"]} == {a, b} for g in so["games"]):
            so["games"].append({"date": d, "a": a, "b": b, "host": host})
    out = []
    for so in S.values():
        if not so["games"]: continue
        so["slug"] = slugify(f"{so['name']} {so['date']}")
        so["games"].sort(key=lambda g: "as" in g)
        out.append(so)
    return sorted(out, key=lambda s: s["date"])

def main():
    data = json.load(open(os.path.join(ROOT, "app", "data.json")))
    R0, ppe = elo.run(data); G0 = elo.run.G
    # build_data.py runs its whole build on import, so load only its name table and canon()
    src = open(os.path.join(ROOT, "build_data.py")).read()
    ns = {"__file__": os.path.join(ROOT, "build_data.py")}; exec(src[:src.index("def sched_date")], ns); canon = ns["canon"]
    all_tours = json.load(open(os.path.join(ROOT, "sims", "tournaments.json")))
    for tr in all_tours:
        for g in tr["games"]:
            for k in ("a", "b"):
                if ":" not in g[k]: g[k] = canon(g[k])
    tours = [t for t in all_tours if t.get("simulate", True)]   # the rest are listed, not simulated yet
    teams = sorted(set(R0) | {t for tr in tours for g in tr["games"] for t in (g["a"], g["b"]) if ":" not in t})
    ix = {t: i for i, t in enumerate(teams)}
    R = np.tile(np.array([R0.get(t, 1500.0) for t in teams])[:, None], (1, N))
    G = np.tile(np.array([float(G0.get(t, 0)) for t in teams])[:, None], (1, N))

    # games still to play: the newest forecast of every logged game without a result
    have = {pair(g["date"], g["home"], g["away"]) for g in data["games"]}
    latest = {}
    for f in data["forecasts"]:
        k = pair(f["date"], f["home"], f["away"])
        if k in have: continue
        if k not in latest or f["data_through"] > latest[k]["data_through"]: latest[k] = f
    # bracket tournaments play out their own games below; round robins and pools are ordinary scheduled games
    brackets = [t for t in tours if t.get("kind", "bracket") == "bracket"]
    rrs = [t for t in tours if t.get("kind") == "rr"]
    tour_first = {pair(g["date"], g["a"], g["b"]) for tr in brackets for g in tr["games"] if ":" not in g["a"]}
    results = {pair(g["date"], g["home"], g["away"]): g for g in data["games"]}
    rr_key = {pair(g["date"], g["a"], g["b"]): tr["slug"] for tr in rrs for g in tr["games"]}
    rr_out = {tr["slug"]: [] for tr in rrs}   # (home, away, won array) per game, played or simulated
    remaining = sorted((f for k, f in latest.items() if k not in tour_first), key=lambda f: f["date"])

    # inverse of the normal curve, vectorized: turns a win chance into how many spreads the predicted margin is from even
    def inv_norm(p):
        # Acklam's rational approximation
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

    def play_fast(h, a, neutral):
        cols = np.arange(N)
        rh, ra = R[h, cols], R[a, cols]
        gap = rh + (0.0 if neutral else P["HCA"]) - ra
        p = 1 / (1 + 10 ** (-gap / 400))
        m = gap * ppe
        z = inv_norm(p)
        sd = np.where(np.abs(z) > 0.05, np.clip(np.abs(m) / np.maximum(np.abs(z), 1e-9), SD_FLOOR, SD_CAP), SD_EVEN)
        d = m + sd * rng.standard_normal(N)
        won = d > 0
        d = np.where(won, np.maximum(1.0, np.round(d)), np.minimum(-1.0, np.round(d)))
        delta = elo.sim_step(gap, d, G[h, cols], G[a, cols])
        R[h, cols] += delta; R[a, cols] -= delta
        G[h, cols] += 1; G[a, cols] += 1
        return won

    # ---- league membership and current records (same rules as the Standings tab) ----
    units = []   # one per title: a division where divisions are named, else the whole league
    for c in data["conferences"]:
        if c["name"] == "Independents": continue
        mem = {t: dv["name"] for dv in c["divisions"] for t in dv["teams"]}
        named = any(dv["name"] for dv in c["divisions"])
        for dv in c["divisions"]:
            units.append({"conf": c["name"], "div": dv["name"] if named else "", "teams": dv["teams"], "mem": mem, "by_div": named})
    for u in units:
        u["w"] = {t: 0 for t in u["teams"]}; u["l"] = {t: 0 for t in u["teams"]}
        for g in data["games"]:
            if g["site"] == "neutral": continue
            h, a = g["home"], g["away"]
            if h in u["mem"] and a in u["mem"] and (h in u["w"] or a in u["w"]):
                if u["by_div"] and u["mem"][h] != u["mem"][a]: continue
                for t, won in ((h, g["hs"] > g["as"]), (a, g["as"] > g["hs"])):
                    if t in u["w"]: (u["w"] if won else u["l"])[t] += 1
        u["sw"] = {t: np.full(N, u["w"][t], dtype=np.int32) for t in u["teams"]}
        u["sl"] = {t: np.full(N, u["l"][t], dtype=np.int32) for t in u["teams"]}
        u["left"] = []
    overall_w = {t: np.zeros(N, dtype=np.int32) for t in teams}
    overall_l = {t: np.zeros(N, dtype=np.int32) for t in teams}

    def counts_for(u, h, a, neutral):
        if neutral or h not in u["mem"] or a not in u["mem"]: return False
        if u["by_div"] and u["mem"][h] != u["mem"][a]: return False
        return h in u["w"] or a in u["w"]

    # ---- events in date order: scheduled games, then each tournament game on its date ----
    events = [(f["date"], 0, "game", f) for f in remaining]
    # tournaments are simulated afterward with the exact refit (tsim.py), starting from today's fit
    # ---- tournaments: exact refit after every simulated game (tsim.py) ----
    import tsim
    base, Minv, gix = tsim.season_inverse(data)
    trng = np.random.default_rng(20261224)
    events.sort(key=lambda e: (e[0], e[1]))
    tstate = {tr["slug"]: {"W": {}, "L": {}, "place": {}} for tr in tours}

    for date, _, kind, obj in events:
        if kind == "game":
            f = obj; h, a = f["home"], f["away"]
            if h not in ix or a not in ix: continue
            won = play_fast(ix[h], ix[a], f.get("neutral", False))
            k_ = pair(f["date"], h, a)
            pass
            overall_w[h] += won; overall_l[h] += ~won; overall_w[a] += ~won; overall_l[a] += won
            for u in units:
                if counts_for(u, h, a, f.get("neutral", False)):
                    u["left"].append(f)
                    for t, w in ((h, won), (a, ~won)):
                        if t in u["sw"]: u["sw"][t] += w; u["sl"][t] += ~w
        else:
            tr, g = obj; st = tstate[tr["slug"]]
            def side(s):
                if s.startswith("W:"): return st["W"][s[2:]]
                if s.startswith("L:"): return st["L"][s[2:]]
                return np.full(N, ix[s])
            A, B = side(g["a"]), side(g["b"])
            host = ix.get(g.get("host") or tr.get("host"), -1)   # a game's own host (two-gym events), else the tournament's
            # the host plays at home; every other game is neutral. Play row-wise with gathered ratings.
            cols = np.arange(N)
            hcol = np.where(B == host, B, A); acol = np.where(B == host, A, B)   # put the host on the home side
            neutral = ~((hcol == host) | (acol == host))
            rh, ra = R[hcol, cols], R[acol, cols]
            gap = rh + np.where(neutral, 0.0, P["HCA"]) - ra
            p = 1 / (1 + 10 ** (-gap / 400)); m = gap * ppe; z = inv_norm(p)
            sd = np.where(np.abs(z) > 0.05, np.clip(np.abs(m) / np.maximum(np.abs(z), 1e-9), SD_FLOOR, SD_CAP), SD_EVEN)
            d = m + sd * rng.standard_normal(N); won = d > 0
            fixed = results.get(pair(g["date"], teams[A[0]], teams[B[0]])) if (A == A[0]).all() and (B == B[0]).all() else None
            if fixed:   # already played: use the real result (ratings already include it)
                won = np.full(N, (fixed["hs"] > fixed["as"]) == (fixed["home"] == teams[hcol[0]]))
                d = np.where(won, 1.0, -1.0) * abs(fixed["hs"] - fixed["as"])
            d = np.where(won, np.maximum(1.0, np.round(d)), np.minimum(-1.0, np.round(d)))
            delta = elo.sim_step(gap, d, G[hcol, cols], G[acol, cols])
            if fixed: delta = np.zeros(N)
            np.add.at(R, (hcol, cols), delta); np.add.at(R, (acol, cols), -delta)
            np.add.at(G, (hcol, cols), 1); np.add.at(G, (acol, cols), 1)
            W = np.where(won, hcol, acol); L = np.where(won, acol, hcol)
            st["W"][g["id"]], st["L"][g["id"]] = W, L
            st.setdefault("pairs", {})[g["id"]] = (A, B, np.where(won == (hcol == A), A, B))
            if "place" in g: st["place"][g["place"]] = W; st["place"][g["place"] + 1] = L

    for tr in tours:
        field, tg, place = tsim.simulate(tr, base, Minv, gix, results, trng, N)
        gl = np.array([ix[t] for t in field])   # tournament-local index -> season-sim index
        st = tstate[tr["slug"]]
        if tr.get("kind") == "rr":
            for g in tr["games"]:
                A, Bs, Wn, Ln, hc, ac, won = tg[g["id"]]
                rr_out[tr["slug"]].append((field[hc[0]], field[ac[0]], won))
        else:
            for gid, (A, Bs, Wn, Ln, hc, ac, won) in tg.items():
                st["W"][gid], st["L"][gid] = gl[Wn], gl[Ln]
                st.setdefault("pairs", {})[gid] = (gl[A], gl[Bs], gl[Wn])
            for p_, v in place.items(): st["place"][p_] = gl[v]
    out = {"run": data["updated"], "n": N, "tournaments": [], "titles": [], "pending": []}
    for tr in all_tours:
        if tr.get("simulate", True): continue
        field = sorted({t for g in tr["games"] for t in (g["a"], g["b"])})
        out["pending"].append({k: v for k, v in tr.items() if k != "simulate"} | {"field": field})
    # ---- round robins and pools: tournament records ----
    for tr in rrs:
        field = sorted({t for g in tr["games"] for t in (g["a"], g["b"])})
        W = {t: np.zeros(N, dtype=np.int32) for t in field}; L = {t: np.zeros(N, dtype=np.int32) for t in field}
        now = {t: [0, 0] for t in field}
        for h, a, won in rr_out[tr["slug"]]:
            W[h] += won; L[h] += ~won; W[a] += ~won; L[a] += won
        for g in tr["games"]:
            r = results.get(pair(g["date"], g["a"], g["b"]))
            if r:
                w, l = (r["home"], r["away"]) if r["hs"] > r["as"] else (r["away"], r["home"])
                now[w][0] += 1; now[l][1] += 1
        Wm = np.stack([W[t] for t in field]); Lm = np.stack([L[t] for t in field])
        pct = Wm / np.maximum(Wm + Lm, 1)
        top = np.isclose(pct, pct.max(axis=0)[None, :]); nt = top.sum(axis=0)
        ngames = {t: sum(1 for g in tr["games"] if t in (g["a"], g["b"])) for t in field}
        rows = []
        for i, t in enumerate(field):
            dist = [round(float(np.mean(W[t] == k)), 4) for k in range(ngames[t] + 1)]
            rows.append({"team": t, "now": now[t], "games": ngames[t], "proj_w": round(float(W[t].mean()), 2),
                         "best": round(float(top[i].mean()), 4), "outright": round(float((top[i] & (nt == 1)).mean()), 4), "wins": dist,
                         "unbeaten": round(float(np.mean(L[t] == 0)), 4)})
        rows.sort(key=lambda r: (-r["best"], -r["proj_w"]))
        out["tournaments"].append({k: v for k, v in tr.items() if k != "simulate"} | {"teams": rows, "shared": round(float((nt > 1).mean()), 4)})
    # ---- bracket tournaments ----
    for tr in brackets:
        st = tstate[tr["slug"]]
        field = [t for g in tr["games"] for t in (g["a"], g["b"]) if ":" not in t]
        rows = []
        main_only = tr.get("main_only")
        for t in field:
            if main_only: rows.append({"team": t}); continue
            pl = [float(np.mean(st["place"][k] == ix[t])) for k in range(1, len(field) + 1)]
            rows.append({"team": t, "place": [round(x, 4) for x in pl],
                         "avg_place": round(sum((k + 1) * x for k, x in enumerate(pl)), 2)})
        # chance to reach each later game and how each game's matchup could look
        games = []
        for g in tr["games"]:
            A, B, Wn = st["pairs"][g["id"]]
            reach = {}
            for t in field:
                i = ix[t]; r = float(np.mean((A == i) | (B == i)))
                if r > 0: reach[t] = {"in": round(r, 4), "win": round(float(np.mean(Wn == i)), 4)}
            # most common pairings
            key = np.minimum(A, B) * 10000 + np.maximum(A, B)
            u, c = np.unique(key, return_counts=True)
            top = sorted(zip(c, u), reverse=True)[:6]
            mus = []
            for cnt, kk in top:
                x, y = teams[kk // 10000], teams[kk % 10000]
                sel = key == kk
                mus.append({"a": x, "b": y, "share": round(cnt / N, 4), "a_wins": round(float(np.mean(Wn[sel] == ix[x])), 4)})
            games.append({**g, "reach": reach, "matchups": mus})
        # chance to win each round of the main bracket
        rounds = []
        if tr.get("bracket"):
            ids = [tr["bracket"]["order"]] + [rd["games"] for rd in tr["bracket"]["rounds"]]
            names = ["First round"] + [rd["name"] for rd in tr["bracket"]["rounds"]]
            for nm, gids in zip(names, ids): rounds.append({"name": nm, "games": gids})
        gby = {g["id"]: g for g in games}
        for r in rows:
            t = r["team"]
            r["round_wins"] = [round(sum(gby[g]["reach"].get(t, {}).get("win", 0) for g in rd["games"]), 4) for rd in rounds]
            if main_only:
                r["champ"] = r["round_wins"][-1] if rounds else 0
                r["final"] = round(sum(gby[g]["reach"].get(t, {}).get("in", 0) for g in rounds[-1]["games"]), 4) if rounds else 0
                r["semi"] = r["round_wins"][0]
                r["avg_place"] = None
            else:
                r["final"] = round(r["place"][0] + r["place"][1], 4)
                r["semi"] = round(sum(r["place"][:4]), 4)
                r["champ"] = r["place"][0]
        rows.sort(key=lambda r: (-r["champ"], -sum(r["round_wins"])))
        tr = dict(tr); tr["rounds"] = [rd["name"] for rd in rounds]
        out["tournaments"].append({k: v for k, v in tr.items() if k not in ("games", "simulate")} | {"teams": rows, "games": games})
    # ---- titles ----
    for u in units:
        ts = u["teams"]
        if not ts: continue
        W = np.stack([u["sw"][t] for t in ts]); L = np.stack([u["sl"][t] for t in ts])
        GP = W + L
        pct = np.where(GP > 0, W / np.maximum(GP, 1), 0.0)
        best = pct.max(axis=0)
        top = np.isclose(pct, best[None, :])
        nt = top.sum(axis=0)
        left = {}
        for f in u["left"]:
            for t in (f["home"], f["away"]):
                if t in u["w"]: left[t] = left.get(t, 0) + 1
        rows = []
        for i, t in enumerate(ts):
            rows.append({"team": t, "w": u["w"][t], "l": u["l"][t], "left": left.get(t, 0),
                         "proj_w": round(float(W[i].mean()), 2), "proj_l": round(float(L[i].mean()), 2),
                         "title": round(float(top[i].mean()), 4), "outright": round(float((top[i] & (nt == 1)).mean()), 4),
                         "season_w": round(float(overall_w[t].mean()), 1), "season_l": round(float(overall_l[t].mean()), 1)})
        rows.sort(key=lambda r: (-r["title"], -r["proj_w"]))
        seen = set(); games_left = []
        for f in u["left"]:
            k = pair(f["date"], f["home"], f["away"])
            if k in seen: continue
            seen.add(k); games_left.append({"date": f["date"], "home": f["home"], "away": f["away"]})
        name = u["conf"] + (f" {u['div']}" if u["div"] else "")
        slug = "title-" + "".join(ch.lower() if ch.isalnum() else "-" for ch in name).strip("-")
        out["titles"].append({"slug": slug, "conf": u["conf"], "div": u["div"], "by_div": u["by_div"], "teams": rows,
                              "games_left": games_left, "shared_any": round(float((nt > 1).mean()), 4)})
    out["completed"] = completed_tournaments(canon)
    out["shootouts"] = shootouts(canon)
    # tip times: schedules_other/times.txt, plus any "time" on a tournament game with both teams known
    times = {}
    for raw in open(os.path.join(ROOT, "schedules_other", "times.txt")):
        if raw.startswith("#") or raw.count("|") != 2: continue
        d, mt, tm = [x.strip() for x in raw.split("|")]
        a, b = [canon(x.strip()) for x in mt.split(" vs. ")]
        times["|".join([d] + sorted([a, b]))] = tm
    for tr in all_tours:
        for g in tr["games"]:
            if g.get("time") and ":" not in g["a"]: times.setdefault("|".join([g["date"]] + sorted([g["a"], g["b"]])), g["time"])
    out["times"] = times
    # forward test: keep every run's title and tournament odds so they can be graded once the season plays out
    log_path = os.path.join(ROOT, "sim_log.json")
    log = json.load(open(log_path)) if os.path.exists(log_path) else []
    entry = {"run": out["run"], "titles": {t["slug"]: {r["team"]: r["title"] for r in t["teams"] if r["title"] > 0} for t in out["titles"]},
             "tournaments": {t["slug"]: {r["team"]: (r.get("best") if t.get("kind") == "rr" else r["place"][0] if r.get("place") else r.get("champ", 0)) for r in t["teams"]} for t in out["tournaments"]}}
    log = [e for e in log if e["run"] != out["run"]] + [entry]   # one entry per results date; a rerun replaces it
    json.dump(log, open(log_path, "w"), separators=(",", ":"))
    out["log_runs"] = [e["run"] for e in log]
    # chance to win each tournament over time: each update's own full simulation, from the current model's first run on
    out["trend"] = {}
    for e in log:
        if e["run"] < TREND_FROM: continue
        for slug, odds in e.get("tournaments", {}).items():
            tr = out["trend"].setdefault(slug, {"days": [], "p": {}})
            tr["days"].append(e["run"])
            for team, p in odds.items(): tr["p"].setdefault(team, [None] * (len(tr["days"]) - 1)).append(p)
            for team in tr["p"]:
                if len(tr["p"][team]) < len(tr["days"]): tr["p"][team].append(None)
    data["sims"] = out
    json.dump(data, open(os.path.join(ROOT, "app", "data.json"), "w"), separators=(",", ":"))
    for t in out["tournaments"]:
        top = t["teams"][0]
        print(f"{t['name']}: {top['team']} " + (f"best record {top['best']:.1%}" if t.get("kind") == "rr" else f"champion {top['champ']:.1%}"))
    for t in out["titles"][:3]:
        print(t["conf"], t["div"], [(r["team"], r["title"]) for r in t["teams"][:3]], len(t["games_left"]), "games left")

if __name__ == "__main__":
    main()
