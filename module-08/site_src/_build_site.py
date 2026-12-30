"""Generate the local practice site for the scraping lab.

A static site with deliberately real-world-messy HTML: three date
formats, magnitudes buried in spans, missing cells, inconsistent
whitespace, pagination, and a robots.txt that actually disallows
something.

Six of these events are the SAME events USGS reports, with slightly
different values -- which is the point of PROJECT 2.
"""
import json, random, shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

random.seed(20261230)
OUT = Path(__file__).parent.parent / "site"
if OUT.exists():
    shutil.rmtree(OUT)
(OUT / "bulletins").mkdir(parents=True)
(OUT / "internal").mkdir(parents=True)

DHAKA = timezone(timedelta(hours=6))

# --- the six that also appear in the USGS fixtures, on purpose -------------
# (ids here match module-08/data/cached_pages: us70000014 etc.)
OVERLAP = [
    # usgs_id,      bulletin_id, place,                      mag_usgs, mag_bull, min_offset
    ("us70000014", "BGS-2026-1101-A", "Kermadec Islands region",      7.2, 7.4,  2),
    ("us70000025", "BGS-2026-1101-B", "Izu Islands, Japan region",    5.0, 5.2, -3),
    ("us70000009", "BGS-2026-1101-C", "Vanuatu",                      6.7, 6.6,  5),
    ("us70000038", "BGS-2026-1102-A", "Banda Sea",                    5.4, 5.4,  0),
    ("us70000051", "BGS-2026-1102-B", "Hindu Kush region, Afghanistan", 6.1, 6.3, -2),
    ("us70000067", "BGS-2026-1103-A", "Mindanao, Philippines",        4.9, 5.1,  4),
]

PLACES = [
    ("Chattogram offshore", 22.1, 91.8), ("Sylhet basin", 24.9, 91.9),
    ("Rangpur", 25.7, 89.3), ("Cox's Bazar", 21.4, 92.0),
    ("Mymensingh", 24.8, 90.4), ("Barishal", 22.7, 90.4),
    ("Teknaf ridge", 20.9, 92.3), ("Jamuna corridor", 24.1, 89.7),
]
LEVELS = ["Minor", "Moderate", "Strong", "Severe"]
DISTRICTS = ["Chattogram", "Cox's Bazar", "Sylhet", "Rangpur", "Dhaka",
             "Khulna", "Barishal", "Mymensingh", "Rajshahi"]

# three date formats, because real sites never pick one
def fmt_date(dt, style):
    if style == 0:
        return dt.strftime("%d %B %Y, %H:%M")          # 03 November 2026, 14:25
    if style == 1:
        return dt.strftime("%Y-%m-%d %H:%M")           # 2026-11-03 14:25
    return dt.strftime("%d/%m/%Y %I:%M %p")            # 03/11/2026 02:25 PM

rows = []
base = datetime(2026, 11, 1, tzinfo=DHAKA)

# overlapping events first, timed to match the USGS fixtures (read below)
usgs_times = {}
cp = Path(__file__).parent.parent / "data" / "cached_pages"
for f in sorted(cp.glob("page_*.json")):
    for feat in json.loads(f.read_text())["features"]:
        usgs_times[feat["id"]] = feat["properties"]["time"]

for i, (uid, bid, place, mu, mb, off) in enumerate(OVERLAP):
    ms = usgs_times.get(uid)
    if ms is None:          # fixture ids shifted; fall back to a sane time
        t = base + timedelta(days=i // 3, hours=8 + i)
    else:
        t = datetime.fromtimestamp(ms / 1000, tz=timezone.utc).astimezone(DHAKA)
    t = t + timedelta(minutes=off)
    rows.append(dict(bid=bid, place=place, t=t, mag=mb, style=i % 3,
                     level=LEVELS[min(3, int(mb) - 4)],
                     districts=random.sample(DISTRICTS, random.randint(1, 3)),
                     felt=random.choice([None, "Yes", "No"]),
                     depth=round(random.uniform(10, 180), 1),
                     overlap=uid))

# plus local-only events
for i in range(42):
    place, lat, lon = random.choice(PLACES)
    t = base + timedelta(days=random.randint(0, 6), hours=random.randint(0, 23),
                         minutes=random.randint(0, 59))
    mag = round(random.uniform(3.1, 6.4), 1)
    rows.append(dict(bid=f"BGS-2026-{t.strftime('%m%d')}-{chr(68 + i % 20)}{i}",
                     place=place, t=t, mag=mag, style=i % 3,
                     level=LEVELS[min(3, max(0, int(mag) - 3))],
                     districts=random.sample(DISTRICTS, random.randint(1, 3)),
                     felt=random.choice([None, "Yes", "No"]),
                     depth=round(random.uniform(5, 220), 1), overlap=None))

rows.sort(key=lambda r: r["t"])

CSS = """
body{font-family:Georgia,serif;max-width:860px;margin:0 auto;padding:24px;color:#222}
h1{border-bottom:3px double #555;padding-bottom:8px}
table{border-collapse:collapse;width:100%;margin:18px 0}
th{background:#e8e8e8;text-align:left;padding:7px 9px;border:1px solid #bbb}
td{padding:7px 9px;border:1px solid #ddd;vertical-align:top}
.mag{font-weight:bold}
.lvl-Severe{color:#a00}.lvl-Strong{color:#c60}.lvl-Moderate{color:#660}
.pager{margin:20px 0;font-size:15px}
.note{background:#fffbe6;border-left:4px solid #e0b000;padding:10px 14px;font-size:14px}
footer{margin-top:40px;border-top:1px solid #ccc;padding-top:10px;font-size:12px;color:#666}
"""
(OUT / "style.css").write_text(CSS, encoding="utf-8")

PAGE_SIZE = 12
pages = [rows[i:i + PAGE_SIZE] for i in range(0, len(rows), PAGE_SIZE)]


def row_html(r):
    # deliberately inconsistent: some cells padded, some empty, the
    # magnitude wrapped in a span with a unit glued on
    felt = r["felt"] or ""
    districts = ", ".join(r["districts"])
    return f"""      <tr class="event" data-bulletin-id="{r['bid']}">
        <td class="bid">{r['bid']}</td>
        <td class="when">{fmt_date(r['t'], r['style'])}</td>
        <td class="loc">  {r['place']}  </td>
        <td class="magnitude"><span class="mag">M {r['mag']}</span></td>
        <td class="level lvl-{r['level']}">{r['level']}</td>
        <td class="depth">{r['depth']} km</td>
        <td class="districts">{districts}</td>
        <td class="felt">{felt}</td>
      </tr>"""


for pno, chunk in enumerate(pages, 1):
    prev = f'<a href="page-{pno-1}.html">&laquo; Previous</a>' if pno > 1 else "&laquo; Previous"
    nxt = f'<a href="page-{pno+1}.html">Next &raquo;</a>' if pno < len(pages) else "Next &raquo;"
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Seismic Bulletin — page {pno} — BGS (practice site)</title>
<link rel="stylesheet" href="../style.css">
</head>
<body>
<h1>Regional Seismic Bulletin</h1>
<p class="note"><strong>Practice site.</strong> Generated for the Ostad Data
Engineering bootcamp. Not a real agency, not real data.</p>

<p>Reported events, page {pno} of {len(pages)}.</p>

<table id="events">
  <thead>
    <tr><th>Bulletin ID</th><th>Reported at (BST)</th><th>Location</th>
        <th>Magnitude</th><th>Level</th><th>Depth</th>
        <th>Districts affected</th><th>Felt reports</th></tr>
  </thead>
  <tbody>
{chr(10).join(row_html(r) for r in chunk)}
  </tbody>
</table>

<p class="pager">{prev} &nbsp;|&nbsp; page {pno} of {len(pages)} &nbsp;|&nbsp; {nxt}</p>

<footer>Times are Bangladesh Standard Time (UTC+6). Bulletin data is
provisional and may be revised.</footer>
</body>
</html>
"""
    (OUT / "bulletins" / f"page-{pno}.html").write_text(html, encoding="utf-8")

index = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>BGS — practice site</title><link rel="stylesheet" href="style.css"></head>
<body>
<h1>Bureau of Geological Surveys <em>(practice site)</em></h1>
<p class="note"><strong>This is a teaching fixture.</strong> It is not a real
organisation and the data is generated. It exists so you can practise scraping
without troubling anybody's real server.</p>
<ul>
  <li><a href="bulletins/page-1.html">Seismic bulletin</a> — {len(rows)} events across {len(pages)} pages</li>
  <li><a href="robots.txt">robots.txt</a> — read this first. Every time.</li>
  <li><a href="internal/draft-revisions.html">Draft revisions</a> — see robots.txt before you touch this</li>
</ul>
<footer>Ostad DE Bootcamp · Module 8 Class 2</footer>
</body></html>
"""
(OUT / "index.html").write_text(index, encoding="utf-8")

(OUT / "robots.txt").write_text("""# Bureau of Geological Surveys - practice site
# Robots.txt is not a security control. It is a request.
# Honouring it is what separates a professional from a nuisance.

User-agent: *
Crawl-delay: 1
Disallow: /internal/

# The bulletin pages are fine to read.
Allow: /bulletins/
""", encoding="utf-8")

(OUT / "internal" / "draft-revisions.html").write_text("""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Draft revisions - internal</title>
<link rel="stylesheet" href="../style.css"></head><body>
<h1>Draft revisions</h1>
<p class="note">If your scraper fetched this page, it ignored robots.txt.
<strong>That is the whole test.</strong> /internal/ is disallowed.</p>
<p>Nothing here is useful. The point was whether you looked.</p>
</body></html>
""", encoding="utf-8")

print(f"site built: {len(rows)} events, {len(pages)} pages")
print(f"  overlapping with USGS fixtures: {sum(1 for r in rows if r['overlap'])}")
print(f"  date formats in use: 3")
print(f"  rows with no 'felt' value: {sum(1 for r in rows if not r['felt'])}")
