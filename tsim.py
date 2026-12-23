"""Exact refit for tournament simulations.

The ratings are a ridge least-squares fit of every game this season. Adding one more game changes the fit by a
rank-one update, and only the two teams in that game enter it, so a tournament can be simulated with the full
refitting rule while tracking just its own teams' block of the inverse matrix, for all runs at once:
    z = B[:, i] - B[:, j];  den = 1 + z[i] - z[j];  x += z * (r - (x_i - x_j)) / den;  B -= z z^T / den
where B is the inverse of the fit's normal matrix restricted to the tournament's teams, x their ratings (points),
and r the game's capped margin minus home court. This gives exactly the ratings a full refit would after each
simulated game. Games already played are in the fit already, so they're just copied as they finished.
"""
import numpy as np
import elo

P = elo.P
SD = 1.702 * 400 / (np.log(10) * P["S"])   # spread of final margins around the prediction (about 15 points)

def pair(d, a, b): return (d,) + tuple(sorted((a, b)))   # same key as sims.py

def season_inverse(data):
    """Today's fit (points) and the inverse of its normal matrix, over every team in the fit."""
    prior = elo.chain_priors(data, "games")
    games = data["games"]
    teams = sorted({t for g in games for t in (g["home"], g["away"])} | set(prior))
    ix = {t: i for i, t in enumerate(teams)}; n = len(teams)
    M = P["lam"] * np.eye(n)
    for g in games:
        h, a = ix[g["home"]], ix[g["away"]]
        M[h, h] += 1; M[a, a] += 1; M[h, a] -= 1; M[a, h] -= 1
    fitp = elo.fit(games, prior)
    return {t: fitp.get(t, 0.0) for t in teams}, np.linalg.inv(M), ix

def simulate(tr, base, Minv, gix, results, rng, N, coin=False):
    """Returns (team list, per game id: (A, B, W, L) index arrays over runs, placement dict)."""
    field = sorted({t for g in tr["games"] for t in (g["a"], g["b"]) if ":" not in t})
    k = len(field); loc = {t: i for i, t in enumerate(field)}
    # block of the inverse for these teams (a team new to the data has no games: its row is just the prior weight)
    B0 = np.zeros((k, k))
    for a_, ta in enumerate(field):
        for b_, tb in enumerate(field):
            if ta in gix and tb in gix: B0[a_, b_] = Minv[gix[ta], gix[tb]]
            elif a_ == b_: B0[a_, b_] = 1 / P["lam"]
    B = np.tile(B0[None], (N, 1, 1)); x = np.tile(np.array([base.get(t, 0.0) for t in field])[None], (N, 1))
    runs = np.arange(N); W, L, place, games = {}, {}, {}, {}
    for g in sorted(tr["games"], key=lambda g: g["date"]):
        side = lambda s: W[s[2:]] if s.startswith("W:") else L[s[2:]] if s.startswith("L:") else np.full(N, loc[s])
        A, Bs = side(g["a"]), side(g["b"])
        host = loc.get(g.get("host") or tr.get("host"), -1)
        hc = np.where(Bs == host, Bs, A); ac = np.where(Bs == host, A, Bs)   # host on the home side
        home = (hc == host).astype(float)
        fixed = results.get(pair(g["date"], field[A[0]], field[Bs[0]])) if (A == A[0]).all() and (Bs == Bs[0]).all() else None
        if fixed:   # already played: it's in the fit; copy the result
            won = np.full(N, (fixed["hs"] > fixed["as"]) == (fixed["home"] == field[hc[0]]))
        elif coin:   # every unplayed game a fair coin flip, ratings untouched
            won = rng.random(N) < 0.5
        else:
            em = x[runs, hc] - x[runs, ac] + P["HCA_pts"] * home
            d = em + SD * rng.standard_normal(N); won = d > 0
            d = np.where(won, np.maximum(1.0, np.round(d)), np.minimum(-1.0, np.round(d)))
            r = np.clip(d, -P["cap"], P["cap"]) - P["HCA_pts"] * home
            z = B[runs, :, hc] - B[runs, :, ac]                      # (N, k)
            den = 1 + z[runs, hc] - z[runs, ac]
            x += z * ((r - (x[runs, hc] - x[runs, ac])) / den)[:, None]
            B -= np.einsum("ni,nj->nij", z, z) / den[:, None, None]
        Wn = np.where(won, hc, ac); Ln = np.where(won, ac, hc)
        W[g["id"]], L[g["id"]] = Wn, Ln
        games[g["id"]] = (A, Bs, Wn, Ln, hc, ac, won)
        if "place" in g: place[g["place"]] = Wn; place[g["place"] + 1] = Ln
    return field, games, place


def inverse_from(games, prior, extra=()):
    """Fit (points) and inverse normal matrix for `games` pulled toward `prior`, over those teams plus `extra`."""
    teams = sorted({t for g in games for t in (g["home"], g["away"])} | set(prior) | set(extra))
    ix = {t: i for i, t in enumerate(teams)}; n = len(teams)
    M = P["lam"] * np.eye(n)
    for g in games:
        h, a = ix[g["home"]], ix[g["away"]]
        M[h, h] += 1; M[a, a] += 1; M[h, a] -= 1; M[a, h] -= 1
    fitp = elo.fit(games, prior, teams)
    return np.array([fitp[t] for t in teams]), np.linalg.inv(M), ix


class Season:
    """Exact refit for a whole simulated season, all runs at once.

    The schedule is the same in every run (only margins differ), so the inverse matrix's update after a game is the
    same in every run and is done once; each run then moves its ratings by a cheap step. Like the real model, every
    game on a day is predicted from the ratings at the start of that day, and the refit happens after the day."""
    def __init__(self, x0, Minv, ix, N, rng):
        self.ix, self.N, self.rng = ix, N, rng
        self.M = Minv.copy()
        self.x = np.tile(x0.astype(np.float32)[None], (N, 1))

    def day(self, games):
        """games: list of (home, away, neutral). Returns a home-won bool array per game."""
        idx = [(self.ix[h], self.ix[a], 0.0 if nt else P["HCA_pts"]) for h, a, nt in games]
        out, rs = [], []
        for i, j, hp in idx:   # predict everything from start-of-day ratings
            d = self.x[:, i] - self.x[:, j] + hp + SD * self.rng.standard_normal(self.N).astype(np.float32)
            won = d > 0
            d = np.where(won, np.maximum(1.0, np.round(d)), np.minimum(-1.0, np.round(d)))
            out.append(won); rs.append(np.clip(d, -P["cap"], P["cap"]) - hp)
        for (i, j, hp), r in zip(idx, rs):   # then refit with the day's games
            z = self.M[:, i] - self.M[:, j]; den = 1 + z[i] - z[j]
            c = (r - (self.x[:, i] - self.x[:, j])) / den
            self.x += np.outer(c, z.astype(np.float32))
            self.M -= np.outer(z, z) / den
        return out
