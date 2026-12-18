# WATX Water Scarcity Index (WSI): calculation code

This is the code that computes the WATX Water Scarcity Index v2.0 from public World Bank / UN data.
It is the same calculation the WATX site runs every month. Method paper: https://www.watx.io/method

## Recompute the index yourself

Python 3.9 or newer, standard library only:

```bash
python3 recompute.py --compare
```

This downloads the four World Bank series, finds the newest data year with enough coverage, computes every
country's score and the population-weighted global score, writes `out/countries.csv` and `out/wsi.json`, and
compares your result with the published one at https://www.watx.io/data/wsi-v2.json.

Results can differ slightly when the World Bank has revised a series since the published run; the comparison
lists every country whose score differs.

## Check the on-chain record

Each month's global reading is written to a public test network (Polygon Amoy). The record stores a fingerprint
(`sourceHash`) of the published summary, and from the December 2026 record also of the country table.

```bash
npm install ethers@6
node record.js wsi-v2.json pulse.json
```

with the two files downloaded from https://www.watx.io/data/. It prints the payload and its keccak-256 hash for
both record formats and the SHA-256 of the canonical country file; compare them with `sourceHash` in
https://www.watx.io/data/onchain.json or on the explorer. Nothing on the test network is for sale or has
monetary value.

## Files

- `wsi/wsi.py`: the index (components, missing-data rule, weights, global score)
- `wsi/worldbank.py`: World Bank API client, standard library only
- `recompute.py`: fetch, compute, write, compare
- `record.js`: the payload and hash written on-chain

## Licence

Code: MIT. Data: World Bank Open Data terms (CC BY 4.0) and the original producers named on each indicator page.
