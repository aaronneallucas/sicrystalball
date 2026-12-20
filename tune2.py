import json, math, itertools
d = json.load(open('app/data.json'))
prev = sorted(d['prev_games'], key=lambda g: g['date']); cur = sorted(d['games'], key=lambda g: g['date'])
def season(games, R, G, K0, K1, tau, HCA, start_eval, new_rating=1500):
    ev = []
    for g in games:
        h, a = g['home'], g['away']
        for t in (h, a):
            if t not in R: R[t] = new_rating
            G.setdefault(t, 0)
        diff = R[h] + (HCA if g['site'] == 'home' else 0) - R[a]
        p = 1/(1+10**(-diff/400)); res = 1 if g['hs'] > g['as'] else 0
        if g['date'] >= start_eval: ev.append((p, res))
        mov = abs(g['hs']-g['as']); wd = diff if res else -diff
        k = K1 + (K0-K1)*math.exp(-(G[h]+G[a])/2/tau)
        dl = k*((mov+3)**0.8)/(7.5+0.006*wd)*(res-p); R[h] += dl; R[a] -= dl; G[h] += 1; G[a] += 1
    return ev
def score(ev):
    return (-sum(math.log(p if r else 1-p) for p, r in ev)/len(ev), sum((p-r)**2 for p, r in ev)/len(ev), len(ev))
def run(K0, K1, tau, c, HCA=60, newr=1500):
    R, G = {}, {}
    evp = season(prev, R, G, K0, K1, tau, HCA, '2026-01-01')
    R = {t: 1500 + c*(r-1500) for t, r in R.items()}
    G = {t: 3 for t in R}   # carried-over teams start "a few games in": K a bit lower
    evc = season(cur, R, G, K0, K1, tau, HCA, '2026-12-04', newr)
    evall = season(cur, {t: 1500 + c*(r-1500) for t, r in run.lastR.items()} if hasattr(run,'lastR') else {}, {}, K0, K1, tau, HCA, '0') if False else None
    return score(evp), score(evc), R
best = []
for K0, K1, tau, c in itertools.product([60, 90, 130], [25, 40, 60], [4, 8, 16], [0.4, 0.55, 0.7, 0.85]):
    sp, sc, _ = run(K0, K1, tau, c)
    best.append((sc[0] + sp[0], sc, sp, (K0, K1, tau, c)))
best.sort()
for b in best[:6]: print("cur ll %.4f brier %.4f | prev-Jan ll %.4f brier %.4f | K0,K1,tau,carry=%s" % (b[1][0], b[1][1], b[2][0], b[2][1], b[3]))
print("n cur", best[0][1][2], "n prev eval", best[0][2][2])
