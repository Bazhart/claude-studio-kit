#!/usr/bin/env python3
"""Geocode a places JSON via OpenStreetMap Nominatim (free, no key, ~1 req/sec).

Reads a JSON array of records that each have an "address" (or "a") field, adds
"lat"/"lon" in place, and writes back. Records already having lat/lon (or marked
"ap": true with manual coords) are left untouched.

Usage:
  python3 geocode.py out/trips-places.json --city "Paris" --country "France"
"""
import json, sys, time, argparse, urllib.parse, urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("path")
ap.add_argument("--city", default="")
ap.add_argument("--country", default="")
ap.add_argument("--sleep", type=float, default=1.1)
args = ap.parse_args()

def geocode(q):
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode({"q": q, "format": "json", "limit": 1})
    req = urllib.request.Request(url, headers={"User-Agent": "instagram-to-map/1.0 (personal use)"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            d = json.load(r)
            if d:
                return float(d[0]["lat"]), float(d[0]["lon"])
    except Exception as e:
        print("  geo err:", e)
    return None, None

data = json.load(open(args.path))
ok = miss = skip = 0
for v in data:
    if v.get("lat") is not None:
        skip += 1
        continue
    addr = v.get("address") or v.get("a") or ""
    if not addr:
        miss += 1
        continue
    suffix = ", ".join(x for x in [args.city, args.country] if x)
    q = f"{addr}, {suffix}" if suffix else addr
    lat, lon = geocode(q)
    if lat is None and args.city:  # retry without street number / looser
        lat, lon = geocode(f"{addr}, {args.city}")
    v["lat"], v["lon"] = lat, lon
    print(f"{'OK ' if lat else 'MISS'} {v.get('name') or addr} -> {lat},{lon}")
    ok += 1 if lat else 0
    miss += 0 if lat else 1
    time.sleep(args.sleep)

json.dump(data, open(args.path, "w"), ensure_ascii=False, indent=1)
print(f"\nGeocoded {ok}, missed {miss}, already-set {skip}, total {len(data)}.")
if miss:
    print("For misses, set lat/lon by hand and add \"ap\": true with an \"apnote\" so they render as approximate (dashed) pins.")
