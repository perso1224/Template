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
  if(o.bevel>0)m=bevel(m,o.bevel);
  return m}
const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],crs=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],unit=a=>{const l=Math.hypot(...a)||1;return[a[0]/l,a[1]/l,a[2]/l]};
export function faceNormal(m,f){let n=[0,0,0];for(let i=0;i<f.length;i++){const c=crs(m.v[f[i]],m.v[f[(i+1)%f.length]]);n=[n[0]+c[0],n[1]+c[1],n[2]+c[2]]}return n} // uzunluğu = 2 x alan
// Keskin kenarları (30 derece üstü) yuvarlatır. m.n: köşe normalleri; şerit iki yüzün arasını yumuşak geçer
export function bevel(m,w){
  const F=m.f,fn=F.map(f=>unit(faceNormal(m,f))),E=new Map();F.forEach((f,i)=>f.forEach((a,j)=>E.set(a+'_'+f[(j+1)%f.length],[i,j])));
  const twin=(a,b)=>E.get(b+'_'+a),hard=(i,a,b)=>{const t=twin(a,b);return!!t&&dot(fn[i],fn[t[0]])<.866},L=(a,b)=>Math.hypot(...sub(m.v[a],m.v[b]));
  const info=F.map((f,i)=>f.map((v,j)=>{const p=f[(j+f.length-1)%f.length],n=f[(j+1)%f.length],e1=unit(sub(m.v[p],m.v[v])),e2=unit(sub(m.v[n],m.v[v])),s=Math.max(.05,Math.hypot(...crs(e1,e2)));return{v,p,n,e1,e2,s,h1:hard(i,p,v),h2:hard(i,v,n)}}));
  info.forEach(c=>c.forEach(q=>q.d=q.h1&&q.h2?q.e1.map((x,a)=>(x+q.e2[a])/q.s):q.h1?q.e2.map(x=>x/q.s):q.h2?q.e1.map(x=>x/q.s):[0,0,0]));
  let k=w;info.forEach(c=>c.forEach((q,j)=>{const r=c[(j+1)%c.length],t=dot(q.d,q.e2)+dot(r.d,r.e1);if(t>1e-6)k=Math.min(k,.92*L(q.v,q.n)/t)}));
  const V=[],f2=[],id=info.map((c,i)=>c.map(q=>{const o=m.v[q.v],p=o.map((x,a)=>x+q.d[a]*k);V.push(p);return V.length-1}));
  id.forEach(q=>f2.push(q));
  E.forEach(([i,j],key)=>{const f=F[i],a=f[j],b=f[(j+1)%f.length],t=twin(a,b);if(!t||t[0]<i||!hard(i,a,b))return;const g=F[t[0]],l=g.length;f2.push([id[i][(j+1)%f.length],id[i][j],id[t[0]][(t[1]+1)%l],id[t[0]][t[1]]])});
  const VF=new Map();F.forEach((f,i)=>f.forEach((v,j)=>{if(!VF.has(v))VF.set(v,[]);VF.get(v).push([i,j])}));
  VF.forEach((l,v)=>{if(l.length<3||!l.some(([i,j])=>info[i][j].h1||info[i][j].h2))return;const ring=[];let c=l[0],g=0;do{ring.push(id[c[0]][c[1]]);const t=E.get(v+'_'+info[c[0]][c[1]].p);if(!t)return;c=t}while((c[0]!=l[0][0]||c[1]!=l[0][1])&&g++<64);
    const u=ring.filter((a,x)=>Math.hypot(...sub(V[a],V[ring[(x+1)%ring.length]]))>1e-6);if(u.length>2)f2.push(u)});
  // düz komşular arasında (silindir yanı gibi) normaller yumuşar
  const src=[];id.forEach((q,i)=>q.forEach((x,j)=>src[x]=[i,F[i][j]]));
  const n2=src.map(([i,v])=>{let n=[0,0,0];VF.get(v).forEach(([t])=>{if(dot(fn[t],fn[i])>.866)n=n.map((x,a)=>x+fn[t][a])});return unit(n)});
  return{v:V,f:f2,n:n2}}
export function extrude(m,sel){const S=[...sel],dir=new Set(),map=new Map(),side=[];
  S.forEach(i=>m.f[i].forEach((a,j,q)=>dir.add(a+'_'+q[(j+1)%q.length])));
  const d=a=>{if(!map.has(a))map.set(a,m.v.push([...m.v[a]])-1);return map.get(a)};
  S.forEach(i=>m.f[i].forEach((a,j,q)=>{const b=q[(j+1)%q.length];if(!dir.has(b+'_'+a))side.push([a,b,d(b),d(a)])}));
  S.forEach(i=>m.f[i]=m.f[i].map(d));m.f.push(...side);compact(m)}
export function inset(m,sel,t=.3){for(const i of sel){const q=m.f[i],c=avg(q.map(a=>m.v[a])),n=q.map(a=>m.v.push(lerp(m.v[a],c,t))-1);
  q.forEach((a,j)=>{const k=(j+1)%q.length;m.f.push([a,q[k],n[k],n[j]])});m.f[i]=n}}
