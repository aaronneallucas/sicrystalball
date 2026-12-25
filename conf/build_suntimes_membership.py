"""Infer league and division membership from the Chicago Sun-Times league headings.
Reads conf/suntimes_leagues/<date>.json ([heading, team, team] for each game listed under a league heading, written by the
Sun-Times converter) and writes conf/suntimes_membership.json. A team is placed in the league and division whose heading it
appears under most; crossover headings place a team in a league but not a division. Teams that haven't played a league game
yet don't appear, so these lists can be incomplete."""
import json, glob, re, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
PRE = [("WHITE ", "Chicago Public League White"), ("BLUE ", "Chicago Public League Blue"), ("RED ", "Chicago Public League Red"),
       ("NOBLE ", "Noble League"), ("CHICAGO CATHOLIC ", "Chicago Catholic League"), ("CENTRAL SUBURBAN ", "Central Suburban"),
       ("MID-SUBURBAN ", "Mid-Suburban"), ("SOUTHWEST PRAIRIE ", "Southwest Prairie"), ("UPSTATE EIGHT ", "Upstate Eight"),
       ("WEST SUBURBAN ", "West Suburban")]
CROSS = {"RED": "Chicago Public League Red", "CHICAGO CATHOLIC": "Chicago Catholic League", "SOUTHWEST PRAIRIE": "Southwest Prairie",
         "SOUTH SUBURBAN": "South Suburban"}
UNKNOWN = "Division not known yet"
def split(h):
    cross = bool(re.search(r"\(CROSSOVERS?\)", h)); h = re.sub(r"\s*\(CROSSOVERS?\)", "", h).strip()
    for pre, name in PRE:
        if h.startswith(pre): return name, None if cross else h[len(pre):].title()
    if h in CROSS: return CROSS[h], None
    return h.title().replace("Dupage", "DuPage"), "" if not cross else None
def build():
    games = [g for f in sorted(glob.glob(os.path.join(HERE, "suntimes_leagues", "*.json"))) for g in json.load(open(f))]
    seen = collections.defaultdict(collections.Counter)
    for h, a, b in games:
        L, dv = split(h)
        for t in (a, b): seen[t][(L, dv)] += 1
    out = collections.defaultdict(lambda: collections.defaultdict(list))
    for t, c in sorted(seen.items()):
        tot = collections.Counter()
        for (L, dv), n in c.items(): tot[L] += n
        L = tot.most_common(1)[0][0]
        divs = collections.Counter({dv: n for (l, dv), n in c.items() if l == L and dv is not None})
        out[L][divs.most_common(1)[0][0] if divs else UNKNOWN].append(t)
    res = {L: dict(sorted(ds.items(), key=lambda kv: (kv[0] == UNKNOWN, kv[0]))) for L, ds in sorted(out.items())}
    json.dump(res, open(os.path.join(HERE, "suntimes_membership.json"), "w"), indent=1)
    return res
if __name__ == "__main__":
    r = build(); print(len(r), "leagues,", sum(len(t) for ds in r.values() for t in ds.values()), "teams")
