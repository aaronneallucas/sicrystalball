import json, re, difflib, sys
def norm(s):
    s = s.lower().replace("&", " and ").replace("saint", "st")
    s = re.sub(r"\((?:mo|ky|in|tn)\.?\)", "", s)
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return " ".join(w for w in s.split() if w not in {"high", "school", "hs", "the"})
def sim(a, b):
    a, b = norm(a), norm(b)
    if a == b: return 1.0
    ta, tb = set(a.split()), set(b.split())
    contain = 0.92 if (ta <= tb or tb <= ta) and min(len(ta), len(tb)) >= 1 else 0
    return max(contain, difflib.SequenceMatcher(None, a, b).ratio())
def match(ihsa, abv):
    out, used = [], set()
    for g in ihsa:
        best = None
        for k, a in enumerate(abv):
            if k in used: continue
            s1 = min(sim(g["away"], a["home"]), sim(g["home"], a["away"]))   # ABV game stored as home/away maybe swapped
            s2 = min(sim(g["away"], a["away"]), sim(g["home"], a["home"]))
            s = max(s1, s2)
            if s >= 0.6 and (best is None or s > best[0]): best = (s, k, s2 >= s1)
        if best:
            used.add(best[1]); out.append((g, abv[best[1]], best[0], best[2]))
        else:
            out.append((g, None, 0, None))
    return out
if __name__ == "__main__":
    date = sys.argv[1]
    ihsa = json.load(open(f"ihsa/{date}.json"))
    data = json.load(open("app/data.json"))
    abv = [g for g in data["games"] if g["date"] == date]
    res = match(ihsa, abv)
    both = [r for r in res if r[1]]
    agree = dis = 0; dis_rows = []
    for g, a, s, same in both:
        # scores by team: IHSA away score vs ABV score of the matched team
        a_away = a["away"] if same else a["home"]; a_as = a["as"] if same else a["hs"]; a_hs = a["hs"] if same else a["as"]
        if (g["as"], g["hs"]) == (a_as, a_hs): agree += 1
        else: dis += 1; dis_rows.append(f'  IHSA {g["away"]} {g["as"]} @ {g["home"]} {g["hs"]}   |  ABV {a["away"]} {a["as"]}-{a["hs"]} {a["home"]} ({a["site"]})')
    print(f"{date}: IHSA {len(ihsa)} games, ABV {len(abv)} games, matched {len(both)}: {agree} same score, {dis} different")
    print("\n".join(dis_rows))
    print("ABV-only:", [f'{a["away"]}-{a["home"]}' for a in abv if not any(r[1] is a for r in both)])
    print("low-confidence matches:", [(g["away"], g["home"], a["away"], a["home"], round(s,2)) for g, a, s, _ in both if s < 0.85])
