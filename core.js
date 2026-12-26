// Timetable search shared by the page and tests/route.test.mjs
export function load(D){const days=D.trains.map(tr=>{const n=tr.length/2;let c=0;for(let i=0;i<n;i++)c+=(D.profiles[tr[2*i]].length-1)/2-1;
  const C={n:c,dep:new Uint16Array(c),arr:new Uint16Array(c),u:new Uint16Array(c),v:new Uint16Array(c),trip:new Uint16Array(c),ld:new Uint8Array(c),trips:n},rows=[];
  for(let i=0;i<n;i++){const p=D.profiles[tr[2*i]],s=tr[2*i+1];for(let j=1;j+3<p.length;j+=2)rows.push([s+p[j+1],s+p[j+3],p[j],p[j+2],i,p[0]])}
  rows.sort((a,b)=>a[0]-b[0]||a[1]-b[1]);rows.forEach((r,i)=>{C.dep[i]=r[0];C.arr[i]=r[1];C.u[i]=r[2];C.v[i]=r[3];C.trip[i]=r[4];C.ld[i]=r[5]});return C});
 const X=D.stations.map((_,i)=>{const m=new Map,t=D.transfers[i]||[];for(let k=0;k<t.length;k+=3)m.set(t[k]*64+t[k+1],t[k+2]);return m});return{days,X,line:D.ld.map(v=>v[0])}}
// Best trip from station a (on the platform at minute t0) to b: earliest arrival, counting each change as CHANGE extra minutes.
// Returns legs [{ld,from,to,dep,arr,stops:[[station,minute],...]}] or null
export const CHANGE=5,RIDES=5;
export function route({days,X,line},day,a,b,t0){if(a===b)return null;const C=days[day],K=RIDES,on=new Int32Array(C.trips*K).fill(-1),from=new Map,at=Array.from({length:K},()=>new Map);let end=null,score=Infinity;
 let lo=0,hi=C.n;while(lo<hi){const m=(lo+hi)>>1;C.dep[m]<t0?lo=m+1:hi=m}
 for(let i=lo;i<C.n;i++){const dep=C.dep[i];if(dep>=score)break;const k=C.trip[i],u=C.u[i],v=C.v[i],l=C.ld[i],t=C.arr[i];
  for(let r=0;r<K;r++){const c=k*K+r;// r changes made so far
   if(on[c]<0){let ok=r===0&&u===a,best=null,bt=Infinity;
    if(!ok){for(const q of at[r].get(u)||[])if(line[q.ld]===line[l]&&q.t<=dep&&q.t<bt){best=q;bt=q.t}
     if(r)for(const q of at[r-1].get(u)||[]){const x=line[q.ld]===line[l]?Infinity:X[u].get(q.ld*64+l)??Infinity;if(q.t+x<=dep&&q.t+x<bt){best=q;bt=q.t+x}}}
    if(!ok&&!best)continue;on[c]=i;from.set(c,best)}
   const w=at[r].get(v)||[],j=w.findIndex(z=>z.ld===l);if(j>=0&&w[j].t<=t)continue;
   const q={st:v,ld:l,t,trip:k,board:on[c],last:i,from:from.get(c)};j<0?w.push(q):w[j]=q;at[r].set(v,w);if(v===b&&t+CHANGE*r<score){score=t+CHANGE*r;end=q}}}
 const legs=[];for(let q=end;q;q=q.from){const stops=[[C.u[q.board],C.dep[q.board]]];for(let i=q.board;i<=q.last;i++)if(C.trip[i]===q.trip)stops.push([C.v[i],C.arr[i]]);legs.unshift({ld:q.ld,from:C.u[q.board],to:q.st,dep:C.dep[q.board],arr:q.t,stops})}
 // Going past the start of a loop line is one ride, not a change
 for(let i=legs.length-1;i>0;i--)if(legs[i].ld===legs[i-1].ld&&legs[i].dep-legs[i-1].arr<=2){const y=legs.splice(i,1)[0],x=legs[i-1];x.stops.push(...y.stops.slice(1));x.to=y.to;x.arr=y.arr}
 return end?legs:null}
