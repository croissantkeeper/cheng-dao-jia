// for i in 0 1 2 3; do python3 tests/route_check.py $i 4 & done; wait; node tests/route.test.mjs
import{readFileSync as r}from'fs';import assert from'assert';import{load,route}from'../core.js';
const D=JSON.parse(r('subway.json')),N=load(D);let n=0,no=0,bad=0,t=0;
for(let p=0;p<4;p++)for(const[day,a,t0,R]of JSON.parse(r(`tests/out/check${p}.json`)))R.forEach((w,b)=>{if(w===-2)return;const s=performance.now(),q=route(N,day,a,b,t0);t+=performance.now()-s;n++;
 const got=q?q.at(-1).arr:-1;if(got!==w){if(bad++<5)console.log(D.stations[a][0],D.stations[b][0],day,t0,got,w)}if(!q){no++;return}
 q.forEach((l,i)=>{assert(l.stops[0][0]===l.from&&l.stops.at(-1)[0]===l.to);assert(l.dep>=(i?q[i-1].arr:t0));if(i)assert(q[i-1].to===l.from)})});
assert.equal(bad,0);console.log(`${n} trips match the second search (${no} with no train left), ${(t/n).toFixed(1)} ms each`);
