# WATX Water Scarcity Index (WSI): calculation code


DOI (Zenodo archive of each release): [10.5281/zenodo.25518301](https://doi.org/10.5281/zenodo.25518301)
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
(`sourceHash`) of a small JSON payload: the global score, data year, timestamp and monthly pulse, and from the
December 2026 record also the SHA-256 of the country table. https://www.watx.io/data/onchain.json archives each
month's payload next to the hash read back from the chain.

```bash
npm install ethers@6
curl -O https://www.watx.io/data/onchain.json
curl -O https://www.watx.io/data/records/202611-wsi.csv
node record.js --verify onchain.json 202611-wsi.csv
```

For every month it hashes the archived payload and compares it with the on-chain `sourceHash`, and checks the
country file's SHA-256. Compare the hash with the explorer link in onchain.json as well. `recompute.py` prints the
SHA-256 of the country file it rebuilt from the World Bank, so the chain runs from public data to the record.
Nothing on the test network is for sale or has monetary value.

## Files

- `wsi/wsi.py`: the index (components, missing-data rule, weights, global score)
- `wsi/worldbank.py`: World Bank API client, standard library only
- `recompute.py`: fetch, compute, write, compare
- `record.js`: the payload and hash written on-chain
- `WATXRecord.sol`: the data-only record contract on Polygon mainnet (0xF333C88c5f645F07523415E427c67315d027e90e); no token, cannot hold value

## Licence

Code: MIT. Data: World Bank Open Data terms (CC BY 4.0) and the original producers named on each indicator page.
