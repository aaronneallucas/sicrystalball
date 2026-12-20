import json, math, random
d = json.load(open('app/data.json'))
S2 = sorted(d['prev2_games'], key=lambda g: g['date']); S1 = sorted(d['prev_games'], key=lambda g: g['date']); S0 = sorted(d['games'], key=lambda g: g['date'])
FROZEN = dict(K0=130, K1=60, tau=8, HCA=60, carry=0.7, cg=3, exp=0.8, newr=1500, damp=0.006)
def season(games, R, G, P, ev, start):
    for g in games:
        h, a = g['home'], g['away']
        for t in (h, a):
            if t not in R: R[t] = P['newr']; G[t] = 0
        gap = R[h] + (P['HCA'] if g['site'] == 'home' else 0) - R[a]
        gap = max(-1200, min(1200, gap))
        p = 1 / (1 + 10 ** (-gap / 400)); res = 1 if g['hs'] > g['as'] else 0
        if ev is not None and g['date'] >= start: ev.append((p - res) ** 2)
        mov = abs(g['hs'] - g['as']); wg = gap if res else -gap
        k = P['K1'] + (P['K0'] - P['K1']) * math.exp(-((G[h] + G[a]) / 2) / P['tau'])
        dl = k * ((mov + 3) ** P['exp']) / max(2.0, 7.5 + P['damp'] * wg) * (res - p)
        R[h] += dl; R[a] -= dl; G[h] += 1; G[a] += 1
def run(P):
    R, G = {}, {}; train, test = [], []
    season(S2, R, G, P, None, '')
    for t in R: R[t] = 1500 + P['carry'] * (R[t] - 1500); G[t] = P['cg']
    season(S1, R, G, P, train, '2025-11-01')          # train: all of last season's games
    for t in R: R[t] = 1500 + P['carry'] * (R[t] - 1500); G[t] = P['cg']
    season(S0, R, G, P, test, '2026-12-04')           # holdout: this season from Dec 4
    return train, test
mean = lambda a: sum(a) / len(a)
random.seed(1)
space = dict(K0=[60, 90, 130, 180, 240], K1=[30, 45, 60, 80, 100], tau=[3, 5, 8, 12, 20], HCA=[0, 30, 60, 90], carry=[0.5, 0.6, 0.7, 0.8, 0.9],
             cg=[0, 3, 6, 10], exp=[0.5, 0.65, 0.8, 1.0], newr=[1350, 1400, 1450, 1500], damp=[0.0, 0.003, 0.006, 0.01])
ftr, fte = run(FROZEN)
print(f"frozen: train {mean(ftr):.4f} (n={len(ftr)})  holdout {mean(fte):.4f} (n={len(fte)})")
best = (mean(ftr), FROZEN, ftr, fte)
for i in range(1500):
    P = {k: random.choice(v) for k, v in space.items()}
    tr, te = run(P)
    if mean(tr) < best[0]: best = (mean(tr), P, tr, te)
# local refinement around best, still judged on training only
for i in range(800):
    P = dict(best[1]); k = random.choice(list(space)); P[k] = random.choice(space[k])
    tr, te = run(P)
    if mean(tr) < best[0]: best = (mean(tr), P, tr, te)
b, P, tr, te = best
print("best on past seasons:", P)
print(f"  train {mean(tr):.4f}  holdout {mean(te):.4f}")
# paired bootstrap on the holdout games: is the new setting really better?
diff = [x - y for x, y in zip(te, fte)]
random.seed(2); boots = sorted(mean([random.choice(diff) for _ in diff]) for _ in range(5000))
print(f"holdout change {mean(diff):+.4f}, 95% interval {boots[125]:+.4f} to {boots[4875]:+.4f}, chance it's worse: {sum(x>0 for x in boots)/5000:.0%}")
json.dump(P, open('/tmp/bestP.json', 'w'))
