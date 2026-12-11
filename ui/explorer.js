'use strict';
const archive = JSON.parse(document.getElementById('archive').textContent);
const first = archive.strata.find(r => r.firstViolation);
const byId = id => document.getElementById(id);
const fmt = n => n.toLocaleString('en-US');
const sub = n => String(n).replace(/\d/g, d => '₀₁₂₃₄₅₆₇₈₉'[Number(d)]);
let matrix = [], solution, target = 0, witnessIndex = 0, mode = 'graph';
let currentStratum = first.deleted;
for (let n=2; n<=Matching.maxN; n++) byId('size').add(new Option(n,n));

function make(n, fn) {
  return Array.from({length:n}, (_,i) => Array.from({length:n}, (_,j) => fn(i,j)));
}
function loadPreset(key) {
  const n = Number(byId('size').value) || archive.n;
  if (key === 'threshold') matrix = first.firstViolation.matrix.map(r => r.slice());
  if (key === 'cycle') matrix = make(n,(i,j) => i===j ? 1 : j===(i+1)%n ? 0 : -1);
  if (key === 'complete') matrix = make(n,(i,j) => (i+j)%2);
  if (key === 'chain') matrix = make(n,(i,j) => j <= i ? (i+j)%2 : -1);
  byId('preset').value=key;
  byId('size').value=matrix.length;
  target=0;
  recompute();
}
function recompute() {
  solution=Matching.solve(matrix);
  witnessIndex=0;
  target=Math.min(target,matrix.length);
  render();
}
function chooseTarget(k) {
  target=k; witnessIndex=0;
  render();
  byId('spectrum').querySelector('[aria-pressed="true"]').focus({preventScroll:true});
}
function drawGraph(cols) {
  const n=matrix.length, height=Math.max(235,45*n+30);
  const y=i=>28+i*(height-54)/(n-1);
  let edges='',highlight='';
  for (let i=0;i<n;i++) for (let j=0;j<n;j++) {
    const colour=matrix[i][j];
    if (colour<0) continue;
    const active=cols?.[i]===j;
    const line='<line x1="108" y1="'+y(i)+'" x2="332" y2="'+y(j)+'" class="'+
      (colour?'edge-red':'edge-blue')+(active?' chosen':'')+'" />';
    if (active) highlight+=line; else edges+=line;
  }
  let nodes='';
  for(let i=0;i<n;i++) for(const [x,name,align,dx] of [[108,'u','end',-22],[332,'v','start',22]]) {
    nodes+='<circle cx="'+x+'" cy="'+y(i)+'" r="8.5"/><text x="'+(x+dx)+'" y="'+(y(i)+5)+'" text-anchor="'+align+'">'+name+sub(i+1)+'</text>';
  }
  const desc=cols ? 'Highlighted assignment in row order: '+cols.map(j=>'v'+(j+1)).join(', ') : 'All eligible edges displayed. No witness for selected target.';
  byId('plot').innerHTML='<svg class="network" style="min-height:'+(n>5?n*39:0)+'px" viewBox="0 0 440 '+height+'" role="img" aria-label="'+desc+'"><g class="other">'+edges+'</g>'+highlight+nodes+'</svg>';
}
function drawMatrix() {
  const table=document.createElement('table');table.className='matrix';
  const head=table.createTHead().insertRow();head.append(document.createElement('th'));
  for (let j=0;j<matrix.length;j++) {const th=document.createElement('th');th.textContent='v'+sub(j+1);head.append(th);}
  const body=table.createTBody();
  matrix.forEach((row,i)=>{
    const tr=body.insertRow();const th=document.createElement('th');th.textContent='u'+sub(i+1);tr.append(th);
    row.forEach((v,j)=>{
      const button=document.createElement('button'), names=['missing','blue','red'];
      button.textContent=['·','B','R'][v+1];button.className=names[v+1];button.dataset.cell=i+'-'+j;
      button.setAttribute('aria-label','u'+(i+1)+' v'+(j+1)+', '+names[v+1]+'. Cycle edge state.');
      button.onclick=()=>{
        matrix[i][j]=v===1?-1:v+1;byId('preset').value='custom';recompute();
        byId('plot').querySelector('[data-cell="'+i+'-'+j+'"]').focus({preventScroll:true});
      };
      tr.insertCell().append(button);
    });
  });
  byId('plot').replaceChildren(table);
  const hint=document.createElement('p');hint.className='matrixhint';hint.textContent='Select a cell to cycle missing → blue → red.';byId('plot').append(hint);
}
function render() {
  const n=matrix.length, list=solution.witnesses[target], cols=list[witnessIndex];
  const edges=matrix.flat().filter(v=>v>=0).length;
  byId('graphMode').setAttribute('aria-pressed',mode==='graph');
  byId('matrixMode').setAttribute('aria-pressed',mode==='matrix');
  if(mode==='graph') drawGraph(cols);else drawMatrix();
  byId('graphInfo').textContent=edges+' edges  ·  '+(n*n-edges)+' deleted';
  const spectrum=byId('spectrum');spectrum.replaceChildren();
  const peak=Math.max(1,...solution.witnesses.map(w=>w.length));
  solution.witnesses.forEach((w,k)=>{
    const button=document.createElement('button');button.className='bin';button.setAttribute('aria-pressed',k===target);
    button.setAttribute('aria-label','Select k = '+k+', '+w.length+' matchings');
    button.innerHTML='<b>'+k+'</b><span class="track"><i style="width:'+(100*w.length/peak)+'%"></i></span><span>'+fmt(w.length)+'</span>';
    button.onclick=()=>chooseTarget(k);spectrum.append(button);
  });
  const info=byId('witnessInfo');info.replaceChildren();
  const top=document.createElement('div');top.className='witness-head';
  const status=document.createElement('strong');
  status.textContent=list.length?'Witness '+fmt(witnessIndex+1)+' of '+fmt(list.length):'Target k = '+target+' is infeasible';
  top.append(status);
  if(list.length>1) for(const [delta,symbol,label] of [[-1,'←','Previous witness'],[1,'→','Next witness']]) {
    const btn=document.createElement('button');btn.textContent=symbol;btn.setAttribute('aria-label',label);btn.onclick=()=>{witnessIndex=(witnessIndex+delta+list.length)%list.length;render();byId('witnessInfo').querySelector('[aria-label="'+label+'"]').focus({preventScroll:true});};top.append(btn);
  }
  info.append(top);
  const detail=document.createElement('div');detail.className='witness-detail';
  detail.textContent=cols ? cols.map((j,i)=>'u'+sub(i+1)+'–v'+sub(j+1)).join('   ') :
    solution.counts.length ? 'No perfect matching uses exactly '+target+' red edges.' : 'This graph admits no perfect matching.';
  info.append(detail);
  const bad=solution.parityHoles.length, empty=!solution.counts.length;
  byId('property').textContent=bad?'Parity violation':empty?'No perfect matching':'Parity property holds';
  byId('property').className=bad?'violation':empty?'empty':'holds';
  byId('verdict').textContent=bad?('Missing '+solution.parityHoles.join(', ')+' between feasible counts of the same parity.'):
    empty?'Every target is infeasible. The parity condition holds vacuously.':
    solution.holes.length?'Ordinary gaps at '+solution.holes.join(', ')+'. Each parity class is contiguous in steps of two.':'Every integer between the feasible extremes is attained.';
}
byId('preset').onchange=e=>loadPreset(e.target.value);
byId('size').onchange=e=>{
  const n=Number(e.target.value), key=byId('preset').value;
  if(['complete','cycle','chain'].includes(key)) loadPreset(key);
  else {matrix=make(n,(i,j)=>matrix[i]?.[j]??0);byId('preset').value='custom';recompute();}
};
byId('graphMode').onclick=()=>{mode='graph';render();};
byId('matrixMode').onclick=()=>{mode='matrix';render();};
byId('export').onclick=()=>{
  const doc={matrix,target,feasible:solution.counts,multiplicities:solution.witnesses.map(w=>w.length),
    parityHoles:solution.parityHoles,witnessColumnsZeroBased:solution.witnesses[target][witnessIndex]??null};
  const url=URL.createObjectURL(new Blob([JSON.stringify(doc,null,2)],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download='matching-instance.json';a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
};
function showStratum(deleted) {
  currentStratum=deleted;
  const r=archive.strata[deleted], max=Math.max(...archive.strata.map(s=>s.violationGraphs));
  const bars=byId('bars');bars.replaceChildren();
  for(const stratum of archive.strata) {
    const btn=document.createElement('button');btn.setAttribute('aria-pressed',stratum.deleted===deleted);
    btn.setAttribute('aria-label',stratum.deleted+' deleted edges, '+stratum.violationGraphs+' violations');
    btn.innerHTML='<span class="stem"><i style="height:'+100*stratum.violationGraphs/max+'%"></i></span><span>'+stratum.deleted+'</span>';
    btn.onclick=()=>{showStratum(stratum.deleted);bars.children[stratum.deleted].focus({preventScroll:true});};bars.append(btn);
  }
  byId('stratum').innerHTML='<div class="smallcaps">Stratum · '+deleted+' deleted</div><strong>'+fmt(r.violationGraphs)+'</strong><p>violating colourings among '+fmt(r.instances)+' labelled instances</p><small>'+fmt(r.matchable)+' admit a perfect matching.</small>';
}
byId('size').value=archive.n;loadPreset('threshold');showStratum(currentStratum);
