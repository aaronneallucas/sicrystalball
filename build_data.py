"""Parse transcribed ABV score posts + SIRR schedules into data.json."""
import json, re, glob, os, sys
from datetime import date

ROOT = os.path.dirname(os.path.abspath(__file__))
SEASON_START_YEAR = 2026

ALIASES = {
    # 2022-23 spellings (Dec 19, 2026)
    "Ballard Memorial (KY.)": "Ballard (KY.) Memorial", "Bloomington Cornerstone Christian Academy": "Bloomington Cornerstone Christian",
    "Blue Ridge": "Farmer City Blue Ridge", "South Vermillion": "Clinton (IN.) South Vermillion", "Dugger (IN.)": "Dugger (IN.) Union",
    "East St. Louis SIUE Charter": "SIUE Charter", "SIUE Charter School": "SIUE Charter", "Florissant (MO.) Gateway Legacy": "Gateway Legacy",
    "St. Louis (MO.) Gateway Legacy": "Gateway Legacy", "Georgetown Notre Dame de la Salette": "Georgetown Notre Dame de La Salette Academy",
    "Greencastle (IN.)": "Greencastle", "Monee (IL.) HomeSchool Resource Center": "Monee HomeSchool Resource Center",
    "Mount Carmel": "Mt. Carmel", "Mount Olive": "Mt. Olive", "Mount Pulaski": "Mt. Pulaski", "Mount Vernon": "Mt. Vernon", "Mount Zion": "Mt. Zion",
    "O'Fallon First Baptist": "O'Fallon First Baptist Academy", "O'Fallon FBA": "O'Fallon First Baptist Academy", "Park Heritage": "Rockville (IN.) Park Heritage",
    "Park Heritage (IN.)": "Rockville (IN.) Park Heritage", "Petersburg PORTA/Ashland": "Petersburg PORTA",
    "Rosamond (IL.) Faith Bible": "Rosamond Faith Bible Christian Academy", "Salt Fork": "Catlin Salt Fork",
    "St. Anthony": "Effingham St. Anthony", "Tri County": "Tri-County",
    "DuQuoin": "Du Quoin",
    "A-J": "Anna-Jonesboro",
    "JC": "Johnston City",
    "CO": "Crab Orchard",
    "Cape ND": "Cape Notre Dame",
        "Olney Richland County": "Richland County",
    "Edwardsville MEL": "Edwardsville Metro-East Lutheran",
    "Agape Christian": "Carterville Agape Christian",
    "Marion Agape Christian": "Carterville Agape Christian",
    "Father McGivney": "Glen Carbon Father McGivney",
    "Metro-East Lutheran": "Edwardsville Metro-East Lutheran",
    "CORL": "Centralia CORL",
    "Centralia Christ Our Rock Lutheran": "Centralia CORL",
    "Southwestern": "Piasa Southwestern",
    "A-L-A-H": "Arthur-Lovington-Atwood-Hammond",
    "Grandview (MO.)": "Hillsboro (MO.) Grandview",
    "West Central": "Winchester West Central",
    "Calhoun": "Hardin Calhoun",
    "Le Roy": "LeRoy",
    "Meridian": "Mounds Meridian",
    "WSS": "Windsor/Stewardson-Strasburg",
    "Evansville (IN.) Day": "Evansville (IN.) Day School",
    "Evansville (IN.) Racers": "Evansville (IN.) Home School Racers",
    "Tri-City": "Tri-City/Sangamon Valley",
    "Georgetown de La Salette": "Georgetown Notre Dame de La Salette Academy",
    "Arthur Christian": "Arthur Okaw Christian",
    "Arthur-Lovington/Atwood-Hammond": "Arthur-Lovington-Atwood-Hammond",
    "Farmer City-Blue Ridge": "Farmer City Blue Ridge",
    "Catlin South Fork": "Catlin Salt Fork",
    "Tri-City Sangamon County": "Tri-City/Sangamon Valley",
    "Bismarck-Henning": "Bismarck-Henning-Rossville-Alvin",
    "Georgetown Notre Dame de La Salette": "Georgetown Notre Dame de La Salette Academy",
    "Lincoln Way East": "Lincoln-Way East",
}

ALIASES.update({"Century": "Ullin Century", "Centuray": "Ullin Century", "Hartburg-Emden": "Hartsburg-Emden", "Buffalo Tri-City": "Tri-City/Sangamon Valley", "Tri-City": "Tri-City/Sangamon Valley", "ALAH": "Arthur-Lovington-Atwood-Hammond", "Bloomington CCA": "Bloomington Cornerstone Christian"})
ALIASES.update({"Mayfield (KY.) Northside Baptist Academy": "Mayfield (KY.) Northside Baptist", "Georgetown": "Georgetown-Ridge Farm",
    "Armstrong-Potomac": "Armstrong", "Concord Triopia": "Triopia", "St. Charles (MO.) Duchesne": "Duchesne (MO.)",
    "Mt. Vernon (IN.)": "Mount Vernon (IN.)"})
def canon(name):
    name = re.sub(r"\s+", " ", name.strip())
    return ALIASES.get(name, name)

# ---------- divisions (from who plays whom twice in the ABV schedules) ----------
DIVISIONS = {
    "Mississippi": ["Anna-Jonesboro", "Benton", "Du Quoin", "Nashville", "Pinckneyville", "West Frankfort"],
    "Ohio": ["Carterville", "Harrisburg", "Herrin", "Massac County", "Murphysboro", "Salem"],
}
SIRR = {t: d for d, ts in DIVISIONS.items() for t in ts}

# ---------- schedules ----------
MONTH = {"N": 11, "D": 12, "J": 1, "F": 2}
EVENT_WORDS = re.compile(r"Tournament|Classic|Shootout|Invitational|Showcase|Hoopfest|Regional|TOC|\"", re.I)

def sched_date(code):
    m = re.match(r"([NDJF])(\d+)", code)
    mon, day = MONTH[m.group(1)], int(m.group(2))
    yr = SEASON_START_YEAR if mon >= 8 else SEASON_START_YEAR + 1
    return date(yr, mon, day).isoformat()

schedule = []   # SIRR conference games (deduped), plus each team's full list
team_sched = {}
issues = []
raw = open(os.path.join(ROOT, "schedules_raw.txt")).read()
for block in raw.split("## ")[1:]:
    head, body = block.split("\n", 1)
    team = head.split("|")[0].strip()
    entries = []
    for item in [x.strip() for x in body.replace("\n", " ").split("|") if x.strip()]:
        m = re.match(r"([NDJF]\d+(?:-[NDJF]?\d+)?)\s+(.*)", item)
        if not m:
            issues.append(f"schedule {team}: can't read '{item}'"); continue
        code, rest = m.groups()
        rest = re.sub(r"\s+q$", "", rest)
        if "-" in code or EVENT_WORDS.search(rest):
            entries.append({"date": sched_date(code.split("-")[0]), "event": rest, "type": "event"})
            continue
        away = rest.startswith("@")
        opp = canon(rest.lstrip("@ ").strip())
        entries.append({"date": sched_date(code), "opp": opp, "home": not away, "type": "game"})
    team_sched[team] = entries

# known typos on the source page (Herrin "N23 @ West Frankfort" is in the January run; Harrisburg "F8 @ Herrin" vs Herrin "F18 Harrisburg")
for e in team_sched["Herrin"]:
    if e.get("opp") == "West Frankfort" and e["date"].startswith("2026-11-23"):
        e["date"] = "2027-01-23"; issues.append("Herrin @ West Frankfort listed N23; treated as J23")
for e in team_sched["Harrisburg"]:
    if e.get("opp") == "Herrin" and e["date"] == "2027-02-08":
        e["date"] = "2027-02-18"; issues.append("Harrisburg @ Herrin listed F8; Herrin lists F18, used F18")

seen = {}
for team, entries in team_sched.items():
    for e in entries:
        if e["type"] != "game" or e["opp"] not in SIRR:
            continue
        home, away = (team, e["opp"]) if e["home"] else (e["opp"], team)
        key = (e["date"], home, away)
        seen.setdefault(key, set()).add(team)
from datetime import date as _d
def _days(a, b): return abs((_d.fromisoformat(a) - _d.fromisoformat(b)).days)
confirmed = [(k, w) for k, w in sorted(seen.items()) if len(w) == 2]
single = [(k, w) for k, w in sorted(seen.items()) if len(w) < 2]
for (d, h, a), w in confirmed:
    schedule.append({"date": d, "home": h, "away": a})
used = set()
for i, ((d, h, a), w) in enumerate(single):
    if i in used: continue
    pair = {h, a}
    # same matchup listed by the other team within 4 days -> one game, dates disagree
    twin = next((j for j, ((d2, h2, a2), w2) in enumerate(single)
                 if j != i and j not in used and {h2, a2} == pair and _days(d, d2) <= 4), None)
    if twin is not None:
        used.add(twin)
        (d2, h2, a2), _ = single[twin]
        if h2 != h:  # both claim home: the team that hosts the other meeting is away here
            other = [s for s in schedule if {s["home"], s["away"]} == pair]
            if other:
                h, a = other[0]["away"], other[0]["home"]
        issues.append(f"schedule conflict: {a} @ {h} listed {d} / {d2}; used {min(d, d2)}")
        d = min(d, d2)
    else:
        issues.append(f"schedule: {a} @ {h} on {d} appears only on {sorted(w)[0]}'s schedule (kept)")
    schedule.append({"date": d, "home": h, "away": a})
schedule.sort(key=lambda s: (s["date"], s["home"]))

# ---------- scores ----------
line_re = re.compile(r"^(.*?)\s+(\d+),\s+(.*?)\s+(\d+)(?:\s*\((\d*OT)\))?$")
at_re = re.compile(r"^(.*?)\s+@\s+(.*?)(?:\s*\((.*)\))?$")
def parse_folder(folder):
    games, sites = {}, {}
    for path in sorted(glob.glob(os.path.join(ROOT, folder, "p*.txt"))):
        cur, neutral = None, None
        for ln in open(path):
            ln = ln.strip()
            if not ln: continue
            if ln.startswith("# "):
                mm, dd, yy = ln[2:].split("/"); cur = f"{yy}-{mm}-{dd}"; neutral = None; continue
            if ln.startswith("## neutral"):
                neutral = ln[len("## neutral"):].strip(); continue
            if ln.startswith("## end"):
                neutral = None; continue
            m = line_re.match(ln)
            if m:
                w, ws, l, ls, ot = m.groups()
                w, l, ws, ls = canon(w), canon(l), int(ws), int(ls)
                if ws <= ls or not (5 <= ls and ws <= 130):
                    issues.append(f"{cur}: suspicious score line '{ln}'"); continue
                key = (cur, tuple(sorted([w, l])))
                games[key] = {"date": cur, "winner": w, "loser": l, "ws": ws, "ls": ls,
                              "ot": ot or "", "neutral_note": neutral or "", "src": os.path.basename(path)}
                continue
            m = at_re.match(ln)
            if m:
                a, h = canon(m.group(1)), canon(m.group(2))
                sites[(cur, tuple(sorted([a, h])))] = h
                continue
            issues.append(f"{cur}: unreadable line '{ln}'")
    return games, sites

games, upcoming_sites = parse_folder("scores")
prev_games, prev_sites = parse_folder("scores_prev")
prev2_games, prev2_sites = parse_folder("scores_prev2")
prev3_games, prev3_sites = parse_folder("scores_prev3")

# ---------- locate each result: home / away / neutral ----------
def sched_lookup(d, t1, t2):
    for team, opp in ((t1, t2), (t2, t1)):
        for e in team_sched.get(team, []):
            if e["date"] == d and e["type"] == "game" and e["opp"] == opp:
                return team if e["home"] else opp, "schedule"
        for e in team_sched.get(team, []):
            if e["date"] == d and e["type"] == "event":
                return None, "event"
    return None, None

out_games = []
for key, g in sorted(games.items()):
    d, pair = key
    home, how = sched_lookup(d, g["winner"], g["loser"])
    if g["neutral_note"]:
        site, how = "neutral", "posted site"
    elif home:
        site = "home"
    elif how == "event":
        site = "neutral"
    elif key in upcoming_sites:
        home, site, how = upcoming_sites[key], "home", "scoreboard @"
    else:
        site, how = "unknown", ""
    if site == "home":
        a = g["loser"] if home == g["winner"] else g["winner"]
        hs, as_ = (g["ws"], g["ls"]) if home == g["winner"] else (g["ls"], g["ws"])
        out_games.append({"date": d, "home": home, "away": a, "hs": hs, "as": as_, "site": "home",
                          "ot": g["ot"], "src": g["src"]})
    else:
        out_games.append({"date": d, "home": g["winner"], "away": g["loser"], "hs": g["ws"], "as": g["ls"],
                          "site": site, "ot": g["ot"], "src": g["src"]})

# IHSA pastes: fill sites and add missing games; A Baseline View scores always win
import ihsa_merge
_tmp = {"games": out_games, "prev_games": [{"home": g["winner"], "away": g["loser"]} for g in prev_games.values()]}
issues.extend(ihsa_merge.merge(_tmp, None, ROOT))
out_games = _tmp["games"]

# schedule entries that already have results get marked; check SIRR results vs schedule
played = {(g["date"], tuple(sorted([g["home"], g["away"]]))) for g in out_games}
for s in schedule:
    s["played"] = (s["date"], tuple(sorted([s["home"], s["away"]]))) in played

last = {"Anna-Jonesboro": "13-18", "Benton": "28-7", "Du Quoin": "18-12", "Nashville": "31-3",
        "Pinckneyville": "20-14", "West Frankfort": "8-24", "Carterville": "30-4", "Harrisburg": "5-23",
        "Herrin": "18-12", "Massac County": "14-16", "Murphysboro": "20-11", "Salem": "12-19"}

nonconf = []
for team, entries in team_sched.items():
    for e in entries:
        if e["type"] == "game" and e["opp"] not in SIRR:
            k = (e["date"], tuple(sorted([team, e["opp"]])))
            if k in played: continue
            h, a = (team, e["opp"]) if e["home"] else (e["opp"], team)
            nonconf.append({"date": e["date"], "home": h, "away": a})

# ---------- other leagues' schedules (ABV conference schedule pages, Dec. 19 on) ----------
import glob as _g
VS = re.compile(r"\bvs\.?\s+(.+)$")
other_sched, other_issue = {}, 0
for f in sorted(_g.glob(os.path.join(ROOT, "schedules_other", "*.txt"))):
    for block in open(f).read().split("## ")[1:]:
        head, body = block.split("\n", 1)
        team = canon(head.split("|")[0])
        ents = []
        for item in [x.strip() for x in body.replace("\n", " ").split("|") if x.strip()]:
            m = re.match(r"([NDJF]\d+(?:-[NDJF]?\d+)?)\s+(.*)", item)
            if not m: other_issue += 1; continue
            code, rest = m.groups()
            rest = re.sub(r"\s*\(TBD\)|\s+TBD$|\*", "", rest).strip()
            v = VS.search(rest)
            if v and EVENT_WORDS.search(rest):          # "Marion Shootout vs. Flora": a neutral-site game
                ents.append({"date": sched_date(code), "opp": canon(v.group(1).strip('" ')), "home": None}); continue
            if "-" in code or EVENT_WORDS.search(rest) or rest in ("", "OPEN"):
                ents.append({"date": sched_date(code.split("-")[0]), "event": rest, "type": "event"}); continue
            if rest.startswith("@"):
                ents.append({"date": sched_date(code), "opp": canon(rest.lstrip("@ ")), "home": False}); continue
            if " @ " in rest:                             # "South County @ Waverly": neutral site
                ents.append({"date": sched_date(code), "opp": canon(rest.split(" @ ")[0]), "home": None}); continue
            if rest.upper() == "TBD": continue
            ents.append({"date": sched_date(code), "opp": canon(rest), "home": True})
        for e in ents: e.setdefault("type", "game")
        other_sched[team] = ents
# events for team pages
for t, es in other_sched.items():
    team_sched.setdefault(t, [e for e in es if e["type"] == "event"])
# merge into one game list; the same game listed by both teams (within 4 days) counts once
have = [(s["date"], {s["home"], s["away"]}) for s in schedule] + [(s["date"], {s["home"], s["away"]}) for s in nonconf]
def _seen(d, pair):
    return any(p == pair and _days(d, d2) <= 4 for d2, p in have)
other_games, conflicts = [], 0
shootout_games = []
_so_files = [os.path.join(ROOT, "schedules_other", f) for f in ("shootouts.txt", "hsbball_shootouts.txt", "hsbball_games.txt")]
for ln in (l for f in _so_files if os.path.exists(f) for l in open(f)):
    if not ln.strip() or ln.startswith("#"): continue
    d, host, game = [x.strip() for x in ln.split("|")]
    a, b = [canon(x.strip()) for x in game.split(" vs. ")]
    host = canon(host)
    if host in (a, b):
        h, aw = (host, b if host == a else a); neu = False
    else:
        h, aw, neu = a, b, True
    if _seen(d, {a, b}):
        # replace a looser team-schedule entry for the same game with the shootout page's site
        nonconf[:] = [s for s in nonconf if not ({s["home"], s["away"]} == {a, b} and _days(s["date"], d) <= 4)]
    shootout_games.append({"date": d, "home": h, "away": aw, "neutral": neu, "listed_by": 1, "shootout": True})
    have.append((d, {a, b}))
for t, es in other_sched.items():
    for e in es:
        if e["type"] != "game": continue
        pair = {t, e["opp"]}
        if len(pair) < 2 or _seen(e["date"], pair): continue
        # does the opponent list it too, and agree on the site?
        twin = next((x for x in other_sched.get(e["opp"], []) if x["type"] == "game" and x["opp"] == t and _days(x["date"], e["date"]) <= 4), None)
        neutral = e["home"] is None or (twin is not None and twin["home"] is None)
        if twin is not None and not neutral and twin["home"] == e["home"]:
            conflicts += 1; neutral = True          # both claim home (or both away): treat as neutral
        d = min(e["date"], twin["date"]) if twin else e["date"]
        h, a = (t, e["opp"]) if (e["home"] or neutral) else (e["opp"], t)
        other_games.append({"date": d, "home": h, "away": a, "neutral": neutral, "listed_by": 2 if twin else 1})
        have.append((d, pair))
nonconf += other_games + shootout_games
issues.append(f"Shootout page: {len(shootout_games)} upcoming games.")
issues.append(f"Other leagues' schedules: {len(other_games)} upcoming games from {len(other_sched)} team schedules; {conflicts} listed with both teams at home, treated as neutral.")

prev = []
for key, g in sorted(prev_games.items()):
    h = prev_sites.get(key)
    if g["neutral_note"] or not h:
        prev.append({"date": g["date"], "home": g["winner"], "away": g["loser"], "hs": g["ws"], "as": g["ls"],
                     "site": "neutral" if g["neutral_note"] else "unknown"})
    else:
        a = g["loser"] if h == g["winner"] else g["winner"]
        hs, as_ = (g["ws"], g["ls"]) if h == g["winner"] else (g["ls"], g["ws"])
        prev.append({"date": g["date"], "home": h, "away": a, "hs": hs, "as": as_, "site": "home"})

def as_list(games, sites):
    out = []
    for key, g in sorted(games.items()):
        h = sites.get(key)
        if g["neutral_note"] or not h:
            out.append({"date": g["date"], "home": g["winner"], "away": g["loser"], "hs": g["ws"], "as": g["ls"],
                        "site": "neutral" if g["neutral_note"] else "unknown"})
        else:
            a = g["loser"] if h == g["winner"] else g["winner"]
            hs, as_ = (g["ws"], g["ls"]) if h == g["winner"] else (g["ls"], g["ws"])
            out.append({"date": g["date"], "home": h, "away": a, "hs": hs, "as": as_, "site": "home"})
    return out


# ---------- conferences and school colors (ABV standings + schedule-page banners) ----------
import sys as _sys, glob as _glob
_sys.path.insert(0, os.path.join(ROOT, "conf"))
from membership import M as CONF_MEMBERS, STANDINGS_ONLY, NO_BACKTEST, SUNTIMES_LEAGUES
from untracked import UNTRACKED, STATES as OOS_STATES
CONFERENCES = [dict({"name": c, "divisions": [{"name": d, "teams": ts} for d, ts in ds.items()]}, **({"standings_only": True} if c in STANDINGS_ONLY else {}), **({"no_backtest": True, "sched_source": "MaxPreps"} if c in NO_BACKTEST and c not in SUNTIMES_LEAGUES else {}), **({"inferred": True, "no_backtest": True} if c in SUNTIMES_LEAGUES else {})) for c, ds in CONF_MEMBERS.items()]
TEAM_COLORS = {}
for _f in sorted(_glob.glob(os.path.join(ROOT, "conf", "*.json"))):
    _rows = json.load(open(_f))
    if not isinstance(_rows, list): continue   # conf/suntimes_membership.json is league lists, not colors
    for _r in _rows:
        TEAM_COLORS[_r["team"]] = _r["colors"]

# a team name seen only once anywhere (scores, schedules, other seasons, leagues) is usually a typo
_seen = {}
for _g in out_games + prev + as_list(prev2_games, prev2_sites) + as_list(prev3_games, prev3_sites):
    for _t in (_g["home"], _g["away"]): _seen[_t] = _seen.get(_t, 0) + 1
_known = {t for ds in CONF_MEMBERS.values() for ts in ds.values() for t in ts} | set(TEAM_COLORS)
for _s in schedule + nonconf:
    for _k in ("home", "away", "team", "opp"):
        if isinstance(_s.get(_k), str): _known.add(_s[_k])
import difflib as _dl
_others = sorted((set(_seen) | _known))
NEW_NAMES = {}
for _t in sorted({t for g in out_games for t in (g["home"], g["away"]) if _seen.get(t, 0) == 1 and t not in _known}):
    _m = _dl.get_close_matches(_t, [o for o in _others if o != _t], n=1, cutoff=0.9)
    if _m: NEW_NAMES[_t] = _m[0]   # one-off name that looks like a known team: probably a typo
for _t, _m in NEW_NAMES.items():
    issues.insert(0, f"Check the spelling of '{_t}' (did you mean '{_m}'?): it appears in only one game, so it was rated as a brand-new team.")

data = {
    "new_names": NEW_NAMES,
    "conferences": CONFERENCES,
    "untracked": UNTRACKED,
    "oos_states": OOS_STATES,
    "colors": TEAM_COLORS,
    "prev3_games": as_list(prev3_games, prev3_sites),
    "prev2_games": as_list(prev2_games, prev2_sites),
    "prev_games": prev,
    "nonconf": sorted(nonconf, key=lambda s: s["date"]),
    "updated": max(g["date"] for g in out_games),
    "divisions": DIVISIONS,
    "last_season": last,
    "games": out_games,
    "schedule": schedule,
    "events": {t: [e for e in es if e["type"] == "event"] for t, es in team_sched.items()},
    "issues": issues,
}
json.dump(data, open(os.path.join(ROOT, "app", "data.json"), "w"), indent=1)
print(len(out_games), "games;", sum(1 for s in schedule if not s["played"]), "conference games left of", len(schedule))
print("sites:", {k: sum(1 for g in out_games if g["site"] == k) for k in ("home", "neutral", "unknown")})
print("\n".join(issues))

# ---------- CSV exports, rebuilt on every update ----------
import csv
os.makedirs(os.path.join(ROOT, "app", "csv"), exist_ok=True)
COLS = ["season", "date", "home", "away", "home_score", "away_score", "winner", "site", "ot", "score_source", "site_source", "ihsa_check"]
def rows(season, games):
    for g in sorted(games, key=lambda g: (g["date"], g["home"])):
        unknown = g["site"] != "home"   # neutral or unknown: no real home team
        yield {"season": season, "date": g["date"],
               # when the site is unknown the data lists the winner first; say so rather than imply a home team
               "home": "" if unknown else g["home"], "away": "" if unknown else g["away"],
               "home_score": "" if unknown else g["hs"], "away_score": "" if unknown else g["as"],
               "winner": g["home"] if g["hs"] > g["as"] else g["away"], "site": g["site"], "ot": g.get("ot", ""),
               "score_source": "IHSA" if g.get("src") == "IHSA" else "A Baseline View",
               "site_source": g.get("site_src", "A Baseline View schedule" if g["site"] == "home" else ""),
               "ihsa_check": "match" if g.get("confirmed") else "",
               **({"team_1": g["home"], "team_1_score": g["hs"], "team_2": g["away"], "team_2_score": g["as"]})}
COLS += ["team_1", "team_1_score", "team_2", "team_2_score"]
allrows = []
for season, games in [("2022-23", data["prev3_games"]), ("2024-25", data["prev2_games"]), ("2025-26", data["prev_games"]), ("2026-27", data["games"])]:
    rs = list(rows(season, games)); allrows += rs
    with open(os.path.join(ROOT, "app", "csv", f"games_{season}.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, COLS); w.writeheader(); w.writerows(rs)
with open(os.path.join(ROOT, "app", "csv", "games_all_seasons.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, COLS); w.writeheader(); w.writerows(allrows)
print(f"CSV: {len(allrows)} games across 4 seasons written to app/csv/")
