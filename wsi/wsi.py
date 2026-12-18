"""Water Scarcity Index v2: per country and population-weighted global, from World Bank WDI data.

Method (version 2.0):
  stress       s = clamp(withdrawal as % of available freshwater / 100, 0, 1)        SDG 6.4.2
  availability r = clamp(ln(1700 / m3 per person) / ln(1700 / 500), 0, 1)             Falkenmark thresholds
  access gap   a = clamp(1 - % using safely managed drinking water / 100, 0, 1)      SDG 6.1.1
  country WSI = (0.4 s + 0.3 r + 0.3 a) / (sum of weights present); needs s or r plus one more input
  global WSI  = population-weighted mean of country WSI
For a reference year Y each input uses the latest value from Y-MAX_AGE..Y, and its year is reported.
"""
import math

VERSION = "2.0"
WEIGHTS = {"stress": 0.4, "availability": 0.3, "access": 0.3}
MAX_AGE = 5
HIGH_STRESS = 75.0   # % withdrawal of available freshwater: SDG 6.4.2 "high" stress and above

METHOD = {
    "version": VERSION,
    "weights": WEIGHTS,
    "components": {
        "stress": "Freshwater withdrawal as % of available freshwater resources (SDG 6.4.2), /100, capped at 1",
        "availability": "Renewable internal freshwater per person: 0 at 1,700 m3 or more, 1 at 500 m3 or less, log scale in between",
        "access": "Share of people NOT using safely managed drinking water services (SDG 6.1.1)",
    },
    "global": "Population-weighted mean of country values",
    "max_input_age_years": MAX_AGE,
    "notes": [
        "Availability counts internal resources only, so countries that depend on rivers from upstream (e.g. Egypt) score higher than their real supply implies.",
        "The inputs are published yearly or less often; the index is recomputed monthly but changes only when the sources publish new data.",
    ],
}


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def latest(series, year):
    """(value, year) of the newest observation within MAX_AGE years up to `year`."""
    for y in range(year, year - MAX_AGE - 1, -1):
        if y in series:
            return series[y], y
    return None, None


def components(raw):
    """raw: {'stress': %, 'per_capita': m3, 'safe_water': %} (any may be None) -> normalised components."""
    out = {}
    if raw.get("stress") is not None:
        out["stress"] = clamp(raw["stress"] / 100.0)
    if raw.get("per_capita") is not None and raw["per_capita"] > 0:
        out["availability"] = clamp(math.log(1700.0 / raw["per_capita"]) / math.log(1700.0 / 500.0))
    if raw.get("safe_water") is not None:
        out["access"] = clamp(1.0 - raw["safe_water"] / 100.0)
    return out


def country_wsi(comp):
    if len(comp) < 2 or not ({"stress", "availability"} & comp.keys()):
        return None
    w = sum(WEIGHTS[k] for k in comp)
    return sum(WEIGHTS[k] * v for k, v in comp.items()) / w


def compute(data, year):
    """Country rows and a global summary for reference year `year`."""
    s = data["series"]
    rows = []
    for iso, info in data["countries"].items():
        raw, years = {}, {}
        for key in ("stress", "per_capita", "safe_water"):
            v, y = latest(s[key].get(iso, {}), year)
            raw[key], years[key] = v, y
        pop, _ = latest(s["population"].get(iso, {}), year)
        comp = components(raw)
        w = country_wsi(comp)
        if w is None or not pop:
            continue
        rows.append({"iso3": iso, "name": info["name"], "region": info["region"], "wsi": round(w, 4),
                     "components": {k: round(v, 4) for k, v in comp.items()},
                     "inputs": {k: (round(raw[k], 2) if raw[k] is not None else None) for k in raw},
                     "input_years": years, "population": int(pop)})
    world_pop, _ = latest(s["population"].get("WLD", {}), year)
    covered = sum(r["population"] for r in rows)
    if not rows or not world_pop:
        return None
    g = sum(r["wsi"] * r["population"] for r in rows) / covered
    high = sum(r["population"] for r in rows if (r["inputs"]["stress"] or 0) >= HIGH_STRESS)
    no_safe = sum(r["population"] * (1 - r["inputs"]["safe_water"] / 100.0)
                  for r in rows if r["inputs"]["safe_water"] is not None)
    comp_g = {}
    for k in WEIGHTS:
        have = [r for r in rows if k in r["components"]]
        p = sum(r["population"] for r in have)
        if p:
            comp_g[k] = round(sum(r["components"][k] * r["population"] for r in have) / p, 4)
    return {
        "year": year, "wsi": round(g, 4), "countries": len(rows),
        "population_covered": covered, "coverage": round(covered / world_pop, 4),
        "people_high_stress": int(high), "people_without_safe_water": int(no_safe),
        "share_people_wsi_04": round(sum(r["population"] for r in rows if r["wsi"] >= 0.4) / covered, 4),
        "components": comp_g,
        "rows": sorted(rows, key=lambda r: -r["wsi"]),
    }


def history(data, first=2000, last=None, min_coverage=0.8):
    """Global WSI per data year; years where the index covers less than 80% of people are left out."""
    last = last or max(max(v) for v in data["series"]["stress"].values() if v)
    out = []
    for y in range(first, last + 1):
        r = compute(data, y)
        if r and r["coverage"] >= min_coverage:
            out.append({k: r[k] for k in ("year", "wsi", "countries", "coverage", "people_high_stress",
                                          "people_without_safe_water", "components")})
    return out


def latest_year(data):
    """Newest year in which the stress input (the slowest source) has at least 60 countries."""
    counts = {}
    for series in data["series"]["stress"].values():
        for y in series:
            counts[y] = counts.get(y, 0) + 1
    good = [y for y, n in counts.items() if n >= 60]
    return max(good) if good else max(counts)
