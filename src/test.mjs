// Known answers belong here, separate from all result-producing solvers.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import Matching from '../ui/solver.js';
const load = name => JSON.parse(readFileSync(new URL('../results/'+name+'.json',import.meta.url)));
const census=load('census'), audit=load('validation');
const first=census.strata.find(r=>r.violationGraphs);
assert.equal(census.total,3**16);
assert.equal(census.strata[0].ordinaryGapGraphs,290); // supplied baseline, independently reproduced
assert.equal(census.strata[0].violationGraphs,0);
assert.equal(first.deleted,4);
assert.equal(census.strata[8].violationGraphs,24*6); // report's cycle-count proof
const parityHoles = (counts,n) => Array.from({length:n+1},(_,k)=>k).filter(k =>
  !counts.includes(k) && counts.some(a=>a<k && (k-a)%2===0) && counts.some(b=>b>k && (b-k)%2===0));
// Recompute graph and target error counts from the stored spectrum frequencies.
// This uses the pair quantifier directly rather than the census endpoint routine.
for (const row of census.strata) {
  let ordinaryGraphs=0, parityGraphs=0, ordinaryTargets=0, parityTargets=0;
  for (const [mask, frequency] of Object.entries(row.spectra)) {
    const domain=Array.from({length:census.n+1},(_,k)=>k);
    const counts=domain.filter(k=>Number(mask) & (1<<k));
    const ordinary=domain.filter(k=>!counts.includes(k) && counts.some(a=>a<k) && counts.some(b=>b>k));
    const parity=parityHoles(counts,census.n);
    ordinaryGraphs+=frequency*Number(ordinary.length>0);
    parityGraphs+=frequency*Number(parity.length>0);
    ordinaryTargets+=frequency*ordinary.length;
    parityTargets+=frequency*parity.length;
  }
  assert.deepEqual([ordinaryGraphs,parityGraphs,ordinaryTargets,parityTargets],
    [row.ordinaryGapGraphs,row.violationGraphs,row.minMaxFalseTargets,row.parityFalseTargets]);
}
for(const item of audit.cases){
  const result=Matching.solve(item.matrix), n=item.matrix.length;
  assert.deepEqual(result.counts,item.feasible,item.name);
  assert.deepEqual(result.parityHoles,parityHoles(item.feasible,n),item.name);
  for(const [k,bucket] of result.witnesses.entries()){
    for(const cols of bucket){
      assert.equal(new Set(cols).size,n);
      const edges=cols.map((j,i)=>item.matrix[i][j]);
      assert(edges.every(x=>x>=0));assert.equal(edges.reduce((s,x)=>s+x,0),k);
    }
  }
}
// Direct oracle through a different interface: 3! permutations generated lexicographically.
const n=3;
const permutations=Array.from({length:n**n},(_,index)=>Array.from({length:n},(_,i)=>Math.floor(index/n**i)%n))
  .filter(p=>new Set(p).size===n);
for(let code=0;code<3**(n*n);code++){
  const graph=Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>Math.floor(code/3**(n*i+j))%3-1));
  const hist=Array(n+1).fill(0);
  for(const perm of permutations){
    const cols=perm.map((j,i)=>graph[i][j]);
    if(!cols.includes(-1))hist[cols.reduce((s,x)=>s+x,0)]++;
  }
  const result=Matching.solve(graph);
  assert.deepEqual(result.witnesses.map(b=>b.length),hist);
}
for(const matrix of [[],[[2]],[[true]],[[0,1]],Array(9).fill(Array(9).fill(0))])assert.throws(()=>Matching.solve(matrix));
const checker=Matching.solve([[1,0],[0,1]]);
assert.deepEqual(checker.counts,[0,2]);assert.deepEqual(checker.parityHoles,[]);
const cycle4=Array.from({length:4},(_,i)=>Array.from({length:4},(_,j)=>i===j?1:j===(i+1)%4?0:-1));
assert.deepEqual(Matching.solve(cycle4).parityHoles,[2]);
assert.deepEqual(Matching.solve([[-1,-1],[-1,-1]]).counts,[]);
console.log('Passed live-solver checks for '+audit.graphs+' validation cases and '+3**(n*n)+' three-by-three matrices.');
