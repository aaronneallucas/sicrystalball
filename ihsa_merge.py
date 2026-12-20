"""Merge pasted IHSA ScoreZone days into the A Baseline View (ABV) game list.

Rule (from the user): ABV is the trusted source. IHSA is fan-reported, so it never overrides an ABV score.
IHSA is used only to (1) supply home/away and site notes for ABV games whose site is unknown,
(2) add games ABV doesn't have, statewide; schools new to the data join under their IHSA names. SIRR schedule sites always win.
"""
import glob, json, os, re, difflib
from parse_ihsa import parse
from match_ihsa import norm, sim

IHSA_ALIASES = {
    "NCOE": "Norris City-Omaha-Enfield", "Christ Our Rock Luth": "Centralia CORL", "Mater Dei": "Breese Mater Dei",
    "Gibault": "Waterloo Gibault", "Ullin Century": "Ullin Century", "Century": "Ullin Century", "Carrier M-Stonefort": "Carrier Mills-Stonefort",
    "St Anthony": "Effingham St. Anthony", "St Elmo": "St. Elmo/Brownstown", "Calhoun": "Hardin Calhoun",
    "Greenfield": "Greenfield/Northwestern", "Marissa": "Marissa/Coulterville", "Central A &M": "Central A&M",
    "Agape Christian": "Carterville Agape Christian", "Winchester": "Winchester West Central",
    "Father McGivney": "Glen Carbon Father McGivney", "Mt Vernon": "Mt. Vernon", "Mt Olive": "Mt. Olive",
    "Mt Carmel": "Mt. Carmel", "Mt Zion": "Mt. Zion", "Mt Pulaski": "Mt. Pulaski", "First Baptist": "O'Fallon First Baptist Academy",
    "Bloomington C Cath": "Bloomington Central Catholic", "St Teresa": "Decatur St. Teresa",
    "Arthur-Okaw Christian": "Arthur Okaw Christian", "Blue Ridge": "Farmer City Blue Ridge",
    "Cornerstone Christn": "Bloomington Cornerstone Christian", "Salt Fork": "Catlin Salt Fork",
    "Du Quoin": "Du Quoin", "DuQuoin": "Du Quoin", "St Joseph-Ogden": "St. Joseph-Ogden", "Althoff": "Belleville Althoff",
    "Marquette": "Alton Marquette", "East Alton-Wood Rvr": "East Alton-Wood River", "Metro-East Luth": "Edwardsville Metro-East Lutheran",
    "Southwestern": "Piasa Southwestern", "Okaw Valley": "Okaw Valley", "Tri-City": "Tri-City/Sangamon Valley",
    "Windsor/S-S": "Windsor/Stewardson-Strasburg",
    "Georgetown-Ridge Fm": "Georgetown-Ridge Farm", "La Salette": "Georgetown Notre Dame de La Salette Academy",
    "St Thomas More": "Champaign St. Thomas More",
    # co-ops that IHSA lists under one member school
    "Cerro Gordo": "Cerro Gordo/Bement", "Stewardson-Strasburg": "Windsor/Stewardson-Strasburg",
    "Wood River-E Alton": "East Alton-Wood River", "Hutsonville": "Oblong/Palestine/Hutsonville", "Carmi White County": "Carmi-White County", "Patoka": "Patoka/Odin",
}
TOURNEY = re.compile(r"tournament|classic|shootout|invitational|holiday|showcase|tourney|hoopfest|toc\b|bracket|played at|game in", re.I)
# Dec 19, 2026: user decided not to trust IHSA scores for now (7 of 44 overlapping games disagreed with ABV).
# IHSA-only games are not added; IHSA still fills home/away and sites for ABV games. Set True to bring them back.
USE_IHSA_SCORES = False
NOT_PLAYED = re.compile(r"suspend|postpon|cancel|forfeit|resum", re.I)

def is_neutral(note, home):
    """Tournament notes, or a note naming some other high school as the gym (e.g. 'Coral Glades High School')."""
    if TOURNEY.search(note): return True
    if re.search(r"high school|\bhs\b", note, re.I):
        words = [w for w in re.findall(r"[a-z]+", home.lower()) if len(w) > 3]
        return bool(words) and not any(w in note.lower() for w in words)
    return False

def known_teams(data):
    ts = set()
    for g in data["games"] + data["prev_games"]: ts.update([g["home"], g["away"]])
    return ts

def resolve(name, known, by_norm):
    name = IHSA_ALIASES.get(name, name)
    if name in known: return name
    n = norm(name)
    if n in by_norm: return by_norm[n]
    return None   # no fuzzy guessing: near-identical names (Belleville East/West) are different schools

def merge(data, sirr_sched_lookup, root):
    known = known_teams(data); by_norm = {norm(k): k for k in known}
    notes, added, sited, confirmed, disputed, new_teams, skipped_only = [], 0, 0, 0, 0, set(), 0
    for path in sorted(glob.glob(os.path.join(root, "ihsa", "*.txt"))):
        date = os.path.basename(path)[:10]
        for ig in parse(path, date):
            if NOT_PLAYED.search(ig["site_note"]):
                notes.append(f"{date}: IHSA {ig['away']} at {ig['home']} {ig['as']}-{ig['hs']} skipped ({ig['site_note']})"); continue
            # a school not in the A Baseline View data joins under its IHSA name (exact names only, no fuzzy matching)
            h = resolve(ig["home"], known, by_norm) or IHSA_ALIASES.get(ig["home"], ig["home"])
            a = resolve(ig["away"], known, by_norm) or IHSA_ALIASES.get(ig["away"], ig["away"])
            for t in (h, a):
                if t not in known: known.add(t); by_norm[norm(t)] = t; new_teams.add(t)
            if h == a: continue
            hs, as_ = ig["hs"], ig["as"]
            abv = next((g for g in data["games"] if g["date"] == date and {g["home"], g["away"]} == {h, a}), None)
            if abv:
                # ABV wins on the score; compare by team
                abv_h = abv["hs"] if abv["home"] == h else abv["as"]; abv_a = abv["as"] if abv["home"] == h else abv["hs"]
                if (abv_h, abv_a) == (hs, as_): confirmed += 1; abv["confirmed"] = "IHSA"
                else:
                    disputed += 1
                    notes.append(f"{date}: {a} at {h}: A Baseline View {abv_a}-{abv_h}, IHSA {as_}-{hs}; kept A Baseline View")
                if abv["site"] == "unknown":   # IHSA fills in where it was played
                    neutral = is_neutral(ig["site_note"], h)
                    if abv["home"] != h:
                        abv["home"], abv["away"], abv["hs"], abv["as"] = h, a, abv["as"], abv["hs"]
                    abv["site"] = "neutral" if neutral else "home"
                    abv["site_src"] = "IHSA" + (f" ({ig['site_note']})" if ig["site_note"] else "")
                    sited += 1
                continue
            if not USE_IHSA_SCORES: skipped_only += 1; continue
            if hs == 0 or as_ == 0 or hs == as_ or ig["status"].lower() != "final":
                notes.append(f"{date}: IHSA-only {a} at {h} {as_}-{hs} skipped (placeholder or not final)"); continue
            if any(g["date"] == date and {g["home"], g["away"]} == {h, a} for g in data["games"]): continue   # pasted twice
            site = "neutral" if is_neutral(ig["site_note"], h) else "home"
            data["games"].append({"date": date, "home": h, "away": a, "hs": hs, "as": as_, "site": site, "ot": "",
                                  "src": "IHSA", "site_src": "IHSA" + (f" ({ig['site_note']})" if ig["site_note"] else "")})
            added += 1
    new_teams = {t for t in new_teams if any(t in (g["home"], g["away"]) for g in data["games"])}
    summary = f"IHSA pastes: {confirmed} scores confirmed, {disputed} disputed (A Baseline View kept), {sited} sites filled in, {added} games added that A Baseline View didn't list, {len(new_teams)} schools new to the data" + (f"; {skipped_only} IHSA-only games not used (IHSA scores are off for now)" if skipped_only else "")
    return [summary] + notes
