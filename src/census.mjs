// Finite exhaustive experiment for the coloured-graph property in Definition 5.
// https://arxiv.org/html/2401.03924v1#S4
// Run: node src/census.mjs 4 > results/census.json
import assert from 'node:assert/strict';

const n = Number(process.argv[2] ?? 4);
if (!Number.isInteger(n) || n < 1 || n > 4) {
  throw Error('Use 1 through 4 vertices per side. Storage grows as 3^(n²).');
}
const cells = n * n;
const supportLimit = 2 ** cells;
const ternaryCount = 3 ** cells;
const pop = new Uint8Array(supportLimit);
const ternaryWeight = new Uint32Array(supportLimit);
for (let mask = 1; mask < supportLimit; mask++) {
  const lowBit = mask & -mask;
  const index = 31 - Math.clz32(lowBit);
  pop[mask] = pop[mask - lowBit] + 1;
  ternaryWeight[mask] = ternaryWeight[mask - lowBit] + 3 ** index;
}

// Enumerate bijections once. When the support changes, filter their edge masks.
const permutations = [];
function extend(row, columns, edges) {
  if (row === n) {
    permutations.push(edges);
    return;
  }
  for (let j = 0; j < n; j++) {
    if (!(columns & (1 << j))) {
      extend(row + 1, columns | (1 << j), edges | (1 << (row * n + j)));
    }
  }
}
extend(0, 0, 0);

function diagnose(spectrum) {
  const counts = Array.from({length: n+1}, (_, k) => k).filter(k => spectrum & 2 ** k);
  const missing = [];
  const parityMissing = [];
  for (let k = counts[0]; k < counts.at(-1); k++) {
    if (counts.includes(k)) continue;
    missing.push(k);
    const same = counts.filter(x => x % 2 === k % 2);
    if (same[0] < k && k < same.at(-1)) parityMissing.push(k);
  }
  return {counts, missing, parityMissing};
}
const diagnoses = Array.from({length: 2 ** (n+1)}, (_, s) => diagnose(s));
const strata = Array.from({length: cells+1}, (_, deleted) => ({
  deleted, instances: 0, matchable: 0, matchingIncidences: 0, ordinaryGapGraphs: 0,
  violationGraphs: 0, minMaxFalseTargets: 0, parityFalseTargets: 0,
  spectra: {}, firstViolation: null
}));
const oracle = new Uint8Array(ternaryCount).fill(255);
for (let support = 0; support < supportLimit; support++) {
  const survivors = permutations.filter(m => (support & m) === m);
  const row = strata[cells - pop[support]];
  let red = support;
  while (true) {
    // Ternary digits: 0 missing, 1 blue, 2 red.
    const key = ternaryWeight[support] + ternaryWeight[red];
    let spectrum = 0;
    for (const m of survivors) spectrum |= 1 << pop[m & red];
    oracle[key] = spectrum;
    row.spectra[spectrum] = (row.spectra[spectrum] ?? 0) + 1;
    row.instances++;
    row.matchable += Number(spectrum !== 0);
    row.matchingIncidences += survivors.length;
    const diag = diagnoses[spectrum];
    row.ordinaryGapGraphs += Number(diag.missing.length > 0);
    row.minMaxFalseTargets += diag.missing.length;
    row.parityFalseTargets += diag.parityMissing.length;
    if (diag.parityMissing.length) {
      row.violationGraphs++;
      if (!row.firstViolation) {
        const matrix = Array.from({length:n}, (_, i) => Array.from({length:n}, (_,j) => {
          const edge = 1 << (i*n+j);
          return !(support & edge) ? -1 : Number(!!(red & edge));
        }));
        row.firstViolation = {matrix, ...diag};
      }
    }
    if (red === 0) break;
    red = (red - 1) & support;
  }
}

// Independent row-prefix DP. Traverse all ternary row vectors, reusing only
// the DP for their common prefix. Record reachable counts as bits in each cell.
const rowBase = 3 ** n;
const patterns = Array.from({length:rowBase}, (_, code) =>
  Array.from({length:n}, (_, j) => Math.floor(code / 3 ** j) % 3));
const columnLimit = 2 ** n;
const layers = Array.from({length:n+1}, () => new Uint8Array(columnLimit));
layers[0][0] = 1; // only count zero is reachable
const masksAtSize = Array.from({length:n+1}, (_, size) =>
  Array.from({length:columnLimit}, (_, m) => m).filter(m => pop[m] === size));
let checked = 0;
function verify(prefixLength, key) {
  const previous = layers[prefixLength], next = layers[prefixLength+1];
  const position = rowBase ** prefixLength;
  for (const [code, pattern] of patterns.entries()) {
    for (const mask of masksAtSize[prefixLength+1]) {
      let possible = 0;
      for (let j = 0; j < n; j++) {
        const bit = 1 << j;
        if ((mask & bit) && pattern[j] > 0) {
          possible |= previous[mask ^ bit] << (pattern[j] - 1);
        }
      }
      next[mask] = possible;
    }
    const nextKey = key + position * code;
    if (prefixLength + 1 < n) verify(prefixLength+1, nextKey);
    else {
      if (oracle[nextKey] !== next[columnLimit-1]) throw Error('Spectrum disagreement at '+nextKey);
      checked++;
    }
  }
}
verify(0, 0);
assert.equal(checked, ternaryCount);
function choose(a,b) {
  if (b > a) return 0;
  let value = 1;
  for (let i = 1; i <= b; i++) value = value * (a-i+1) / i;
  return value;
}
for (const row of strata) {
  const colours = 2 ** (cells - row.deleted);
  assert.equal(row.instances, choose(cells,row.deleted)*colours);
  assert.equal(row.matchingIncidences, permutations.length*choose(cells-n,row.deleted)*colours);
}
console.log(JSON.stringify({n, total:ternaryCount, independentDPChecks:checked,
  matchingsPerCompleteGraph:permutations.length, strata}, null, 2));
