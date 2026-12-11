// Live solvers. Proofs and bounds are given in report.html#solvers.
// A witness stores the zero-based column assigned to each consecutive row.
'use strict';
const Matching = (() => {
  const maxN = 8; // retain all witnesses for paging within interactive memory limits
  function solve(matrix) {
    const n = matrix.length;
    if (!Number.isInteger(n) || n < 1 || n > maxN ||
        !matrix.every(row => Array.isArray(row) && row.length === n && row.every(x => [-1,0,1].includes(x)))) {
      throw Error('Expected a square red/blue/missing matrix within the explorer size limit.');
    }
    const witnesses = Array.from({length:n+1}, () => []);
    const path = [];
    function visit(i, used, red) {
      if (i === n) {
        witnesses[red].push([...path]);
        return;
      }
      matrix[i].forEach((v,j) => {
        if (v < 0 || used & (1 << j)) return;
        path.push(j);
        visit(i+1,used | (1 << j),red+v);
        path.pop();
      });
    }
    visit(0,0,0);
    const ways = new Uint16Array(2 ** n);
    ways[0] = 1;
    for (let mask=0; mask<ways.length-1; mask++) {
      if (!ways[mask]) continue;
      let size = 0;
      for (let bits=mask; bits; bits &= bits-1) size++;
      for (let col=0; col<n; col++) {
        const colour=matrix[size][col], bit=1 << col;
        if (colour >= 0 && !(mask & bit)) ways[mask|bit] |= ways[mask] << colour;
      }
    }
    const counts = [], holes = [], parityHoles = [];
    for (let k=0; k<=n; k++) {
      const feasible = witnesses[k].length > 0;
      if (feasible !== Boolean(ways.at(-1) & (1 << k))) throw Error('Enumeration and DP disagree.');
      if (feasible) counts.push(k);
    }
    for (let k = counts[0]; k < counts.at(-1); k++) {
      if (counts.includes(k)) continue;
      holes.push(k);
      const endpoints = counts.filter(x => x%2 === k%2);
      if (endpoints[0] < k && k < endpoints.at(-1)) parityHoles.push(k);
    }
    return {witnesses, counts, holes, parityHoles};
  }
  return {solve,maxN};
})();
if (typeof module !== 'undefined') module.exports = Matching;
