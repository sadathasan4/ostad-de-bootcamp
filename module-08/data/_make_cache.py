"""Build the offline fallback: USGS-shaped pages, saved as JSON.

These are SYNTHETIC. The schema is the real one -- field names, types,
epoch-millisecond timestamps, [lon, lat, depth] coordinates -- but the
events are generated, not recorded, because the machine that built this
could not reach earthquake.usgs.gov.

They exist so the lab still runs when the network does not.
"""
import json, random
from datetime import datetime, timezone, timedelta
from pathlib import Path

random.seed(20261229)
OUT = Path(__file__).parent / "cached_pages"
OUT.mkdir(exist_ok=True)

PLACES = [
    ("south of the Fiji Islands", -21.0, 178.5), ("near the coast of Honshu, Japan", 38.3, 142.1),
    ("Vanuatu", -16.4, 168.1), ("off the coast of Chiapas, Mexico", 15.2, -93.8),
    ("Kermadec Islands region", -30.5, -177.9), ("southern Alaska", 60.1, -152.4),
    ("Banda Sea", -6.3, 129.9), ("Hindu Kush region, Afghanistan", 36.5, 70.8),
    ("central Peru", -12.8, -75.2), ("Mindanao, Philippines", 7.1, 125.6),
    ("Izu Islands, Japan region", 31.8, 140.2), ("Myanmar-India border region", 24.3, 94.6),
]
MAGTYPE = ["mb", "mww", "mwr", "ml", "mb"]
NET = ["us", "us", "us", "ak", "nc"]

START = datetime(2026, 11, 1, tzinfo=timezone.utc)
DAYS, PER_DAY, PAGE = 7, 26, 50

feats, n = [], 0
for d in range(DAYS):
    for _ in range(PER_DAY):
        place, blat, blon = random.choice(PLACES)
        t = START + timedelta(days=d, seconds=random.randint(0, 86399))
        n += 1
        eid = f"us7000{n:04d}"
        mag = round(random.uniform(4.5, 7.2), 1)
        # one event per day has no magnitude: detected, not sized
        if _ == 3:
            mag = None
        felt = random.randint(1, 900) if random.random() < 0.22 else None
        depth = round(random.uniform(5, 610), 2)
        feats.append({
            "type": "Feature",
            "properties": {
                "mag": mag,
                "place": f"{random.randint(5, 290)} km {random.choice('NSEW')} of {place}",
                "time": int(t.timestamp() * 1000),          # epoch MILLISECONDS
                "updated": int(t.timestamp() * 1000) + 600000,
                "tz": None,
                "url": f"https://earthquake.usgs.gov/earthquakes/eventpage/{eid}",
                "detail": f"https://earthquake.usgs.gov/fdsnws/event/1/query?eventid={eid}&format=geojson",
                "felt": felt, "cdi": None, "mmi": None, "alert": None,
                "status": random.choice(["reviewed", "reviewed", "automatic"]),
                "tsunami": 1 if (mag or 0) >= 7.0 else 0,
                "sig": int((mag or 4.5) ** 2 * 23),
                "net": random.choice(NET), "code": eid[2:], "ids": f",{eid},",
                "sources": ",us,", "types": ",origin,phase-data,",
                "nst": random.randint(20, 180), "dmin": round(random.uniform(0.3, 9.9), 3),
                "rms": round(random.uniform(0.4, 1.3), 2), "gap": random.randint(20, 180),
                "magType": random.choice(MAGTYPE), "type": "earthquake",
                "title": f"M {mag if mag is not None else '?'} - {place}",
            },
            # coordinates are [LONGITUDE, LATITUDE, DEPTH] -- lon first
            "geometry": {"type": "Point", "coordinates": [
                round(max(-180.0, min(180.0, blon + random.uniform(-2.5, 2.5))), 4),
                round(max(-90.0, min(90.0, blat + random.uniform(-2.5, 2.5))), 4),
                depth]},
            "id": eid,
        })

feats.sort(key=lambda f: f["properties"]["time"])

# One event repeated across a page boundary, which is what really
# happens when an event is revised while you are paging through.
boundary = PAGE - 1
feats.insert(PAGE, json.loads(json.dumps(feats[boundary])))

total = len(feats)
pages = [feats[i:i + PAGE] for i in range(0, total, PAGE)]
for i, chunk in enumerate(pages, 1):
    body = {
        "type": "FeatureCollection",
        "metadata": {
            "generated": int(datetime.now(timezone.utc).timestamp() * 1000),
            "url": "https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&...",
            "title": "USGS Earthquakes (SYNTHETIC OFFLINE FIXTURE)",
            "status": 200, "api": "1.14.1", "count": len(chunk),
        },
        "features": chunk,
        "bbox": [-180.0, -60.0, 0.0, 180.0, 70.0, 700.0],
    }
    (OUT / f"page_{i:02d}.json").write_text(json.dumps(body, indent=1), encoding="utf-8")

(OUT / "_count.json").write_text(json.dumps({"count": total}), encoding="utf-8")
print(f"{total} features across {len(pages)} pages of {PAGE}")
print(f"  unique ids : {len({f['id'] for f in feats})}")
print(f"  null mags  : {sum(1 for f in feats if f['properties']['mag'] is None)}")
print(f"  duplicated : {total - len({f['id'] for f in feats})}")
