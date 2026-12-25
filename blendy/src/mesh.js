// Çokgen ağ: {v:[[x,y,z]], f:[[köşe indeksleri]]}
const T=Math.PI*2;
export const lerp=(a,b,t)=>a.map((x,i)=>x+(b[i]-x)*t);
export const avg=l=>[0,1,2].map(k=>l.reduce((s,p)=>s+p[k],0)/l.length);
function lathe(prof,n){ // prof: aşağıdan yukarıya [yarıçap,y]
  const v=[],f=[],rows=prof.map(([r,y])=>{if(r<1e-6){v.push([0,y,0]);return[v.length-1]}
    const o=[];for(let i=0;i<n;i++){const a=i/n*T;v.push([Math.cos(a)*r,y,-Math.sin(a)*r]);o.push(v.length-1)}return o});
  for(let j=0;j<rows.length-1;j++)for(let i=0;i<n;i++){const A=rows[j],B=rows[j+1],k=(i+1)%n;
    if(A.length==1)f.push([A[0],B[k],B[i]]);else if(B.length==1)f.push([A[i],A[k],B[0]]);else f.push([A[i],A[k],B[k],B[i]])}
  if(rows[0].length>1)f.push([...rows[0]].reverse());const L=rows.at(-1);if(L.length>1)f.push([...L]);return{v,f}}
export const prims={
  'Küp':()=>({v:[[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1],[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1]],f:[[0,1,2,3],[5,4,7,6],[1,5,6,2],[4,0,3,7],[3,2,6,7],[4,5,1,0]]}),
  'Düzlem':()=>({v:[[-1,0,1],[1,0,1],[1,0,-1],[-1,0,-1]],f:[[0,1,2,3]]}),
  'Izgara':()=>{const v=[],f=[],n=10;for(let j=0;j<=n;j++)for(let i=0;i<=n;i++)v.push([i/n*2-1,0,1-j/n*2]);for(let j=0;j<n;j++)for(let i=0;i<n;i++){const a=j*(n+1)+i;f.push([a,a+1,a+n+2,a+n+1])}return{v,f}},
  'Küre':()=>lathe(Array.from({length:17},(_,i)=>{const a=i/16*Math.PI;return[i%16?Math.sin(a):0,-Math.cos(a)]}),32),
  'Silindir':()=>lathe([[1,-1],[1,1]],32),'Koni':()=>lathe([[1,-1],[0,1]],32),
  'Halka':()=>{const v=[],f=[],n=40,m=16;for(let i=0;i<n;i++)for(let j=0;j<m;j++){const a=i/n*T,b=j/m*T,r=1+.35*Math.cos(b);v.push([Math.cos(a)*r,.35*Math.sin(b),-Math.sin(a)*r])}
    for(let i=0;i<n;i++)for(let j=0;j<m;j++){const k=(i+1)%n,l=(j+1)%m;f.push([i*m+j,k*m+j,k*m+l,i*m+l])}return{v,f}}};
export function compact(m){const map=new Map(),v=[];m.f=m.f.map(f=>f.map(i=>{if(!map.has(i)){map.set(i,v.length);v.push(m.v[i])}return map.get(i)}));m.v=v;return m}
export function subdivide(m,smooth=true){
  const v=m.v.map(p=>[...p]),f=[],E=new Map(),VF=m.v.map(()=>[]),VE=m.v.map(()=>[]);
  const fp=m.f.map((q,i)=>{q.forEach(a=>VF[a].push(i));return avg(q.map(a=>m.v[a]))}),key=(a,b)=>a<b?a+'_'+b:b+'_'+a;
  m.f.forEach((q,i)=>q.forEach((a,j)=>{const b=q[(j+1)%q.length],k=key(a,b);let e=E.get(k);if(!e){E.set(k,e={a,b,f:[]});VE[a].push(e);VE[b].push(e)}e.f.push(i)}));
  if(smooth)m.v.forEach((p,i)=>{const es=VE[i];if(!es.length)return;const bd=es.filter(e=>e.f.length!=2),mid=e=>lerp(m.v[e.a],m.v[e.b],.5);
    if(bd.length){const q=avg(bd.map(mid));v[i]=lerp(p,q,.5)}else{const n=es.length,F=avg(VF[i].map(k=>fp[k])),R=avg(es.map(mid));v[i]=p.map((x,k)=>(F[k]+2*R[k]+(n-3)*x)/n)}});
  const fi=fp.map(p=>v.push(p)-1);
  E.forEach(e=>{const A=m.v[e.a],B=m.v[e.b];e.i=v.push(smooth&&e.f.length==2?avg([A,B,fp[e.f[0]],fp[e.f[1]]]):lerp(A,B,.5))-1});
  m.f.forEach((q,i)=>q.forEach((a,j)=>f.push([a,E.get(key(a,q[(j+1)%q.length])).i,fi[i],E.get(key(q[(j+q.length-1)%q.length],a)).i])));
  return{v,f}}
export function modify(m,o){
  if(o.mirror){const n=m.v.length,v=[...m.v],map=m.v.map(p=>Math.abs(p[0])<1e-4?-1:v.push([-p[0],p[1],p[2]])-1).map((x,i)=>x<0?i:x);
    m={v,f:[...m.f,...m.f.map(q=>q.map(i=>map[i]).reverse())]}}
  for(let i=0;i<o.subdiv;i++)m=subdivide(m);
  if(o.array>1){const v=[],f=[];for(let c=0;c<o.array;c++){const n=v.length;m.v.forEach(p=>v.push([p[0]+c*o.gap,p[1],p[2]]));m.f.forEach(q=>f.push(q.map(i=>i+n)))}m={v,f}}
  return m}
export function extrude(m,sel){const S=[...sel],dir=new Set(),map=new Map(),side=[];
  S.forEach(i=>m.f[i].forEach((a,j,q)=>dir.add(a+'_'+q[(j+1)%q.length])));
  const d=a=>{if(!map.has(a))map.set(a,m.v.push([...m.v[a]])-1);return map.get(a)};
  S.forEach(i=>m.f[i].forEach((a,j,q)=>{const b=q[(j+1)%q.length];if(!dir.has(b+'_'+a))side.push([a,b,d(b),d(a)])}));
  S.forEach(i=>m.f[i]=m.f[i].map(d));m.f.push(...side);compact(m)}
export function inset(m,sel,t=.3){for(const i of sel){const q=m.f[i],c=avg(q.map(a=>m.v[a])),n=q.map(a=>m.v.push(lerp(m.v[a],c,t))-1);
  q.forEach((a,j)=>{const k=(j+1)%q.length;m.f.push([a,q[k],n[k],n[j]])});m.f[i]=n}}
