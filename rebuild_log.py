"""One-off (Dec. 23, 2026): rebuild forecast_log.json as if the hindsight ratings had made every saved forecast.
For each results date the site was updated with (Dec. 18, 19 and 21), refit the ratings from games through that
date and forecast every tracked game after it. Games through today are marked retro (made after tip-off from data
that ends before the game, graded as the forward test from Dec. 19, the day after the tuning data ends).
The earlier model's log is kept in archive/ and isn't used by the site."""
import json, os
from datetime import datetime; from zoneinfo import ZoneInfo
import elo
ROOT = os.path.dirname(os.path.abspath(__file__))
data = json.load(open(os.path.join(ROOT, "app", "data.json")))
old = json.load(open(os.path.join(ROOT, "archive", "forecast_log_before_hindsight.json")))
made = "2026-12-23"; now = datetime.now(ZoneInfo("UTC")).strftime("%Y-%m-%dT%H:%MZ")
valid = {(s["date"], s["home"], s["away"]) for s in data["schedule"]} | {(s["date"], s["home"], s["away"]) for s in data["nonconf"]}
played = {(g["date"], frozenset((g["home"], g["away"]))) for g in data["games"]}
keys = {}
for f in old:
    k = (f["date"], f["home"], f["away"])
    if f.get("void"): continue
    if k in valid or (f["date"], frozenset((f["home"], f["away"]))) in played: keys[k] = (f["conf"], f["neutral"])
throughs = sorted({f["data_through"] for f in old})
log = []
for T in throughs:
    dT = dict(data, games=[g for g in data["games"] if g["date"] <= T])
    R, ppe = elo.run(dT); pts, _ = elo.points(dT)
    for (date, home, away), (conf, neu) in sorted(keys.items()):
        if date <= T: continue
        f = elo.forecast(R, ppe, pts, home, away, neutral=neu)
        v = {"made": made, "made_at": now, "data_through": T, "date": date, "home": home, "away": away, "conf": conf, "neutral": neu,
             "rated": home in R and away in R, **f}
        if date <= made: v["retro"] = True
        log.append(v)
json.dump(log, open(os.path.join(ROOT, "forecast_log.json"), "w"), indent=1)
print(len(log), "versions,", len(keys), "games, results dates", throughs)
