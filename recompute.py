"""Recompute the WATX Water Scarcity Index from World Bank data and compare it with the published result.

    python3 recompute.py [--year 2022] [--compare]
"""
import argparse
import hashlib
import json
import time
import urllib.request
from pathlib import Path

from wsi import worldbank, wsi

PUBLISHED = "https://www.watx.io/data/wsi-v2.json"


def canonical_csv(rows):
    """The fixed-format country file whose SHA-256 goes into the on-chain record (same as record.js)."""
    f4 = lambda x: "" if x is None else f"{x:.4f}"
    lines = ["iso3,stress,availability,access,population,wsi"]
    for r in sorted(rows, key=lambda r: r["iso3"]):
        c = r["components"]
        lines.append(",".join([r["iso3"], f4(c.get("stress")), f4(c.get("availability")), f4(c.get("access")),
                               str(round(r["population"])), f4(r["wsi"])]))
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int, help="data year (default: newest with enough coverage)")
    ap.add_argument("--compare", action="store_true", help="compare with the published WATX result")
    a = ap.parse_args()
    data = worldbank.fetch_all()
    year = a.year or wsi.latest_year(data)
    s = wsi.compute(data, year)
    out = Path("out"); out.mkdir(exist_ok=True)
    csv = canonical_csv(s["rows"])
    (out / "countries.csv").write_text(csv, encoding="utf-8")
    (out / "wsi.json").write_text(json.dumps(s, indent=1), encoding="utf-8")
    print(f"WSI v{wsi.VERSION}, data year {year}: global {s['wsi']:.4f}, {s['countries']} countries, "
          f"coverage {s['coverage']:.1%}")
    print("country file sha256", hashlib.sha256(csv.encode()).hexdigest())
    if a.compare:
        pub = None
        for attempt in range(4):
            try:
                with urllib.request.urlopen(urllib.request.Request(PUBLISHED, headers={"User-Agent": "wsi-recompute"}), timeout=60) as r:
                    pub = json.load(r)
                break
            except Exception:
                if attempt == 3:
                    raise
                time.sleep(10 * (attempt + 1))
        print(f"published: global {pub['wsi']:.4f} for data year {pub['year']}, {pub['countries']} countries")
        mine = {r["iso3"]: r["wsi"] for r in s["rows"]}
        theirs = {r["iso3"]: r["wsi"] for r in pub["rows"]}
        diff = sorted(k for k in set(mine) | set(theirs) if mine.get(k) != theirs.get(k))
        print("countries that differ:", ", ".join(f"{k} {theirs.get(k)} -> {mine.get(k)}" for k in diff) or "none")
        print("published country file sha256", hashlib.sha256(canonical_csv(pub["rows"]).encode()).hexdigest())


if __name__ == "__main__":
    main()
