"""Static extras built after the forecasts: a calendar (.ics) for every team.

app/cal/<team>.ics holds the team's whole season: finals with scores, upcoming games with the latest forecast.
Calendar apps that subscribe to the URL pick up new forecasts and scores each time the site rebuilds."""
import json, os, re, glob

SITE = "https://aaronneallucas.github.io/sicrystalball/app/"
d = json.load(open("app/data.json"))

def slug(t): return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")
def tslug(t): return re.sub(r"[^a-z0-9]+", "-", t.lower().replace("&", "and")).strip("-")
def gid(date, away, home): return f"game-{date}-{slug(away)}-at-{slug(home)}"
def esc(s): return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")
def fold(line):
    b = line.encode("utf-8"); out = []
    while len(b) > 75:
        cut = 75 if not out else 74
        while (b[cut] & 0xC0) == 0x80: cut -= 1   # don't split a UTF-8 character
        out.append(b[:cut]); b = b[cut:]
    out.append(b)
    return "\r\n ".join(x.decode("utf-8") for x in out)

def tip(date, a, b):
    t = d.get("sims", {}).get("times", {}).get("|".join([date] + sorted((a, b))), "")
    m = re.match(r"(\d{1,2}):(\d\d)\s*([ap])m", t.strip().lower())
    if not m: return None
    h = int(m.group(1)) % 12 + (12 if m.group(3) == "p" else 0)
    return f"{date.replace('-', '')}T{h:02d}{m.group(2)}00"

VTZ = """BEGIN:VTIMEZONE
TZID:America/Chicago
BEGIN:DAYLIGHT
TZOFFSETFROM:-0600
TZOFFSETTO:-0500
TZNAME:CDT
DTSTART:19700308T020000
RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=2SU
END:DAYLIGHT
BEGIN:STANDARD
TZOFFSETFROM:-0500
TZOFFSETTO:-0600
TZNAME:CST
DTSTART:19701101T020000
RRULE:FREQ=YEARLY;BYMONTH=11;BYDAY=1SU
END:STANDARD
END:VTIMEZONE"""

MON = ["Jan.", "Feb.", "March", "April", "May", "June", "July", "Aug.", "Sept.", "Oct.", "Nov.", "Dec."]
def nice(s): y, m, dd = map(int, s.split("-")); return f"{MON[m - 1]} {dd}"
def pct(p): return "<1%" if p < 0.005 else ">99%" if p > 0.995 else f"{round(p * 100)}%"

def main():
    played = {}
    for g in d["games"]:
        played[(g["date"], frozenset((g["home"], g["away"])))] = g
    latest = {}
    for f in d["forecasts"]:
        k = (f["date"], frozenset((f["home"], f["away"])))
        if k in played: continue
        if k not in latest or f["made_at"] > latest[k]["made_at"]: latest[k] = f
    by = {}
    for g in played.values():
        for t in (g["home"], g["away"]): by.setdefault(t, []).append(("final", g))
    for f in latest.values():
        for t in (f["home"], f["away"]): by.setdefault(t, []).append(("next", f))
    os.makedirs("app/cal", exist_ok=True)
    for old in glob.glob("app/cal/*.ics"): os.remove(old)
    stamp = d["updated"].replace("-", "") + "T120000Z"
    for team, items in by.items():
        if not any(k == "next" for k, _ in items) and len(items) < 3: continue
        ev = []
        for kind, g in sorted(items, key=lambda x: x[1]["date"]):
            neutral = g.get("neutral") if kind == "next" else g.get("site") == "neutral"
            sep = " vs. " if neutral else " at "
            if kind == "final":
                w, l = (g["home"], g["away"]) if g["hs"] > g["as"] else (g["away"], g["home"])
                ws, ls = max(g["hs"], g["as"]), min(g["hs"], g["as"])
                summ = f"Final: {w} {ws}, {l} {ls}{' (OT)' if g.get('ot') else ''}"
                desc = f"{g['away']}{sep}{g['home']}"
            else:
                summ = f"{g['away']}{sep}{g['home']}"
                fav, p = (g["home"], g["p"]) if g["p"] >= 0.5 else (g["away"], 1 - g["p"])
                desc = (f"Forecast: {fav} {pct(p)} to win, by about {round(abs(g['margin']))} "
                        f"(projected {g['home']} {g['hs_pred']}, {g['away']} {g['as_pred']}). "
                        f"Ratings through {nice(g['data_through'])}." if g.get("rated", True) else "No forecast yet.")
            url = SITE + "#" + gid(g["date"], g["away"], g["home"])
            t0 = tip(g["date"], g["home"], g["away"])
            if t0:
                hh = int(t0[9:11]) + 1; t1 = t0[:9] + f"{hh:02d}" + t0[11:13] + "30"
                when = [f"DTSTART;TZID=America/Chicago:{t0}", f"DTEND;TZID=America/Chicago:{t1}"]
            else:
                ds = g["date"].replace("-", "")
                import datetime; nx = (datetime.date(*map(int, g["date"].split("-"))) + datetime.timedelta(days=1)).strftime("%Y%m%d")
                when = [f"DTSTART;VALUE=DATE:{ds}", f"DTEND;VALUE=DATE:{nx}"]
            ev += ["BEGIN:VEVENT", f"UID:{gid(g['date'], g['away'], g['home'])}@sicrystalball", f"DTSTAMP:{stamp}", *when,
                   f"SUMMARY:{esc(summ)}", f"DESCRIPTION:{esc(desc + ' ' + url)}", f"URL:{url}", "TRANSP:TRANSPARENT", "END:VEVENT"]
        lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Aaron's Crystal Ball//Schedules//EN", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
                 f"X-WR-CALNAME:{esc(team)} basketball (Crystal Ball)", "X-WR-TIMEZONE:America/Chicago",
                 "REFRESH-INTERVAL;VALUE=DURATION:PT6H", "X-PUBLISHED-TTL:PT6H", *VTZ.split("\n"), *ev, "END:VCALENDAR"]
        open(f"app/cal/{tslug(team)}.ics", "w", newline="").write("\r\n".join(fold(x) for x in lines) + "\r\n")
    print("calendars:", len(glob.glob("app/cal/*.ics")))

if __name__ == "__main__":
    main()
