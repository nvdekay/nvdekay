"""Render the public GitHub contribution calendar as a Tokyo Night SVG."""
import datetime as dt
import re
import sys
import urllib.request

USER = sys.argv[1]
OUT = sys.argv[2]

BG, EMPTY, TEXT, MUTED = "#1a1b27", "#24283b", "#c0caf5", "#565f89"
LEVELS = [EMPTY, "#33467c", "#5375d4", "#7aa2f7", "#bb9af7"]
CELL, GAP, LEFT, TOP = 11, 3, 36, 46

req = urllib.request.Request(
    f"https://github.com/users/{USER}/contributions",
    headers={"User-Agent": "contrib-graph"},
)
html = urllib.request.urlopen(req, timeout=30).read().decode()

days = {}
for td in re.findall(r"<td[^>]*ContributionCalendar-day[^>]*>", html):
    d = re.search(r'data-date="([\d-]+)"', td)
    lv = re.search(r'data-level="(\d)"', td)
    if d and lv:
        days[dt.date.fromisoformat(d.group(1))] = int(lv.group(1))
if not days:
    sys.exit("no contribution data found")

total = re.search(r"([\d,]+)\s+contributions?\s+in the last year", html)
total = total.group(1) if total else ""

start = min(days)
start -= dt.timedelta(days=(start.weekday() + 1) % 7)  # back to Sunday
weeks = (max(days) - start).days // 7 + 1
width = LEFT + weeks * (CELL + GAP) + 20
height = TOP + 7 * (CELL + GAP) + 34

out = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
    f'viewBox="0 0 {width} {height}" font-family="Segoe UI,Ubuntu,Helvetica,Arial,sans-serif">',
    f'<rect width="100%" height="100%" rx="12" fill="{BG}"/>',
    f'<text x="{LEFT}" y="22" fill="#7aa2f7" font-size="14" font-weight="600">'
    f"{total} contributions in the last year</text>",
]

last_month = None
for d, lv in sorted(days.items()):
    col = (d - start).days // 7
    row = (d.weekday() + 1) % 7
    x = LEFT + col * (CELL + GAP)
    y = TOP + row * (CELL + GAP)
    if row == 0 and d.month != last_month:
        last_month = d.month
        # label each month at its first full week; skip if it would run off the end
        if weeks - col >= 3:
            out.append(f'<text x="{x}" y="{TOP - 8}" fill="{TEXT}" font-size="10">{d:%b}</text>')
    out.append(
        f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" fill="{LEVELS[lv]}">'
        f"<title>{d:%b %d, %Y}</title></rect>"
    )

for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
    y = TOP + row * (CELL + GAP) + CELL - 2
    out.append(f'<text x="{LEFT - 8}" y="{y}" fill="{MUTED}" font-size="9" text-anchor="end">{name}</text>')

ly = TOP + 7 * (CELL + GAP) + 12
lx = width - 20 - 5 * (CELL + GAP) - 34
out.append(f'<text x="{lx - 6}" y="{ly + 9}" fill="{MUTED}" font-size="9" text-anchor="end">Less</text>')
for i, c in enumerate(LEVELS):
    out.append(f'<rect x="{lx + i * (CELL + GAP)}" y="{ly}" width="{CELL}" height="{CELL}" rx="2" fill="{c}"/>')
out.append(f'<text x="{lx + 5 * (CELL + GAP) + 4}" y="{ly + 9}" fill="{MUTED}" font-size="9">More</text>')
out.append("</svg>")

with open(OUT, "w") as f:
    f.write("\n".join(out))
print(f"wrote {OUT}: {len(days)} days, {weeks} weeks, total={total}")
