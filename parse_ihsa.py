"""Parse a copy-paste of the IHSA ScoreZone page (one date) into games with home/away and site notes."""
import re, sys, json
score_re = re.compile(r"^\s*(\d+)\s*\[(\w[\w ]*)\]\((https://www\.ihsa\.org/scores/game/[^)]+)\)\s*(\d+)\s*$")
def parse(path, date):
    lines = [l.rstrip("\n") for l in open(path, encoding="utf-8")]
    games, i = [], 0
    if lines and lines[0].startswith("Away"): i = 1
    while i < len(lines):
        if i + 2 < len(lines) and score_re.match(lines[i + 1]):
            away = lines[i].strip(); m = score_re.match(lines[i + 1]); home = lines[i + 2].strip()
            g = {"date": date, "away": away, "home": home, "as": int(m.group(1)), "hs": int(m.group(4)),
                 "status": m.group(2), "url": m.group(3), "site_note": ""}
            j = i + 3
            while j < len(lines) and not lines[j].strip(): j += 1
            # a note line follows when the line after it is not itself a score line
            if j < len(lines) and not (j + 1 < len(lines) and score_re.match(lines[j + 1])):
                g["site_note"] = lines[j].strip(); j += 1
            games.append(g); i = j
        else:
            i += 1
    return games
if __name__ == "__main__":
    g = parse(sys.argv[1], sys.argv[2]); print(len(g), "games"); json.dump(g, open(sys.argv[3], "w"), indent=1)
