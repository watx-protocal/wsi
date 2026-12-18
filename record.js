// The monthly record: what is hashed into sourceHash on-chain, and the canonical country file behind it.
// Pure functions (no network), so anyone can re-run them: node scripts/record.js <path to wsi-v2.json> [pulse.json]
const crypto = require("crypto");
const { ethers } = require("ethers");

const f4 = (x) => (x === null || x === undefined ? "" : Number(x).toFixed(4));

// One row per country, sorted by iso3, 4 fixed decimals (the published precision), empty field = component missing.
// UTF-8, LF line endings, one final LF.
function canonicalCsv(w) {
  const rows = [...w.rows].sort((a, b) => (a.iso3 < b.iso3 ? -1 : a.iso3 > b.iso3 ? 1 : 0));
  const lines = ["iso3,stress,availability,access,population,wsi"];
  for (const r of rows) {
    const c = r.components || {};
    lines.push([r.iso3, f4(c.stress), f4(c.availability), f4(c.access), Math.round(r.population), f4(r.wsi)].join(","));
  }
  return lines.join("\n") + "\n";
}
const sha256 = (s) => crypto.createHash("sha256").update(Buffer.from(s, "utf8")).digest("hex");

// v1 (epoch 202611): summary only. v2 (from 202612): also binds the country file through its SHA-256.
function payload(w, p, hasP, version = 2) {
  const base = { wsi: w.wsi, year: w.year, generated: w.generated_at, pulse: hasP ? p.global_pulse : null, pulseMonth: hasP ? p.month : null };
  return version === 1 ? base : { ...base, schema: 2, rowsSha256: sha256(canonicalCsv(w)) };
}
const sourceHash = (pl) => ethers.keccak256(ethers.toUtf8Bytes(JSON.stringify(pl)));

module.exports = { canonicalCsv, sha256, payload, sourceHash };

if (require.main === module) {
  const fs = require("fs");
  const w = JSON.parse(fs.readFileSync(process.argv[2]));
  const p = process.argv[3] ? JSON.parse(fs.readFileSync(process.argv[3])) : null;
  const csv = canonicalCsv(w);
  for (const v of [1, 2]) { const pl = payload(w, p, !!p, v); console.log(`v${v}`, JSON.stringify(pl), sourceHash(pl)); }
  console.log("rows", w.rows.length, "csv sha256", sha256(csv));
}
