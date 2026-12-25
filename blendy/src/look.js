// Gerçekçi görünüm: ortam ışıkları (HDR) ve dokular. Hepsi kodla üretilir, internet gerekmez.
import * as THREE from 'three';
const mix=(a,b,t)=>a+(b-a)*t,cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),ss=(a,b,x)=>{x=cl((x-a)/(b-a));return x*x*(3-2*x)};
const hash=(x,y,s)=>{let h=Math.imul(x,374761393)^Math.imul(y,668265263)^Math.imul(s,2147483647);h=Math.imul(h^h>>>13,1274126177);return((h^h>>>16)>>>0)/4294967296};
// px,py aralığında kendini tekrar eden gürültü
function noise(x,y,px,py,s=1){const X=Math.floor(x),Y=Math.floor(y);let a=x-X,b=y-Y;a=a*a*(3-2*a);b=b*b*(3-2*b);const w=(v,p)=>((v%p)+p)%p,h=(i,j)=>hash(w(i,px),w(j,py),s);return mix(mix(h(X,Y),h(X+1,Y),a),mix(h(X,Y+1),h(X+1,Y+1),a),b)}
function fbm(x,y,px,py,o=5,s=1){let r=0,a=.5,t=0;for(let i=0;i<o;i++){r+=a*noise(x,y,px,py,s+i);t+=a;a*=.5;x*=2;y*=2;px*=2;py*=2}return r/t}
// --- Ortamlar: yön -> ışık rengi. sun: güneşin [şiddet, renk, yön°, yükseklik°] varsayılanı
const box=(az,el,a0,e0,w,h,k)=>{let d=Math.abs(az-a0);d=Math.min(d,360-d);return k*(1-ss(w*.85,w,d))*(1-ss(h*.85,h,Math.abs(el-e0)))};
const ENV={
  'Stüdyo':{sun:[.6,'#ffffff',310,55],f:(az,el)=>{const b=el<0?.05+.05*(1+el/90):.07+.12*ss(0,90,el),k=box(az,el,40,38,34,20,9)+box(az,el,250,25,14,42,7)+box(az,el,150,20,24,16,2.2)+(el>72?5*ss(72,80,el):0);return[b+k,b+k*.98,b*1.08+k*.95]}},
  'Güneşli gün':{sun:[4,'#fff1dc',310,48],f:(az,el)=>{if(el<0){const g=.26*(1-.4*ss(0,-60,el));return[g*1.05,g,g*.85]}const t=Math.pow(ss(0,80,el),.6),c=ss(.52,.72,fbm(az/360*8,el/90*5,8,64,5,3))*ss(4,22,el);return[mix(mix(.85,.16,t),1.5,c),mix(mix(.95,.36,t),1.5,c),mix(mix(1.1,.95,t),1.55,c)]}},
  'Gün batımı':{sun:[3,'#ff9a50',310,14],f:(az,el)=>{if(el<0)return[.13,.08,.07];let d=Math.abs(az-50);d=Math.min(d,360-d);const g=Math.exp(-(d*d)/2600)*Math.exp(-el/16),t=ss(0,60,el),c=ss(.5,.7,fbm(az/360*6,el/90*9,6,64,5,7))*.5*Math.exp(-el/45);return[mix(.75,.09,t)+g*4+c,mix(.42,.12,t)+g*1.7+c*.45,mix(.42,.32,t)+g*.5+c*.4]}},
  'Bulutlu':{sun:[.5,'#eef3ff',310,60],f:(az,el)=>{if(el<0)return[.3,.29,.28];const c=.75+.5*fbm(az/360*5,el/90*4,5,64,5,5)+.3*ss(20,90,el);return[c*.95,c,c*1.06]}},
  'Gece şehir':{sun:[.25,'#9fb8ff',310,50],f:(az,el)=>{const b=.012+.02*ss(40,0,Math.abs(el));let r=b*.7,g=b*.8,u=b*1.6;const i=Math.floor(az/9),h=hash(i,1,9),e0=-4+24*hash(i,2,9),d=Math.hypot(az-(i+.5)*9,el-e0),k=14*(1-ss(1.6+h*2,2.4+h*2,d)),c=[[1,.55,.2],[.3,.6,1],[1,.2,.5],[1,.9,.7]][Math.floor(hash(i,3,9)*4)];return[r+k*c[0],g+k*c[1],u+k*c[2]]}},
  'Atölye':{sun:[.4,'#ffe2b8',310,60],f:(az,el)=>{const w=.05+.05*fbm(az/360*12,el/90*6,12,64,4,4);let r=w*1.25,g=w,b=w*.8;const lamp=(el>38&&el<66&&((az+20)%90)<34)?8:0,win=box(az,el,200,18,26,14,5);return[r+lamp+win*.8,g+lamp*.86+win*.95,b+lamp*.66+win*1.1]}}};
export const envNames=['Nötr',...Object.keys(ENV),'Dosya'],envSun=n=>ENV[n]?.sun;
const envCache={};
export function envTexture(n){if(!ENV[n])return null;if(envCache[n])return envCache[n];const w=768,h=384,d=new Float32Array(w*h*4);
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){const el=(y+.5)/h*180-90,az=(((270-(x+.5)/w*360)%360)+360)%360,c=ENV[n].f((az+100)%360,el);d.set([c[0],c[1],c[2],1],(y*w+x)*4)}
  return envCache[n]=equi(new THREE.DataTexture(d,w,h,THREE.RGBAFormat,THREE.FloatType))}
export function equi(t){t.mapping=THREE.EquirectangularReflectionMapping;t.minFilter=t.magFilter=THREE.LinearFilter;t.wrapS=THREE.RepeatWrapping;t.generateMipmaps=false;t.needsUpdate=true;return t}
// --- Dokular: (u,v 0..1) -> [yükseklik, r, g, b, pürüz çarpanı, metal çarpanı]; b: kabartma gücü
const g3=(h,c,r,m=1)=>[h,c,c,c,r,m];
const TEX={
  'Fırçalı metal':[.6,(u,v)=>{const n=fbm(u*3,v*240,3,240,3,2);return g3(n,.86+.14*n,.75+.5*n)}],
  'Çizik metal':[1.6,null],
  'Döküm':[2.2,(u,v)=>{const n=fbm(u*50,v*50,50,50,3,4),m=fbm(u*5,v*5,5,5,4,6);return g3(n,.75+.25*m,.8+.4*m)}],
  'Pas':[3,(u,v)=>{const n=fbm(u*6,v*6,6,6,6,8),k=ss(.44,.58,n),f=fbm(u*60,v*60,60,60,3,9);return[k*(.4+.6*f),mix(.9,.55+.3*f,k),mix(.9,.24+.16*f,k),mix(.9,.1+.08*f,k),mix(.8,1.9,k),1-k]}],
  'Ahşap':[1.6,(u,v)=>{const w=fbm(u*1,v*4,1,4,3,3),r=.5+.5*Math.sin((v*11+w*2.6)*6.2832),f=fbm(u*6,v*180,6,180,3,5),c=mix(.78,1,r)*(.8+.34*f);return[.3*r+.7*f,c,c*.9,c*.8,1.25-.3*r,1]}],
  'Beton':[2.4,(u,v)=>{const n=fbm(u*7,v*7,7,7,6,11),f=fbm(u*90,v*90,90,90,2,12),p=ss(.76,.84,noise(u*34,v*34,34,34,13));return g3(.5*n+.35*f-.8*p,(.68+.42*n)*(1-.35*p),1.5+.3*n)}],
  'Mermer':[.15,(u,v)=>{const n=fbm(u*4,v*4,4,4,6,14),k=Math.pow(1-Math.abs(2*fbm(u*3+n*1.2,v*3+n*1.2,3,3,5,15)-1),9),c=1-.62*k-.1*n;return[0,c,c*.99,c*1.0,.5+.3*k,1]}],
  'Kumaş':[3.4,(u,v)=>{const a=u*64,b=v*64,o=(Math.floor(a)+Math.floor(b))%2,x=a%1,y=b%1,h=o?Math.sin(x*3.1416)*(.75+.25*Math.sin(y*3.1416)):Math.sin(y*3.1416)*(.75+.25*Math.sin(x*3.1416)),f=noise(u*256,v*256,256,256,16);return g3(h*.85+.15*f,.62+.38*h,1.9)}],
  'Deri':[3,null],
  'Karbon':[1.2,(u,v)=>{const a=u*32,b=v*32,t=(((Math.floor(a)+Math.floor(b))%4)+4)%4<2,x=t?a%1:b%1,h=Math.sin(x*3.1416),c=t?.32+.3*h:.16+.16*h;return g3(h,c,.7)}],
  'Toz ve leke':[.4,(u,v)=>{const n=fbm(u*4,v*4,4,4,6,21),s=ss(.5,.72,fbm(u*9,v*9,9,9,4,22)),f=fbm(u*120,v*120,120,120,2,23);return[f*.3,1-.16*s-.08*n,1-.17*s-.08*n,1-.2*s-.08*n,.7+.9*s+.5*n*f,1-.35*s]}]};
export const texNames=['Yok',...Object.keys(TEX),'Dosya'];
const N=512,texCache={};
function scratches(){const h=new Float32Array(N*N);for(let i=0;i<420;i++){let x=hash(i,1,31)*N,y=hash(i,2,31)*N;const a=hash(i,3,31)*6.283,L=20+260*hash(i,4,31)**3,c=(hash(i,5,31)-.5)*.012,k=.25+.75*hash(i,6,31);let t=a;for(let s=0;s<L;s++){x+=Math.cos(t);y+=Math.sin(t);t+=c;h[((y|0)%N+N)%N*N+((x|0)%N+N)%N]-=k*Math.sin(s/L*3.1416)}}return h}
function cells(){const g=26,p=[];for(let y=0;y<g;y++)for(let x=0;x<g;x++)p.push([x+.15+.7*hash(x,y,41),y+.15+.7*hash(x,y,42)]);const h=new Float32Array(N*N);
  for(let j=0;j<N;j++)for(let i=0;i<N;i++){const x=i/N*g,y=j/N*g,X=x|0,Y=y|0;let a=9,b=9;for(let dy=-1;dy<2;dy++)for(let dx=-1;dx<2;dx++){const cx=X+dx,cy=Y+dy,q=p[((cy+g)%g)*g+(cx+g)%g],ox=cx<0?-g:cx>=g?g:0,oy=cy<0?-g:cy>=g?g:0,d=Math.hypot(q[0]+ox-x,q[1]+oy-y);if(d<a){b=a;a=d}else if(d<b)b=d}h[j*N+i]=ss(0,.35,b-a)}return h}
const dtex=(a,srgb)=>{const c=document.createElement('canvas');c.width=c.height=N;c.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(a.buffer),N,N),0,0);const t=new THREE.CanvasTexture(c);t.flipY=false;t.wrapS=t.wrapT=THREE.RepeatWrapping;t.magFilter=THREE.LinearFilter;t.minFilter=THREE.LinearMipmapLinearFilter;t.generateMipmaps=true;t.anisotropy=8;if(srgb)t.colorSpace=THREE.SRGBColorSpace;t.needsUpdate=true;return t};
export function texSet(n){if(!TEX[n])return null;if(texCache[n])return texCache[n];const[str,f]=TEX[n],H=new Float32Array(N*N),C=new Uint8Array(N*N*4),O=new Uint8Array(N*N*4),B=new Uint8Array(N*N*4),pre=n=='Çizik metal'?scratches():n=='Deri'?cells():null;
  for(let y=0;y<N;y++)for(let x=0;x<N;x++){const i=y*N+x,u=x/N,v=y/N;let r;if(n=='Çizik metal'){const m=fbm(u*5,v*5,5,5,4,32);r=g3(pre[i],.88+.12*m+pre[i]*.12,.65+.5*m-pre[i]*.7)}else if(n=='Deri'){const m=fbm(u*8,v*8,8,8,4,43);r=g3(pre[i]*.9+.1*m,.6+.4*pre[i],1.3-.3*pre[i]+.2*m)}else r=f(u,v);
    H[i]=r[0];for(let k=0;k<3;k++)C[i*4+k]=255*cl(r[1+k]);C[i*4+3]=255;O[i*4]=255;O[i*4+1]=255*cl(r[4]/2);O[i*4+2]=255*cl(r[5]);O[i*4+3]=255}
  for(let y=0;y<N;y++)for(let x=0;x<N;x++){const i=y*N+x,dx=(H[y*N+(x+1)%N]-H[y*N+(x+N-1)%N])*str,dy=(H[(y+1)%N*N+x]-H[(y+N-1)%N*N+x])*str,l=Math.hypot(dx,dy,1);B[i*4]=127.5-127.5*dx/l;B[i*4+1]=127.5-127.5*dy/l;B[i*4+2]=127.5+127.5/l;B[i*4+3]=255}
  return texCache[n]={map:dtex(C,true),orm:dtex(O),nor:dtex(B)}}
const imgs=new Map();
function imgTex(url){if(!imgs.has(url)){const t=new THREE.TextureLoader().load(url,()=>dispatchEvent(new Event('doku')));t.wrapS=t.wrapT=THREE.RepeatWrapping;t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;imgs.set(url,t)}return imgs.get(url)}
export function applyMat(M,a){M.color.set(a.color);M.metalness=a.metal;M.emissive.set(a.color);M.emissiveIntensity=a.emit;M.opacity=a.alpha;M.transparent=a.alpha<1;
  const T=texSet(a.tex),im=a.tex=='Dosya'&&a.img?imgTex(a.img):null,tr=a.glass||0,v0=!!M.map+2*!!M.normalMap+4*(M.transmission>0)+8*(M.clearcoat>0);
  M.map=T?T.map:im;M.roughnessMap=M.metalnessMap=T?T.orm:null;M.roughness=T?Math.min(1,a.rough*2):a.rough;M.normalMap=T?T.nor:null;const b=a.bump??1;M.normalScale.set(b,b);
  M.clearcoat=a.coat||0;M.clearcoatRoughness=.06;M.transmission=tr;M.ior=a.ior||1.5;M.thickness=tr?.4:0;
  if(v0!=!!M.map+2*!!M.normalMap+4*(M.transmission>0)+8*(M.clearcoat>0))M.needsUpdate=true}
