import json, math, itertools
d = json.load(open("/home/claude/sirr/app/data.json"))
games = sorted(d["games"], key=lambda g: g["date"])
last = d["last_season"]

def prior(team, w):
    if team in last:
        a, b = map(int, last[team].split("-")); p = (a + 0.5) / (a + b + 1)
        return 1500 + w * 400 * math.log10(p / (1 - p))
    return 1500

def run(K, HCA, W, record=False):
    R, ll, n, br, pts = {}, 0, 0, 0, []
    for g in games:
        h, a = g["home"], g["away"]
        for t in (h, a): R.setdefault(t, prior(t, W))
        hca = HCA if g["site"] == "home" else 0
        diff = R[h] + hca - R[a]
        p = 1 / (1 + 10 ** (-diff / 400))
        res = 1 if g["hs"] > g["as"] else 0
        mov = abs(g["hs"] - g["as"])
        if g["date"] >= "2026-12-04":
            ll += -math.log(p if res else 1 - p); br += (p - res) ** 2; n += 1
            pts.append((diff, g["hs"] - g["as"]))
        wdiff = diff if res else -diff
        mult = ((mov + 3) ** 0.8) / (7.5 + 0.006 * wdiff)
        delta = K * mult * (res - p)
        R[h] += delta; R[a] -= delta
    return ll / n, br / n, n, R, pts

best = min((run(K, H, W)[0], K, H, W) for K, H, W in itertools.product(
    [10, 15, 20, 25, 30, 40], [0, 30, 60, 90], [0, 0.25, 0.5, 0.75]))
print("best logloss %.4f K=%s HCA=%s W=%s" % best)
ll, br, n, R, pts = run(*best[1:])
print("brier %.4f over %d games (coin flip 0.25)" % (br, n))
# points per elo
sxy = sum(x * y for x, y in pts); sxx = sum(x * x for x, y in pts)
print("points per 100 elo: %.2f" % (100 * sxy / sxx))
S = [t for v in d["divisions"].values() for t in v]
for t in sorted(S, key=lambda t: -R[t]): print(f"{t:16s} {R[t]:.0f}")
