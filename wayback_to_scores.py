"""Convert copied text of an archived ABV scoreboard into our scores format.
Usage: python3 wayback_to_scores.py src dst FALL_YEAR
Headers run newest to oldest, season Nov-Mar. Handles:
- date typos (fixed by season) and dash dates ("02-14-2023")
- "At <event>" sections -> neutral
- IHSA playoff headers ("Nokomis Regional", "Pinckneyville Sectional", "2A Carbondale Super-Sectional"):
  the host school plays at home; any other game in that section is neutral
- place suffixes ("- Championship", "(Third Place)") and small typos
- the same game posted on two nearby dates (same teams, same score within 14 days): newest kept
"""
import re, sys, datetime as dt
SEASON = int(sys.argv[3]) if len(sys.argv) > 3 else 2024
src, dst = sys.argv[1], sys.argv[2]
date_re = re.compile(r"^(\d{1,2})[/-](\d{1,2})[/-](\d{4})$")
score_re = re.compile(r"^(.*?)\s+(\d+),\s+(.*?)\s+(\d+)(\s*\(\d*OT\))?$")
PLAYOFF = re.compile(r"^(?:IHSA\s+)?(?:\dA\s+)?(.+?)\s+(Regional|Sectional|Super-Sectional)$")
SKIP = re.compile(r"^(Semifinals|Quarterfinals|Play In Games|Championship Game|Postponed or Cancelled)$", re.I)
TYPOS = [(r"^Mound Carmel\b", "Mount Carmel"), (r"Marion Agape Christopher", "Marion Agape Christian"),
         (r"^Jackonville\b", "Jacksonville"), (r"(\D)(\d+),(?=\S)", r"\1\2, "), (r"([A-Za-z])(\d+),", r"\1 \2,"),
         (r"(\d+)\.\s+(?=[A-Z])", r"\1, "), (r"^(Waterloo Gibault \d+) (Waterloo \d+)$", r"\1, \2")]
SUFFIX = [re.compile(r"\s*[-–]\s*(Championship|Third Place|Fifth Place|Seventh Place|Consolation Championship|Ninth Place)\.?$", re.I),
          re.compile(r"\s*\((Championship|Third Place|Fifth Place|Seventh Place|Consolation Championship|\d+(st|nd|rd|th) Place)\)$", re.I)]
out, issues, prev = [], [], None
section = None          # ("neutral", name) or ("playoff", host, name)
seen = {}               # (pair, scores) -> date already kept

def season_date(m, d):
    return dt.date(SEASON if m >= 8 else SEASON + 1, m, d)
def close():
    global section
    if section and section[0] == "neutral": out.append("## end")
    section = None

for raw in open(src, encoding="utf-8"):
    ln = raw.strip()
    if not ln: continue
    m = date_re.match(ln)
    if m:
        mo, da = int(m.group(1)), int(m.group(2))
        if mo == 0: mo = prev.month if prev else 1
        d = season_date(mo, da)
        if f"{d.month:02d}/{d.day:02d}/{d.year}" != ln: issues.append(f"date header '{ln}' read as {d}")
        close(); out.append(f"# {d.month:02d}/{d.day:02d}/{d.year}"); prev = d; continue
    if re.match(r"^(Other Games|Other Scores)$", ln, re.I) or SKIP.match(ln):
        close(); continue
    if ln.lower().startswith("at "):
        close(); out.append(f"## neutral {ln}"); section = ("neutral", ln); continue
    pm = PLAYOFF.match(ln)
    if pm:
        close(); section = ("playoff", pm.group(1).strip(), ln); continue
    if " vs. " in ln or ln.endswith(" vs"):
        continue                                       # not played yet
    for a, b in TYPOS: ln = re.sub(a, b, ln)
    for s in SUFFIX: ln = s.sub("", ln)
    sm = score_re.match(ln)
    if sm and prev:
        w, ws, l, ls = sm.group(1), sm.group(2), sm.group(3), sm.group(4)
        k = (tuple(sorted([w, l])), ws, ls)
        if k in seen and (seen[k] - prev).days <= 14:
            issues.append(f"{prev}: '{ln}' already posted {seen[k]}; kept the {seen[k]} entry"); continue
        seen[k] = prev
        if section and section[0] == "playoff":
            host = section[1]
            if host in (w, l):
                other = l if host == w else w
                out.append(f"{other} @ {host}"); out.append(ln)
            else:
                out.append(f"## neutral {section[2]}"); out.append(ln); out.append("## end")
            continue
    out.append(ln)
close()
open(dst, "w").write("\n".join(out) + "\n")
print("\n".join(issues))
