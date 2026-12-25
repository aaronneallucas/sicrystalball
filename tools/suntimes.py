"""Turn a pasted Chicago Sun-Times scores page into a score file.
usage: python3 tools/suntimes.py PASTE DATE(YYYY-MM-DD) archive/suntimes/scores/pMMDDYYYY_suntimes.txt  (run build_data.py first)
Sun-Times scores are archived, not used on the site, until we have complete statewide data (decided Dec. 24, 2026).
Prints games already in our data (skipped), conflicts (Sun-Times wins: fix the old line), skipped lines and new names."""
import json, re, sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from datetime import date
PASTE, DATE, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
d = json.load(open(ROOT + '/app/data.json'))
known = {t for k in ('games', 'prev_games', 'prev2_games', 'prev3_games') for g in d[k] for t in (g['home'], g['away'])}
import ast
_src = open(ROOT + '/build_data.py').read()
_i = _src.index('ALIASES = {'); _j = _src.index('\n}\n', _i) + 2
ALIASES = ast.literal_eval(_src[_i + len('ALIASES = '):_j])
low = {t.lower(): t for t in known}
CHI_NAMES = {x.strip() for x in """Marshall, King, Lindblom, Leo, Washington, Roosevelt, Kennedy, Lane, Curie, Taft, Simeon, Phillips, Kelly, Morgan Park, Hyde Park,
Fenger, Julian, Schurz, Westinghouse, Von Steuben, Prosser, Clark, Bowen, Farragut, Dyett, Payton, Wells, Ogden, Amundsen, Goode, Golder, Hirsch, Ellison, Garcia,
Muchin, Little Village, South Shore, Hubbard, Johnson, Speer, Mather, Noble Street, Alcott, North Lawndale, North Grand, Horizon-Belmont, Disney, Longwood, Urban Prep,
Phoenix, Air Force, Rauner, Wolcott, Back of the Yards, Horizon-McKinley, Christ the King, DRW Prep, Intrinsic-Downtown, Cristo Rey, Mansueto, CMSA, Woodlawn, UIC Prep,
Perspectives-LT, Perspectives-MS, U-High, Bulls Prep, Ag. Science, Providence-St. Mel, De La Salle, St. Ignatius, St. Rita, Brother Rice, St. Patrick, Francis Parker,
Lycee, Morgan Park Academy, Hope Academy, Marist, Comer, Brooks, Jones, Hancock, Northside, Holy Trinity, Lake View, Vocational, Manley, DuSable, Bogan, Uplift, Latin,
Clemente, Senn, Catalyst-Maria, Young, Kenwood, Chicago Military, Corliss, Lincoln Park, St. Francis de Sales, Crane, Hansberry, Northtown, Sullivan, Austin, Orr, Collins, Foreman, Carver, Harlan, Gage Park, Soto, Solorio, Steinmetz,
Legal Prep, Kelvyn Park, Chicago Tech, Juarez, Douglass, Marine, Intrinsic-Belmont, Rickover, Chicago Academy, Raby, Spry, Tilden, Instituto Health, Instituto-Health,
Art In Motion, Excel-Englewood, Chicago Collegiate, Horizon-Southwest, Pritzker, Baker, Rowe-Clark, Noble Academy, Excel-South Shore, Cristo Rey-St. Martin""".split(",")}
REN = {"Mount Carmel": "Chicago Mt. Carmel", "Eisenhower": "Blue Island Eisenhower", "Notre Dame": "Niles Notre Dame", "Providence": "New Lenox Providence",
       "St. Francis": "Wheaton St. Francis", "Central Catholic": "Bloomington Central Catholic", "Normal": "Normal Community", "Normal University": "Normal U-High",
       "Thornridge": "Dolton Thornridge", "Ida Crown": "Skokie Ida Crown", "Fasman Yeshiva": "Skokie Fasman Yeshiva", "Woodland": "Streator Woodland",
       "Grant": "Fox Lake Grant", "Larkin": "Elgin Larkin", "Bremen": "Midlothian Bremen", "Lake Park": "Roselle Lake Park", "Richards": "Oak Lawn Richards",
       "Unity Christian": "Unity Christian (Christ the King tournament)", "Richwoods": "Peoria Richwoods", "Boylan": "Rockford Boylan", "Jefferson": "Rockford Jefferson",
       "Champaign": "Champaign (school unclear)", "Lutheran": "Springfield Lutheran", "PORTA": "Petersburg PORTA", "Glenwood": "Chatham Glenwood", "Jersey": "Jerseyville",
       "Althoff Catholic": "Belleville Althoff", "Edinburg": "Edinburg/South Fork", "St. Anthony": "Effingham St. Anthony", "Patoka": "Patoka/Odin",
       "Windsor-Stewardson-Strasburg": "Windsor/Stewardson-Strasburg", "West Central Coop": "Winchester West Central", "West Central": "Winchester West Central",
       "Calvary": "Springfield Calvary", "Western": "Barry Western", "Southeast": "Springfield Southeast", "Routt": "Jacksonville Routt", "Schlarman": "Danville Schlarman",
       "Lincolnwood": "Lincolnwood/Morrisonville", "First Baptist Academy": "O'Fallon First Baptist Academy", "Father McGivney": "Glen Carbon Father McGivney",
       "Miller Career": "St. Louis (MO.) Miller Career Academy", "Ritenour": "St. Louis (MO.) Rittenour", "St. Elmo-Brownstown": "St. Elmo/Brownstown",
       "St. Thomas More": "Champaign St. Thomas More", "Cerro Gordo": "Cerro Gordo/Bement", "Urbana University": "Urbana U-High", "Tri-City": "Tri-City/Sangamon Valley",
       "Alleman": "Rock Island Alleman", "Newman Central Catholic": "Sterling Newman", "Chicago Richards": "Chicago Richards", "Shepard": "Palos Heights Shepard",
       "St. Louis Normandy (Mo.)": "St. Louis (MO.) Normandy", "McCluer South-Berkeley (Mo.)": "St. Louis (MO.) STEAM", "Centennial": "Champaign Centennial",
       "Uni High": "Urbana U-High", "Cowden-Herrick/Beecher City": "CHBC", "Meridian": "Macon Meridian", "Marquette": "Alton Marquette", "Webber": "Webber Township", "Agape": "Carterville Agape Christian",
       "Century": "Ullin Century", "McCluer": "McCluer (MO.)", "Marmion": "Aurora Marmion", "Rockridge": "Taylor Ridge-Rockridge",
       "Bismarck-Henning Rossville-Alvin": "Bismarck-Henning-Rossville-Alvin", "Newman CC": "Sterling Newman", "Southwestern": "Piasa Southwestern",
       "Pekin (IL)": "Pekin", "Morton (Ill.)": "Morton", "Pekin (Ill.)": "Pekin", "Mater Dei": "Breese Mater Dei", "La Salle-Peru": "LaSalle-Peru", "Guilford": "Rockford Guilford", "Crowley": "Crowley (TX.)", "Beecher City": "CHBC", "Brownstown-St. Elmo": "St. Elmo/Brownstown",
       "Greenfield-Northwestern": "Greenfield/Northwestern", "Cornerstone Christian Academy": "Bloomington Cornerstone Christian", "Faith Bible": "Rosamond Faith Bible Christian Academy",
       "DuQuoin": "Du Quoin", "Notre Dame (Cape Girardeau)": "Cape Girardeau (MO.) Notre Dame", "La Salette": "Georgetown Notre Dame de La Salette Academy",
       "Community Christian": "Paducah (KY.) CCA", "Christian Heritage": "Christian Heritage Academy", "W. Vigo, Ind.": "West Vigo (IN.)",
       "McKinley CLA, Mo.": "St. Louis (MO.) McKinley", "Assumption, Davenport, Iowa": "Davenport Assumption (IA.)", "Morning Star, Iowa": "Morning Star", "Perspectives Leadership": "Chicago Perspectives-Leadership"}
HEADER_ONLY = {"Morton": "Cicero Morton"}
OTHER_ONLY = {"Unity Christian": "Unity Christian (northwest Illinois)"}   # statewide list: plays Quad Cities-area schools   # plain names that mean a different school under a Chicago-area tournament header
STATE = {"N.Y.": "NY.", "Calif.": "CA.", "Ind.": "IN.", "Mich.": "MI.", "Texas": "TX.", "Wis.": "WI.", "Mo.": "MO.", "Ky.": "KY.", "Iowa": "IA.", "Tenn.": "TN.", "Ohio": "OH.", "Pa.": "PA."}
def nm(t, other=False):
    t = nm0(t, other); return ALIASES.get(t, t)
def nm0(t, other=False):
    t = t.strip().replace("’", "'")
    if not other and t in HEADER_ONLY: return HEADER_ONLY[t]
    if other and t in OTHER_ONLY: return OTHER_ONLY[t]
    if t in REN: return REN[t]
    m = re.match(r"(.+?) \((Calif\.|Ind\.|Mich\.|Texas|Wis\.|Mo\.|Ky\.|Iowa|Tenn\.|Ohio|Pa\.)\)$", t)
    if m:
        base, st = m.group(1), STATE[m.group(2)]
        c = [k for k in known if f"({st})" in k and base.lower() in k.lower()]
        return c[0] if c else f"{base} ({st})"
    m = re.match(r"(.+?), (Wis\.|Iowa|Ind\.|Mo\.|Ky\.|N\.Y\.|Tenn\.|Ohio|Mich\.)$", t)
    if m: return f"{m.group(1)} ({STATE[m.group(2)]})"
    if t in CHI_NAMES and not other: return t if t.startswith("Chicago ") else "Chicago " + t
    return low.get(t.lower(), t)
def near(a, b):
    for g in d['games']:
        if {g['home'], g['away']} == {a, b} and abs((date.fromisoformat(g['date']) - date.fromisoformat(DATE)).days) <= 1: return g
SC = re.compile(r"^(.+?) (\d+), (.+?) (\d+)((?:, ?\(?\d?OT\)?|, ?title)*)$")
import glob
EARLIER = {}
for f in glob.glob(ROOT + '/archive/suntimes/scores/p*_suntimes.txt'):
    if f.endswith(OUT.split('/')[-1]): continue
    for l in open(f): EARLIER.setdefault(l.strip().replace(" (OT)", ""), f.split('/')[-1][1:9])
lines = open(PASTE).read().splitlines()
start = next((i for i, l in enumerate(lines) if l.strip().lower() == "boys basketball"), 0) + 1
mm, dd, yy = DATE[5:7], DATE[8:10], DATE[:4]
out = [f"# {mm}/{dd}/{yy}"]; dup, conf, skip, new = [], [], [], set()
header, other, block, hostl, loose = None, False, [], [], []
league = None; LEAGUE_GAMES = []
CONF_HDR = re.compile(r"^(WHITE|BLUE|RED|GREEN|NOBLE|METRO PREP|LAKE SHORE|CHICAGO PREP|CHICAGO CATHOLIC|CHICAGOLAND CHRISTIAN|CENTRAL SUBURBAN|MID-SUBURBAN|"
    r"NORTH SUBURBAN|NORTHEASTERN|NORTHERN LAKE COUNTY|SOUTH SUBURBAN|SOUTHWEST PRAIRIE|SOUTHWEST SUBURBAN|SOUTHLAND$|UPSTATE EIGHT|WEST SUBURBAN|"
    r"DUKANE|DUPAGE VALLEY|FOX VALLEY|ILLINOIS CENTRAL EIGHT|INTERSTATE EIGHT|KISHWAUKEE RIVER|LITTLE TEN|RIVER VALLEY$|TRI-COUNTY|EAST SUBURBAN|"
    r"BIG NORTHERN|NIC-10|THREE RIVERS|NORTHWEST UPSTATE|SUBURBAN CHRISTIAN|INDEPENDENT SCHOOL|PRIVATE SCHOOL|CHICAGO PUBLIC|PUBLIC LEAGUE)")
def flush():
    global block, hostl
    if header and (block or hostl):
        if block: out.extend([f"## neutral at {header.title()}"] + block + ["## end"])
        out.extend(hostl)
    block, hostl = [], []
for raw in lines[start:]:
    s = raw.strip()
    if not s: continue
    if s.lower().startswith("girls basketball"): break
    if re.match(r"(other|more) (scores )?from around|(other|more) scores", s.lower()): flush(); header, other = None, True; continue
    m = SC.match(s)
    if not m:
        if s.isupper(): flush(); league = s if CONF_HDR.match(s) else None; header = None if (s == "NONCONFERENCE" or league) else s; continue
        if re.search(r" at | vs\. ", s) and not re.search(r"\d", s): continue
        if s.strip("- ") == "": continue
        skip.append(s); continue
    a, sa, b, sb, ot = m.groups(); sa, sb = int(sa), int(sb)
    if sa == sb: skip.append(s + "  (tie)"); continue
    if min(sa, sb) < 5: skip.append(s + "  (score looks wrong)"); continue
    A, B = nm(a, other), nm(b, other)
    if league and not other: LEAGUE_GAMES.append([league, A, B])
    for t in (A, B):
        if t not in known: new.add(t)
    g = near(A, B)
    if g:
        ga = g['hs'] if g['home'] == A else g['as']; gb = g['as'] if g['home'] == A else g['hs']
        (dup if (ga, gb) == (sa, sb) else conf).append((A, sa, B, sb, ga, gb, g['date'])); continue
    line = f"{A} {sa}, {B} {sb}" + (" (OT)" if ot and "OT" in ot else "")
    if line.replace(" (OT)", "") in EARLIER: skip.append(s + f"  (same teams and score as {EARLIER[line.replace(' (OT)', '')]}: likely a repeat)"); continue
    if other or header is None: loose.append(line); continue
    hosts = [h.strip().lower() for h in header.split("/")]
    host = None
    if len(hosts) == 1:
        for t in (A, B):
            if t.lower() == hosts[0] or t.lower().replace("chicago ", "").replace("blue island ", "") == hosts[0]: host = t
    if host: hostl += [f"{B if host == A else A} @ {host}", line]
    else: block.append(line)
flush(); out += loose
open(OUT, "w").write("\n".join(out) + "\n")
import os
os.makedirs(ROOT + '/archive/suntimes/leagues/by_date', exist_ok=True)
json.dump(LEAGUE_GAMES, open(f'{ROOT}/archive/suntimes/leagues/by_date/{DATE}.json', 'w'))
print(f"{sum(1 for l in out if SC.match(l.replace(' (OT)', '')))} new games written")
print("already in our data:", len(dup))
for c in conf: print(f"CONFLICT  Sun-Times {c[0]} {c[1]}, {c[2]} {c[3]}  | ours {c[4]}-{c[5]} on {c[6]}")
for s in skip: print("SKIPPED  ", s)
print("new names:", len(new)); print(", ".join(sorted(new)))
