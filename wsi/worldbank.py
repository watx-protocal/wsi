"""World Bank WDI API client (standard library only), cached per run day."""
import json
import time
import urllib.request
from datetime import date

from pathlib import Path

CACHE = Path(".cache")

API = "https://api.worldbank.org/v2"

INDICATORS = {
    "stress": "ER.H2O.FWST.ZS",    # SDG 6.4.2: freshwater withdrawal as % of available freshwater
    "per_capita": "ER.H2O.INTR.PC",  # renewable internal freshwater resources per capita (m3)
    "safe_water": "SH.H2O.SMDW.ZS",  # SDG 6.1.1: people using safely managed drinking water (% of population)
    "population": "SP.POP.TOTL",
}


def _get(url):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "wsi-recompute"}), timeout=120) as r:
                return json.load(r)
        except Exception:
            if attempt == 3:
                raise
            time.sleep(15 * (attempt + 1))


def _cached(name, url):
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"{date.today():%Y-%m-%d}-{name}.json"
    if f.exists():
        return json.loads(f.read_text())
    data = _get(url)
    f.write_text(json.dumps(data))
    return data


def countries():
    """iso3 -> {name, region}, real countries only (aggregates have region id 'NA')."""
    data = _cached("countries", f"{API}/country?format=json&per_page=400")
    out = {}
    for c in data[1]:
        if c["region"]["id"] != "NA" and c.get("id"):
            out[c["id"]] = {"name": c["name"], "region": c["region"]["value"].strip()}
    return out


def _paged(name, url, per_page=2000):
    """The same query in pages, for when the API refuses one large response (it answers 502 at times)."""
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"{date.today():%Y-%m-%d}-{name}.json"
    if f.exists():
        return json.loads(f.read_text())
    first = _get(f"{url}&per_page={per_page}&page=1")
    rows, pages = list(first[1] or []), int(first[0].get("pages") or 1)
    for page in range(2, pages + 1):
        rows += _get(f"{url}&per_page={per_page}&page={page}")[1] or []
    data = [first[0], rows]
    f.write_text(json.dumps(data))
    return data


def indicator(key, start=2000):
    """Return ({iso3: {year: value}}, meta) for every country and aggregate."""
    code = INDICATORS[key]
    end = date.today().year
    url = f"{API}/country/all/indicator/{code}?format=json&date={start}:{end}"
    try:
        data = _cached(key, url + "&per_page=30000")
    except Exception:
        data = _paged(key, url)
    if not isinstance(data, list) or len(data) < 2 or data[1] is None:
        raise RuntimeError(f"World Bank returned no data for {code}: {str(data)[:200]}")
    meta = data[0]
    series = {}
    name = None
    for row in data[1]:
        name = name or row["indicator"]["value"]
        if row["value"] is None or not row.get("countryiso3code"):
            continue
        series.setdefault(row["countryiso3code"], {})[int(row["date"])] = float(row["value"])
    return series, {"code": code, "name": name, "lastupdated": meta.get("lastupdated"),
                    "url": f"https://data.worldbank.org/indicator/{code}"}


def fetch_all():
    out = {"countries": countries(), "series": {}, "meta": {}}
    for key in INDICATORS:
        out["series"][key], out["meta"][key] = indicator(key)
    return out
