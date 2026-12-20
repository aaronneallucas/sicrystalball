"""Read team colors from ABV team-name banners: background = main color, lettering = second color.
Usage: python3 banners.py out.json Conference 'suffix|Team' ..."""
import sys, glob, json, collections
from PIL import Image
D = glob.glob("/tmp/claude-tool-results/*/")[0]
def colors(path):
    im = Image.open(path).convert("RGB"); w, h = im.size
    px = [im.getpixel((x, y)) for x in range(0, w, 2) for y in range(0, h, 2)]
    q = lambda c: tuple(v // 16 * 16 + 8 for v in c)
    cnt = collections.Counter(q(c) for c in px); bg = cnt.most_common(1)[0][0]
    far = lambda a, b: sum((x - y) ** 2 for x, y in zip(a, b)) ** .5
    tx = next(c for c, n in cnt.most_common(40) if far(c, bg) > 120)
    def avg(b):
        s = [c for c in px if q(c) == b]; return "#%02x%02x%02x" % tuple(sum(v[i] for v in s) // len(s) for i in range(3))
    return [avg(bg), avg(tx)]
out, conf = sys.argv[1], sys.argv[2]
rows = []
for a in sys.argv[3:]:
    suf, team = a.split("|")
    rows.append({"team": team, "conference": conf, "colors": colors(glob.glob(D + f"*{suf}.jpg")[0])})
json.dump(rows, open(out, "w"), indent=1)
for r in rows: print(r["team"], r["colors"])
