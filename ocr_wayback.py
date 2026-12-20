"""OCR a phone screenshot of the archived ABV scoreboard (white/red text on black). Prints lines; red lines prefixed with '# ' (dates) or '## ' (headers)."""
import cv2, sys, numpy as np, pytesseract, re
img = cv2.imread(sys.argv[1])
h, w = img.shape[:2]
x0, x1 = int(w * 0.058), int(w * 0.66)          # text column inside the black panel
col = img[:, x0:x1]
hsv = cv2.cvtColor(col, cv2.COLOR_BGR2HSV)
white = cv2.inRange(hsv, (0, 0, 150), (180, 70, 255))
red = cv2.inRange(hsv, (0, 110, 110), (12, 255, 255)) | cv2.inRange(hsv, (168, 110, 110), (180, 255, 255))
# drop the solid red page border: only keep red inside dark panel rows
ink = white | red
rows = np.where(ink.sum(1) > 0)[0]
# split into text lines by gaps
lines, start, prev = [], None, None
for r in rows:
    if start is None: start = prev = r; continue
    if r - prev > 2: lines.append((start, prev)); start = r
    prev = r
if start is not None: lines.append((start, prev))
out = []
for a, b in lines:
    if b - a < 4: continue
    band_w = white[max(0, a - 2):b + 3]; band_r = red[max(0, a - 2):b + 3]
    is_red = band_r.sum() > band_w.sum()
    band = 255 - (band_w | band_r)
    band = cv2.resize(band, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
    band = cv2.copyMakeBorder(band, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255)
    t = pytesseract.image_to_string(band, config="--psm 7").strip()
    if not t: continue
    out.append(("# " if is_red else "") + t)
print("\n".join(out))
