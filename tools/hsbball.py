"""Read a pasted hsbball.com schedule page (Jack Gleason's statewide schedule) into upcoming games.
usage: python3 tools/hsbball.py schedules_other/hsbball_<date>.txt
Archived, not used on the site for now (Dec. 24, 2026). Writes archive/hsbball/hsbball_games.txt ("date | host | A vs. B", the shootouts.txt format) and
sims/hsbball_tournaments.json (tournament pages). Games without both teams named (later rounds) are left out."""
import json, re, sys, os, ast, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = json.load(open(ROOT + '/app/data.json'))
known = {t for k in ('games', 'prev_games', 'prev2_games', 'prev3_games') for g in d[k] for t in (g['home'], g['away'])}
known |= {s[k] for s in d.get('nonconf', []) for k in ('home', 'away')}
low = {t.lower(): t for t in known}
src = open(ROOT + '/build_data.py').read(); i = src.index('ALIASES = {'); j = src.index('\n}\n', i) + 2
ALIASES = ast.literal_eval(src[i + len('ALIASES = '):j])
CHI = {x.strip() for x in open(ROOT + '/tools/suntimes.py').read().split('CHI_NAMES = {x.strip() for x in """')[1].split('""".split')[0].split(",")}
REN = {"Cowden-Herrick-BC": "CHBC", "Newman": "Sterling Newman", "Monmouth United": "United", "Morton (IL)": "Morton", "Morton": "Cicero Morton",
       "Richards": "Oak Lawn Richards", "Agricultural Science": "Chicago Ag. Science", "Thornton Fr. North": "TF North", "Thornton Fr. South": "TF South",
       "Bushnell-Praire City": "Bushnell-Prairie City", "Gardner-So. Wilmington": "Gardner-South Wilmington", "Marquette": "Ottawa Marquette",
       "Unity Christian (Decatur)": "Decatur Unity Christian", "Calvary (Decatur)": "Decatur Calvary", "Williamville": "Williamsville",
       "Unity Christian": "Unity Christian (Christ the King tournament)", "Bloomington Cent Cath": "Bloomington Central Catholic",
       "Notre Dame (Quincy)": "Quincy Notre Dame", "University High (Normal)": "Normal U-High", "Normal": "Normal Community",
       "Perspectives-MSA": "Chicago Perspectives-MS", "Peroai": "Peoria", "Wheaton-Warr. South": "Wheaton-Warrenville South", "Glenwood": "Chatham Glenwood",
       "MacArthur": "Decatur MacArthur", "Althoff": "Belleville Althoff", "Eisenhower (Decatur)": "Decatur Eisenhower", "Centennial": "Champaign Centennial",
       "Lanphier": "Springfield Lanphier", "Washington (IL)": "Washington", "Olney": "Richland County", "Plesant Plains": "Pleasant Plains",
       "Moweaqua Central A&M": "Central A&M", "St. Anthony": "Effingham St. Anthony", "Richwoods": "Peoria Richwoods", "Lake Park": "Roselle Lake Park",
       "DePaul": "DePaul Prep", "Homewod-Flossmor": "Homewood-Flossmoor", "Manual": "Peoria Manual", "Providence": "New Lenox Providence",
       "Eisenhower": "Blue Island Eisenhower", "Hammond Central": "Hammond Central (IN.)", "Marmion": "Aurora Marmion", "Bremen": "Midlothian Bremen",
       "St. Francis": "Wheaton St. Francis", "Perspectives-Lead": "Chicago Perspectives-Leadership", "Notre Dame": "Niles Notre Dame",
       "Ridgewood (IL)": "Cambridge Ridgewood", "Notre Dame (Peoria)": "Peoria Notre Dame", "Alleman": "Rock Island Alleman", "PORTA": "Petersburg PORTA",
       "Woodland": "Streator Woodland", "Phoenic": "Phoenix", "Englewood": "Chicago Englewood", "Thornridge": "Dolton Thornridge", "Lisle": "Lisle",
       "Mount Carmel": "Chicago Mt. Carmel", "Guilford": "Rockford Guilford", "Wilmot Union (WI)": "Wilmot Union (WI.)", "Springfield Southeast": "Springfield Southeast"}
STATES = {"TN": "TN.", "MO": "MO.", "FL": "FL.", "IN": "IN.", "MS": "MS.", "WI": "WI."}
def nm(t):
    t = t.strip()
    t = REN.get(t, t)
    m = re.match(r"(.+?) \((TN|MO|FL|IN|MS|WI)\)$", t)
    if m:
        base, st = m.group(1), STATES[m.group(2)]
        c = [k for k in known if f"({st})" in k and base.lower() in k.lower()]
        t = c[0] if len(c) == 1 else f"{base} ({st})"
    elif t in CHI and not t.startswith("Chicago "): t = "Chicago " + t
    t = low.get(t.lower(), t)
    return ALIASES.get(t, t)
HOST = {"DE KALB": "DeKalb", "LA MOILLE": "LaMoille", "MANLEY": "Chicago Manley", "GOODE": "Chicago Goode", "BLOOMINGTON / NORMAL": "Bloomington-Normal",
        "IC CATHOLIC / WESTMONT": "IC Catholic and Westmont", "EFFINGHAM / TEUTOPOLIS": "Effingham and Teutopolis"}
SKIP_EVENTS = {"DIETERICH", "EFFINGHAM / TEUTOPOLIS"}   # already on the site from A Baseline View
SIM_RR = {"MANLEY", "TAYLORVILLE", "ERIE-PROPHETSTOWN"}   # every pool game is named
SHOOTOUT = {"CHRISTIAN LIFE"}         # one day, everyone plays once
MONTHS = {"December": 12, "Dec.": 12, "January": 1, "Jan.": 1}
lines = open(sys.argv[1]).read().splitlines()
date = None; ev = None; site = None; div = None
games = []   # (date, event, division, host, a, b)
for raw in lines:
    s = raw.strip()
    m = re.match(r"^\w+day, (December|Dec\.|January|Jan\.) (\d+), (\d{4})$", s)
    if m: date = f"{m.group(3)}-{MONTHS[m.group(1)]:02d}-{int(m.group(2)):02d}"; ev = None; continue
    if not s or date is None: continue
    if raw.startswith("\t") and s.isupper() and not re.search(r"\d", s): ev = s; site = None; div = None; continue
    if s.startswith("at ") and "," not in s: site = nm(s[3:]); continue
    if s in ("Small Schools", "Large Schools"): div = s; continue
    s = re.sub(r",\s*\d{1,2}:\d{2}\s*(a|am|E)?$", "", s).strip()
    neutral_site = None
    m = re.match(r"^(.+?) vs\. (.+?)(?:, (\d{1,2}:\d{2})\s*(?:a|am)?)?(?:, at (.+))?$", s)
    m2 = re.match(r"^(.+?) at (.+?)$", s)
    if m and "TBA" not in s and not re.search(r"Final|Place|Round|Crossover|Championship", s):
        a, b = nm(m.group(1)), nm(m.group(2).split(",")[0]); neutral_site = m.group(4)
        host = neutral_site or site or (HOST.get(ev) or nm(ev.title().replace("Dekalb", "DeKalb")) if ev else None)
        games.append((date, ev, div, host, a, b))
    elif m2 and ev and ev.startswith("NON CONFERENCE"):
        a, b = nm(m2.group(1)), nm(m2.group(2)); games.append((date, ev, None, b, a, b))
ev_games = {}
for g in games: ev_games.setdefault((g[1], g[2]), []).append(g)
out = ["# hsbball.com schedule (www.hsbball.com/schedules.html, Jack Gleason), pasted Dec. 24, 2026. Named games only;",
       "# later rounds without both teams named are left out. date | host | game; the host plays at home, others neutral."]
so_lines, tours = [], []
fmt_date = lambda ds: ", ".join(sorted({f"Dec. {int(x[8:])}" for x in ds}))
for (ev, div), gs in ev_games.items():
    if ev in SKIP_EVENTS: continue
    for (dt, _, _, host, a, b) in gs:
        (so_lines if ev in SHOOTOUT else out).append(f"{dt} | {host} | {a} vs. {b}")
    if ev.startswith("NON CONFERENCE") or ev in SHOOTOUT or len(gs) < 2: continue
    hostname = HOST.get(ev) or nm(ev.title().replace("Dekalb", "DeKalb"))
    label = f"{hostname} holiday tournament" + (f" ({div.lower()})" if div else "")
    slug = "hsb-" + re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")
    rr = ev in SIM_RR
    tours.append({"slug": slug, "name": label[0].upper() + label[1:], "short": label[0].upper() + label[1:], "host": hostname,
                  "dates": f"Starts {fmt_date([g[0] for g in gs]).split(', ')[0]}, 2026", "source": "https://www.hsbball.com/schedules.html",
                  "format": "Pool play: every pool game is listed." if rr else "Only the first-round and pool games with both teams named are listed so far.",
                  "simulate": rr, **({"kind": "rr"} if rr else {}),
                  "games": [{"date": dt, "a": a, "b": b, "host": host, "id": f"G{k + 1}", "round": "Pool play" if rr else "First round"}
                            for k, (dt, _, _, host, a, b) in enumerate(gs)]})
open(ROOT + '/archive/hsbball/hsbball_games.txt', 'w').write("\n".join(out) + "\n")
open(ROOT + '/archive/hsbball/hsbball_shootouts.txt', 'w').write("\n".join(so_lines) + "\n")
json.dump(tours, open(ROOT + '/archive/hsbball/hsbball_tournaments.json', 'w'), indent=1)
newn = sorted({t for g in games for t in g[4:] if t not in known})
print(len(games), "named games;", len(tours), "tournaments;", len(so_lines), "shootout games")
print("new names:", ", ".join(newn))
