// Timetable search shared by the page and tests/beijing.test.mjs
export function load(D){const days=D.trains.map(tr=>{const n=tr.length/2;let c=0;for(let i=0;i<n;i++)c+=(D.profiles[tr[2*i]].length-1)/2-1;
  const C={n:c,dep:new Uint16Array(c),arr:new Uint16Array(c),u:new Uint16Array(c),v:new Uint16Array(c),trip:new Uint16Array(c),ld:new Uint8Array(c),trips:n},rows=[];
  for(let i=0;i<n;i++){const p=D.profiles[tr[2*i]],s=tr[2*i+1];for(let j=1;j+3<p.length;j+=2)rows.push([s+p[j+1],s+p[j+3],p[j],p[j+2],i,p[0]])}
  rows.sort((a,b)=>a[0]-b[0]||a[1]-b[1]);rows.forEach((r,i)=>{C.dep[i]=r[0];C.arr[i]=r[1];C.u[i]=r[2];C.v[i]=r[3];C.trip[i]=r[4];C.ld[i]=r[5]});return C});
 const X=D.stations.map((_,i)=>{const m=new Map,t=D.transfers[i]||[];for(let k=0;k<t.length;k+=3)m.set(t[k]*64+t[k+1],t[k+2]);return m});return{days,X,line:D.ld.map(v=>v[0])}}
// Earliest arrival from station a (on the platform at minute t0) to b. Returns legs [{ld,from,to,dep,arr,stops:[[station,minute],...]}] or null
export function route({days,X,line},day,a,b,t0){const C=days[day],lab=new Map,on=new Int32Array(C.trips).fill(-1),at=new Map;at.set(a,[]);let end=Infinity;
 let lo=0,hi=C.n;while(lo<hi){const m=(lo+hi)>>1;C.dep[m]<t0?lo=m+1:hi=m}
 const from=new Map;// trip -> label it was boarded from
 for(let i=lo;i<C.n;i++){const dep=C.dep[i];if(dep>=end)break;const k=C.trip[i],u=C.u[i],l=C.ld[i];
  if(on[k]<0){let best=null;if(u===a)best={t:t0};else for(const q of at.get(u)||[]){const x=q.ld===l||line[q.ld]===line[l]?0:X[u].get(q.ld*64+l)??Infinity;if(q.t+x<=dep&&(!best||q.t+x<best.t))best={t:q.t+x,q}}
   if(!best)continue;on[k]=i;from.set(k,best.q||null)}
  const v=C.v[i],t=C.arr[i],key=v*64+l,o=lab.get(key);if(!o||t<o.t){const q={st:v,ld:l,t,trip:k,board:on[k],last:i,from:from.get(k)};lab.set(key,q);const w=at.get(v)||[];const j=w.findIndex(z=>z.ld===l);j<0?w.push(q):w[j]=q;at.set(v,w);if(v===b&&t<end)end=t}}
 if(a===b||end===Infinity)return null;let q=at.get(b).reduce((x,y)=>y.t<x.t?y:x);const legs=[];
 for(;q;q=q.from){const stops=[[C.u[q.board],C.dep[q.board]]];for(let i=q.board;i<=q.last;i++)if(C.trip[i]===q.trip)stops.push([C.v[i],C.arr[i]]);legs.unshift({ld:q.ld,from:C.u[q.board],to:q.st,dep:C.dep[q.board],arr:q.t,stops})}
 // Going past the start of a loop line is one ride, not a change
 for(let i=legs.length-1;i>0;i--)if(legs[i].ld===legs[i-1].ld&&legs[i].dep-legs[i-1].arr<=2){const y=legs.splice(i,1)[0],x=legs[i-1];x.stops.push(...y.stops.slice(1));x.to=y.to;x.arr=y.arr}
 return legs}
