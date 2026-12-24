// Uçak motoru (turbofan) — three.js sahnesi. window.draw(i) verilen kareyi çizer.
import * as THREE from 'three';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {EffectComposer} from 'three/addons/postprocessing/EffectComposer.js';
import {RenderPass} from 'three/addons/postprocessing/RenderPass.js';
import {UnrealBloomPass} from 'three/addons/postprocessing/UnrealBloomPass.js';
import {OutputPass} from 'three/addons/postprocessing/OutputPass.js';

const TL = await (await fetch('/timeline.json')).json(), G = TL.geo;
const W = 1080, H = 1920, FOV = 26;
const V3 = THREE.Vector3, clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const tab = p => x => {
  if (x <= p[0][0]) return p[0][1];
  for (let i = 1; i < p.length; i++) if (x <= p[i][0]) {
    const [a, b] = [p[i - 1], p[i]];
    return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]);
  }
  return p[p.length - 1][1];
};
// yumuşatılmış profil: köşeler hafif yuvarlanır
const soft = (p, w = .7) => { const f = tab(p); return x => (f(x - w) + 2 * f(x) + f(x + w)) / 4; };
const F = {nin: tab(G.NIN), nout: soft(G.NOUT, .5), cowl: soft(G.COWL), ro: soft(G.RO), ri: soft(G.RI, .5), lo: tab(G.LO), li: tab(G.LI)};
let _s = 11; const rnd = () => { _s = (_s * 16807) % 2147483647; return _s / 2147483647; };

const renderer = new THREE.WebGLRenderer({antialias: false, preserveDrawingBuffer: true});
renderer.setSize(W, H); document.body.appendChild(renderer.domElement);
renderer.localClippingEnabled = true;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
const env = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), .03).texture;

const caseP = new THREE.Plane(new V3(0, 0, -1), 60), rotP = new THREE.Plane(new V3(0, 0, -1), 60);
const mat = (o, clip) => new THREE.MeshPhysicalMaterial({side: THREE.DoubleSide, clippingPlanes: clip ? [clip] : [], clipShadows: true, ...o});

// ---------------------------------------------------------------- geometri
function lathe(fn, a, b, n = 40, seg = 96) {
  const pts = Array.isArray(fn) ? fn : Array.from({length: n + 1}, (_, i) => { const x = a + (b - a) * i / n; return [x, fn(x)]; });
  const g = new THREE.LatheGeometry(pts.map(p => new THREE.Vector2(Math.max(p[1], .001), -p[0])), seg);
  g.rotateZ(Math.PI / 2);                       // y ekseni -> x ekseni (y=-x idi)
  g.computeVertexNormals(); return g;
}
// kalınlığı olan, burgulu ve kavisli pala
function blade(x, chord, r0, r1, st0, st1, camber, thick = .09, spin = 1, nv = 8, nu = 7) {
  const pos = [], idx = [], ring = [];
  for (let i = 0; i <= nu; i++) ring.push([i / nu, 1]);
  for (let i = nu - 1; i > 0; i--) ring.push([i / nu, -1]);
  const m = ring.length;
  for (let j = 0; j <= nv; j++) {
    const v = j / nv, st = (st0 + (st1 - st0) * v) * Math.PI / 180 * spin;
    for (const [q, sd] of ring) {
      const u = q - .5, th = thick * chord * (1 - .45 * v) * Math.sqrt(Math.max(0, q)) * (1 - q) * 1.9 * sd;
      const cb = camber * chord * (1 - 4 * u * u) * spin + th;
      const ax = x + chord * u * Math.cos(st) - cb * Math.sin(st), tg = chord * u * Math.sin(st) + cb * Math.cos(st);
      const a = r0(ax), r = a + (r1(ax) - a) * v, an = tg / Math.max(r, 3);
      pos.push(ax, r * Math.cos(an), r * Math.sin(an));
    }
  }
  for (let j = 0; j < nv; j++) for (let i = 0; i < m; i++) {
    const a = j * m + i, b = j * m + (i + 1) % m, c = a + m, d = b + m; idx.push(a, c, b, b, c, d);
  }
  for (let i = 1; i < m - 1; i++) idx.push(nv * m, nv * m + i, nv * m + i + 1);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); return g;
}
function stage(parent, geo, n, material) {
  const im = new THREE.InstancedMesh(geo, material, n), M = new THREE.Matrix4();
  for (let i = 0; i < n; i++) im.setMatrixAt(i, M.makeRotationX(i * 2 * Math.PI / n));
  im.castShadow = im.receiveShadow = true; im.frustumCulled = false; parent.add(im); return im;
}
const add = (p, g, m, sh = true) => { const o = new THREE.Mesh(g, m); o.castShadow = sh; o.receiveShadow = true; p.add(o); return o; };
function canvasTex(w, h, f, srgb = true) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; f(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.wrapS = THREE.RepeatWrapping; return t;
}

// ---------------------------------------------------------------- malzemeler: pembe = AB mili, sarı = YB mili, camgöbeği = sabit
const met = {metalness: .85, roughness: .3, envMapIntensity: 1.1};
const mLP = mat({color: 0xff3d94, ...met}, rotP), mLPd = mat({color: 0xb01d62, ...met, roughness: .45}, rotP);
const mFan = mat({color: 0xff7db8, ...met, roughness: .24, clearcoat: .6}, rotP);
const mHP = mat({color: 0xffb81f, ...met}, rotP), mHPd = mat({color: 0xb87408, ...met, roughness: .45}, rotP);
const mST = mat({color: 0x3fc7d6, ...met, roughness: .35}, caseP);
const mIn = mat({color: 0x4b5fae, metalness: .5, roughness: .5}, caseP), mCore = mat({color: 0x4a4478, metalness: .6, roughness: .5}, caseP);
const mCowl = mat({color: 0x8a80c8, metalness: .75, roughness: .32}, caseP), mSteel = mat({color: 0xb9c2dc, ...met}, caseP);
const mLiner = mat({color: 0xd9743a, metalness: .8, roughness: .4, emissive: 0xff5a10, emissiveIntensity: 0}, caseP);
const mLip = mat({color: 0xff6a2a, metalness: .6, roughness: .34, clearcoat: .3}, caseP), mFuel = mat({color: 0x3ddc6a, metalness: .6, roughness: .3}, caseP);
const panel = canvasTex(2048, 1024, (c, w, h) => {
  c.fillStyle = '#f3f6ff'; c.fillRect(0, 0, w, h); c.strokeStyle = 'rgba(70,85,140,.55)'; c.lineWidth = 2;
  for (const y of [.28, .52, .8]) { c.beginPath(); c.moveTo(0, y * h); c.lineTo(w, y * h); c.stroke(); }
  for (let i = 0; i < 8; i++) { c.beginPath(); c.moveTo(i * w / 8, .28 * h); c.lineTo(i * w / 8, h); c.stroke(); }
  c.fillStyle = 'rgba(70,85,140,.5)'; for (const y of [.27, .29, .51, .53, .79, .81]) for (let i = 0; i < 128; i++) c.fillRect(i * w / 128, y * h, 3, 3);
  c.fillStyle = '#ff3d94'; c.fillRect(0, .13 * h, w, .022 * h); c.fillStyle = '#ffb81f'; c.fillRect(0, .165 * h, w, .01 * h);
});
const mNac = mat({color: 0xffffff, map: panel, metalness: .05, roughness: .28, clearcoat: 1, clearcoatRoughness: .1}, caseP);
const spir = canvasTex(1024, 512, (c, w, h) => {
  c.fillStyle = '#d21a6e'; c.fillRect(0, 0, w, h); c.fillStyle = '#fff';
  for (let i = 0; i < 1600; i++) { const q = i / 1600, y = h * (.98 - .58 * q), x = (q * 3 * w) % w, r = 6 + 34 * (1 - q);
    for (const o of [-w, 0, w]) { c.beginPath(); c.ellipse(x + o, y, r * (1 + 2 * (1 - q)), 17, 0, 0, 7); c.fill(); } }
});
const mSpin = mat({color: 0xffffff, map: spir, metalness: .25, roughness: .25, clearcoat: 1}, rotP);

// ---------------------------------------------------------------- motor
const engine = new THREE.Group(), LPg = new THREE.Group(), HPg = new THREE.Group(), core = new THREE.Group();
engine.add(LPg, HPg, core);
add(engine, lathe(F.nout, -6.3, 66, 60, 128), mNac); add(engine, lathe(F.nin, -5.4, 66, 50, 128), mIn);
add(engine, lathe([[-3.2, 34.9], [-4.6, 34.35], [-5.7, 33.5], [-6.35, 32.6], [-6.4, 32.0], [-5.9, 31.4], [-5, 31.02], [-3.4, 30.72]], 0, 0, 0, 128), mLip);
add(engine, lathe(F.cowl, 15.2, 98, 60), mCowl); add(core, lathe(F.ro, 15.2, 98, 90), mCore);
add(core, lathe(x => F.ri(x) - .1, 50.6, 66, 40), mSteel);
add(engine, lathe(x => x < 98 ? 9 - 4 * ((x - 90) / 8) ** 1.4 : 5 * (1 - ((x - 98) / 7) ** 1.3), 90, 105, 30), mSteel);
add(core, lathe(F.lo, G.L_X0, G.L_X1, 24), mLiner); add(core, lathe(F.li, G.L_X0, G.L_X1, 24), mLiner);
// mil gövdeleri
add(LPg, lathe(tab(G.HUB), -4.45, 9, 50, 64), mSpin);
const drum = (g, a, b, st, m1, m2) => {
  add(g, lathe(x => F.ri(x) - .06, a, b, 60), m1);
  for (const x of st) add(g, lathe([[x - .75, F.ri(x - .75) - .05], [x - .7, F.ri(x) + .22], [x + .7, F.ri(x) + .22], [x + .75, F.ri(x + .75) - .05]], 0, 0), m2);
};
drum(LPg, 9, 27, G.LPC_R, mLPd, mLP); drum(LPg, 71, 88.5, G.LPT_R, mLPd, mLP); drum(HPg, 29.6, 50.2, G.HPC_R, mHPd, mHP); drum(HPg, 66.8, 70.2, G.HPT_R, mHPd, mHP);
add(LPg, lathe([[8, 2.2], [88, 2.2]], 0, 0, 0, 48), mLP);
add(HPg, lathe([[29.6, 4.6], [50, 4.6], [50.4, 5], [51.4, 5], [51.8, 4.6], [64.6, 4.6], [65, 5], [66, 5], [66.8, 4.6], [70, 4.6]], 0, 0, 0, 48), mHP);
for (const [g, x, a, b, m] of [[LPg, 27, 2.2, 10.2, mLPd], [LPg, 71, 2.2, 9.2, mLPd], [LPg, 88.5, 2.2, 9, mLPd], [HPg, 29.6, 4.6, 8.2, mHPd], [HPg, 50.2, 4.6, 10.2, mHPd], [HPg, 66.8, 4.6, 9.2, mHPd], [HPg, 70.2, 4.6, 9.2, mHPd]]) {
  add(g, lathe([[x, a], [x, b]], 0, 0), m);
  const bolts = new THREE.CylinderGeometry(.22, .22, .5, 8).rotateZ(Math.PI / 2).translate(x, a + (b - a) * .72, 0); stage(g, bolts, 20, m === mHPd ? mHP : mLP);
}
const near = (f, d) => x => f(x) - d;
const fanG = blade(6.2, 7.2, near(F.ri, .3), () => 30.2, 24, 60, .09, .055, 1, 20, 12); stage(LPg, fanG, 20, mFan);
G.LPC_R.forEach((x, i) => stage(LPg, blade(x, 2.3, near(F.ri, .1), near(F.ro, .15), 34, 50, .12), 34 + 2 * i, mLP));
G.HPC_R.forEach((x, i) => stage(HPg, blade(x, 1.8, near(F.ri, .1), near(F.ro, .12), 36, 50, .12), 34 + 3 * i, mHP));
stage(HPg, blade(68.6, 2.5, near(F.ri, .1), near(F.ro, .12), -35, -50, .24, .14), 42, mHP);
G.LPT_R.forEach((x, i) => stage(LPg, blade(x, 2.5, near(F.ri, .1), near(F.ro, .15), -30, -50, .2, .1), 48 + 2 * i, mLP));
stage(engine, blade(31, 6, near(F.cowl, .2), F.nin, -20, -16, .07, .08), 26, mST);
[...G.LPC_S, ...G.HPC_S].forEach(x => stage(core, blade(x, 1.35, F.ri, F.ro, -30, -34, .1, .09, 1, 4), 40, mST));
[...G.HPT_S, ...G.LPT_S].forEach(x => stage(core, blade(x, 1.8, F.ri, F.ro, 34, 42, .2, .14, 1, 4), 40, mST));
{ // yakıt boruları, memeler, halka
  const pipe = new THREE.CylinderGeometry(.4, .4, 5.6, 12).translate(53.6, G.NOZ_R + 2.8, 0), noz = new THREE.CylinderGeometry(.55, .9, 2.4, 16).rotateZ(-Math.PI / 2).translate(54.2, G.NOZ_R, 0);
  stage(core, pipe, 16, mFuel); stage(core, noz, 16, mFuel);
  add(engine, new THREE.TorusGeometry(22.5, .5, 12, 96).rotateY(Math.PI / 2).translate(53.6, 0, 0), mFuel);
  for (const x of [36, 45, 62, 74]) add(engine, lathe([[x - .5, F.cowl(x)], [x - .5, F.cowl(x) + .55], [x + .5, F.cowl(x) + .55], [x + .5, F.cowl(x)]], 0, 0), mCowl);
}

// ---------------------------------------------------------------- kesit yüzeyi: profiller dokudan okunur, z kayarken de doğru
const PN = 1024, PX = [-10, 110], pd = new Uint16Array(PN * 2 * 4), hf = THREE.DataUtils.toHalfFloat;
for (let i = 0; i < PN; i++) { const x = PX[0] + (PX[1] - PX[0]) * (i + .5) / PN;
  [F.nin, F.nout, F.cowl, F.ro].forEach((f, k) => pd[i * 4 + k] = hf(f(x))); [F.ri, F.lo, F.li].forEach((f, k) => pd[(PN + i) * 4 + k] = hf(f(x))); }
const prof = new THREE.DataTexture(pd, PN, 2, THREE.RGBAFormat, THREE.HalfFloatType); prof.minFilter = prof.magFilter = THREE.LinearFilter; prof.needsUpdate = true;
const U = {prof: {value: prof}, tf: {value: 0}, fire: {value: 0}, pw: {value: 0}};
const NOISE = `
float h2(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=0.,w=.5;for(int i=0;i<5;i++){a+=w*vn(p);p=p*2.03+7.1;w*=.5;}return a;}`;
function capMat(body) {
  const m = new THREE.MeshStandardMaterial({metalness: .35, roughness: .5, side: THREE.DoubleSide});
  m.customProgramCacheKey = () => body;            // iki kesit malzemesi ayrı program olsun
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, U);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvW=(modelMatrix*vec4(position,1.)).xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vW;uniform sampler2D prof;uniform float tf,fire,pw;vec3 capE;${NOISE}
vec4 pr(float x,float row){return texture2D(prof,vec2((x+10.)/120.,row));}
float band(float r,float a,float b){return min(r-a,b-r);}
vec3 skin(vec3 c,vec3 hi,float d,float w){float px=fwidth(vW.x)+fwidth(vW.y);float h=abs(fract((vW.x+vW.y)/1.5)-.5)*1.5;
 c=mix(c*.55,hi*.6,.5*(1.-smoothstep(.1,.1+px,h)));return mix(hi*.95,c,smoothstep(w,w+px,d));}`)
      .replace('#include <color_fragment>', `float x=vW.x,y=vW.y,r=length(vW.yz);vec4 a=pr(x,.25),b=pr(x,.75);bool hit=false;vec3 c=vec3(0.);capE=vec3(0.);float d;\n${body}\nif(!hit)discard;diffuseColor.rgb=c;`)
      .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance+=capE;');
  };
  return m;
}
const flameGL = `
bool ls=x>54.6&&x<65.;
if(ls&&r<b.y&&r>b.z){hit=true;c=vec3(.05,.015,.03);float u=(x-54.6)/10.4,v=abs((r-b.z)/(b.y-b.z)-.5)*2.;float sg=sign(y)*9.;
 vec2 q=vec2(x*.55-tf*3.2,r*.9+sg);float n=fbm(q+fbm(q*1.7+vec2(-tf*1.5,3.))*1.4);float n2=fbm(vec2(x*1.6-tf*7.,r*2.4+sg));
 float heat=(1.42-v*v*.95-abs(u-.42)*.8+(n-.5)*1.25+(n2-.5)*.25)*(.82+.3*pw);heat-=max(.16-u,0.)*5.*v;heat*=step(u,fire*1.4)*fire;
 vec3 f=mix(vec3(.25,.01,.02),vec3(1.,.16,.02),smoothstep(.15,.45,heat));f=mix(f,vec3(1.,.5,.06),smoothstep(.4,.75,heat));f=mix(f,vec3(1.,.86,.45),smoothstep(.75,1.15,heat));
 float bl=smoothstep(.24,.0,u)*smoothstep(.75,.1,v+u)*fire;f=mix(f,vec3(.12,.4,1.),bl*.85);
 c=vec3(0.);capE=f*smoothstep(.08,.5,heat+bl)*(.75+.75*smoothstep(.7,1.25,heat));}`;
const caseCap = capMat(`
if(x>-6.3&&x<66.&&(d=band(r,a.x,a.y))>0.){hit=true;c=skin(vec3(.05,.13,.62),vec3(.32,.5,1.),d,.28);}
if(x>15.2&&x<98.&&(d=band(r,a.w,a.z))>0.){hit=true;c=skin(vec3(.2,.06,.5),vec3(.6,.4,1.),d,.22);}
if(x>50.6&&x<66.&&r<b.x&&r>b.x-.6){hit=true;c=vec3(.62,.66,.78);}
${flameGL}
if(ls&&abs(mod(x-56.4,2.6)-1.3)>.3&&min(abs(r-b.y),abs(r-b.z))<.24){hit=true;c=vec3(.95,.42,.16);capE=vec3(1.,.25,.03)*.35*fire;}
if(abs(x-54.6)<.24&&r<14.7&&r>9.5&&abs(r-12.1)>.9){hit=true;c=vec3(.95,.42,.16);capE=vec3(0.);}
if(abs(x-53.6)<.42&&r>12.1&&r<22.6){hit=true;c=abs(x-53.6)<.18?vec3(.75,1.,.4):vec3(.05,.5,.18);capE=abs(x-53.6)<.18?vec3(.2,.5,.08):vec3(0.);}
if(x>53.&&x<55.5&&abs(r-12.1)<.85-.2*(x-53.)){hit=true;c=vec3(.08,.62,.24);capE=vec3(0.);}`);
const discs = l => l.map(v => v.toFixed(2));
const rotCap = capMat(`
float rr=b.x;bool lp=x>-4.4&&x<88.5&&r<2.2;lp=lp||(x>-4.4&&x<27.&&r<rr&&r>rr-.9)||(x>71.&&x<88.5&&r<rr&&r>rr-.9)||(abs(x-6.2)<1.6&&r<rr);
${discs([15.5, ...G.LPT_R]).map(v => `lp=lp||(abs(x-${v})<.3+.35*smoothstep(4.,2.,r)+.3*smoothstep(rr-2.,rr,r)&&r<rr);`).join('')}
bool hp=(x>29.6&&x<70.2&&r>3.2&&r<4.6)||(x>29.6&&x<50.2&&r<rr&&r>rr-.8);
${discs(G.HPC_R).map(v => `hp=hp||(abs(x-${v})<.28+.3*smoothstep(6.,4.4,r)&&r<rr&&r>3.2);`).join('')}hp=hp||(abs(x-68.5)<1.5&&r<rr&&r>3.2);
if(lp){hit=true;c=skin(vec3(1.,.08,.4),vec3(1.,.6,.8),9.,0.);capE=vec3(.5,.02,.18)*.5;}
if(hp){hit=true;c=skin(vec3(1.,.55,.03),vec3(1.,.9,.5),9.,0.);capE=vec3(.5,.24,.01)*.5;}`);
const capGeo = new THREE.PlaneGeometry(116, 80).translate(50, 0, 0);
const capA = new THREE.Mesh(capGeo, caseCap), capB = new THREE.Mesh(capGeo, rotCap); capA.receiveShadow = capB.receiveShadow = true;

// ---------------------------------------------------------------- akış çizgileri (ekranda kalınlığı olan ışıklı izler)
const CN = 2600, BN = 1700, SN = 420, NS = CN + BN + SN;
const sg = new THREE.InstancedBufferGeometry();
sg.setAttribute('position', new THREE.Float32BufferAttribute([0, -1, 0, 1, -1, 0, 1, 1, 0, 0, 1, 0], 3)); sg.setIndex([0, 1, 2, 0, 2, 3]);
const at = (n, k) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(n * k), k); a.setUsage(THREE.DynamicDrawUsage); return a; };
const A0 = at(NS, 3), A1 = at(NS, 3), AC = at(NS, 4); sg.setAttribute('p0', A0); sg.setAttribute('p1', A1); sg.setAttribute('cc', AC); sg.instanceCount = NS;
const streakM = new THREE.ShaderMaterial({transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: {w: {value: 3}},
  vertexShader: `attribute vec3 p0,p1;attribute vec4 cc;varying vec4 vc;varying vec2 q;uniform float w;void main(){vec4 a=projectionMatrix*viewMatrix*vec4(p0,1.),b=projectionMatrix*viewMatrix*vec4(p1,1.);
   vec2 s=vec2(${W}.,${H}.);vec2 d=(b.xy/b.w-a.xy/a.w)*s;float L=length(d);d=L>1e-3?d/L:vec2(1.,0.);vec4 p=position.x<.5?a:b;vec2 e=vec2(-d.y,d.x)*position.y*w+d*(position.x*2.-1.)*w;
   p.xy+=e/s*2.*p.w*.5*2.;gl_Position=p;vc=cc;q=vec2(position.x,position.y);}`,
  fragmentShader: `varying vec4 vc;varying vec2 q;void main(){float a=(1.-q.y*q.y)*(.15+.85*q.x*q.x)*vc.a;gl_FragColor=vec4(vc.rgb*a,a);}`});
const streaks = new THREE.Mesh(sg, streakM); streaks.frustumCulled = false;
const travel = v => { const f = tab(v), n = 900, xs = [], c = [0]; for (let i = 0; i < n; i++) xs.push(-36 + 190 * i / (n - 1));
  for (let i = 1; i < n; i++) c.push(c[i - 1] + (xs[i] - xs[i - 1]) / f(xs[i - 1])); const T = c[n - 1], inv = new Float32Array(2001); let j = 0;
  for (let k = 0; k <= 2000; k++) { while (j < n - 2 && c[j + 1] < k / 2000 * T) j++; inv[k] = xs[j] + (xs[j + 1] - xs[j]) * clamp((k / 2000 * T - c[j]) / (c[j + 1] - c[j])); }
  return {T, x: p => { p = clamp(p) * 2000; const i = Math.min(1999, p | 0); return inv[i] + (inv[i + 1] - inv[i]) * (p - i); }}; };
const TC = travel([[-34, 16], [5, 20], [27, 17], [50, 11], [56, 8], [63, 14], [70, 26], [86, 30], [98, 48], [150, 55]]), TB = travel([[-34, 16], [5, 22], [30, 27], [66, 36], [150, 36]]);
const seeds = Array.from({length: NS}, () => [rnd(), rnd(), rnd()]);
const coreO = tab([[-34, 13.5], [-6, 15], [8, 16.6], [15, 16.6]]), hot = tab([[-10, 15], [3, 15], [9, 40], [27, 120], [50, 560], [55, 620], [59, 1650], [65, 1550], [70, 1050], [86, 520], [110, 450]]),
  cold = tab([[-10, 15], [3, 15], [9, 40], [27, 120], [50, 560], [70, 450], [86, 250], [110, 200]]);
const cr = [[-20, .1, .4, 1], [120, .08, .65, 1], [350, .1, 1, .55], [600, .75, 1, .1], [1000, 1, .32, .05], [1500, 1, .7, .3], [1700, 1, .95, .75]];
const cT = [1, 2, 3].map(k => tab(cr.map(c => [c[0], c[k]])));
function path(isCore, x, f, th, out) {
  let hi, lo;
  if (isCore) { hi = x < 15 ? coreO(x) : x < 98 ? F.ro(x) : 14.7; lo = F.ri(x); }
  else { hi = x < -6.4 ? 31.2 + (-6.4 - x) * .22 : x < 66 ? F.nin(x) : 30.2 - (x - 66) * .03; lo = x < 15 ? coreO(x) + .4 : x < 98 ? F.cowl(x) + .6 : 15.2; }
  const r = lo + (hi - lo) * (.07 + .86 * f), a = th * 6.2832 + .5 * clamp((x - 4) / 5) - .5 * clamp((x - 28) / 5);
  out[0] = x; out[1] = r * Math.cos(a); out[2] = r * Math.sin(a); out[3] = r;
}
function flow(S, sky, s) {
  const a = [0, 0, 0, 0], b = [0, 0, 0, 0], amt = sky ? .55 : clamp((S.t - 4.6) / 1.2), len = s > 7 ? .0045 : .0085, full = S.rc < 30;
  for (let i = 0; i < NS; i++) {
    const [u, f, th] = seeds[i]; let al = 0, c = [.15, .45, 1];
    if (i < CN + BN) {
      const isC = i < CN, T = isC ? TC : TB, p = (u + S.clk / T.T * (isC ? 1 : 1.05)) % 1, x = T.x(p);
      path(isC, x, f, th, a); path(isC, T.x(p - len), f, th, b);
      al = amt * clamp((x + 36) / 14) * clamp((148 - x) / 45) * (isC ? .9 : .55);
      if (isC) { const gap = x > 54 && x < 64.5 && (a[3] > F.lo(x) || a[3] < F.li(x)), Q = gap ? 60 : hot(x) * S.fire + cold(x) * (1 - S.fire); c = cT.map(g => g(Q)); if (!gap && x > 55 && x < 64) al *= .35; }
      if (sky) { if (x > -7 && x < (isC ? 98 : 67)) al = 0; al *= .6; }
      else if (a[2] > (isC && s >= 7 && !full ? 99 : 1) && !(isC && (x < 3 || x > 90) && !full)) al = 0;
    } else if (!sky && S.t > 24.2 && S.t < 30.6) {
      const L = S.fire < .5 ? 7 : 2.8, p = (S.clk * 1.5 + u) % 1, g = i % 2 ? 1 : -1, R = (f - .5) * 1.4 * L * .55;
      a[0] = 55.4 + L * p; a[1] = g * (G.NOZ_R + R * p); a[2] = .3 + (th - .5) * p; b[0] = a[0] - .35; b[1] = g * (G.NOZ_R + R * (p - .05)); b[2] = a[2];
      al = clamp((S.t - 24.2) * 2) * (1 - p) * .9; c = [.5, 1, .25];
    }
    A1.setXYZ(i, a[0], a[1], a[2]); A0.setXYZ(i, b[0], b[1], b[2]); AC.setXYZW(i, c[0], c[1], c[2], al);
  }
  A0.needsUpdate = A1.needsUpdate = AC.needsUpdate = true; streakM.uniforms.w.value = s > 7 ? 3.2 : 2.2;
}
// parıltı küreleri
const glowT = canvasTex(256, 256, (c, w) => { const g = c.createRadialGradient(w / 2, w / 2, 0, w / 2, w / 2, w / 2); g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(.25, 'rgba(255,255,255,.45)'); g.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = g; c.fillRect(0, 0, w, w); });
const glow = (c, p) => { const s = new THREE.Sprite(new THREE.SpriteMaterial({map: glowT, color: c, blending: THREE.AdditiveBlending, depthWrite: false, depthTest: true, transparent: true})); s.position.set(...p); return s; };
const gT = glow(0xff6a18, [59, 12, 3]), gB = glow(0xff6a18, [59, -12, 3]), gE = glow(0xff6a28, [110, 0, 0]);
const ringT = canvasTex(512, 512, (c, w) => { c.strokeStyle = '#fff'; c.lineWidth = 10; c.shadowColor = '#fff'; c.shadowBlur = 24; c.beginPath(); c.arc(w / 2, w / 2, w / 2 - 40, 0, 7); c.stroke(); });
const shock = glow(0xffd080, [58, 12, 6]); shock.material.map = ringT; shock.material.depthTest = false;
const exLight = new THREE.PointLight(0xff6a20, 0, 90, 1.2); exLight.position.set(102, 0, 14);
const cl = [1, -1].map(g => { const l = new THREE.PointLight(0xff7a20, 0, 40, 1.4); l.position.set(59, 12 * g, 7); return l; });

// ---------------------------------------------------------------- sahneler
function sun(sc, c, i, p, span) {
  const l = new THREE.DirectionalLight(c, i); l.position.set(...p); l.target.position.set(48, 0, 0); l.castShadow = true; l.shadow.mapSize.set(2048, 2048); l.shadow.bias = -.0004; l.shadow.normalBias = .12;
  Object.assign(l.shadow.camera, {left: -span, right: span, top: span, bottom: -span, near: 10, far: 700}); sc.add(l, l.target); return l;
}
const mech = new THREE.Scene(); mech.environment = env; mech.environmentIntensity = .55;
sun(mech, 0xfff2e0, 2.6, [-40, 120, 130], 75);
const rimL = new THREE.DirectionalLight(0x4a7bff, 2.2); rimL.position.set(150, 30, -90); const rimP = new THREE.DirectionalLight(0xff3d94, 1.1); rimP.position.set(-20, -120, 30);
mech.add(rimL, rimP, capA, capB, gT, gB, shock, ...cl);
const bgU = {k: {value: 0}, kd: {value: 9}, t: {value: 0}};
const bgM = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({depthTest: false, depthWrite: false, uniforms: bgU, vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,1.,1.);}',
  fragmentShader: `varying vec2 u;uniform float k,kd,t;void main(){vec2 p=(u-vec2(.5,.51))*vec2(1080.,1920.);float d=length(p)/1000.;vec3 c=mix(vec3(.018,.028,.12),vec3(.003,.003,.016),smoothstep(0.,1.05,d));
   c+=vec3(.022,.006,.05)*smoothstep(.9,0.,u.y);vec2 g=abs(fract((p+vec2(0.,t*18.))/90.)-.5)*90.;float l=smoothstep(43.8,45.,max(g.x,g.y));c+=l*mix(vec3(.02,.035,.12),vec3(.05,.14,.42),k)*(1.1-d);
   float R=.12+kd*1.5;c+=vec3(.08,.2,.6)*smoothstep(.012,0.,abs(d-R))*max(0.,1.-kd/.42)*.6;gl_FragColor=vec4(c,1.);}`}));
bgM.frustumCulled = false; bgM.renderOrder = -10; mech.add(bgM);

const sky = new THREE.Scene(); sky.environment = env; sky.environmentIntensity = .75;
sun(sky, 0xfff3e2, 3.6, [-120, 190, 200], 190); sky.add(new THREE.HemisphereLight(0xa8d0ff, 0xffc9b8, 1.3), gE.clone());
{ const b = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({depthTest: false, depthWrite: false, vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,1.,1.);}',
    fragmentShader: `varying vec2 u;void main(){vec3 a=vec3(.02,.1,.62),b=vec3(.1,.42,.95),c=vec3(1.,.42,.3);float y=u.y;gl_FragColor=vec4(y>.4?mix(b,a,(y-.4)/.6):mix(c,b,smoothstep(0.,1.,y/.4)),1.);}`}));
  b.frustumCulled = false; b.renderOrder = -10; sky.add(b); }
// bulutlar
const puffs = Array.from({length: 4}, () => canvasTex(768, 384, (c, w, h) => { for (let i = 0; i < 150; i++) { const q = rnd(), x = w * (.16 + .68 * q), env_ = Math.sin(Math.PI * (.08 + .84 * q)), y = h * (.72 - .5 * env_ * rnd()), r = h * (.06 + .15 * rnd() * env_);
  const g = c.createRadialGradient(x, y, 0, x, y, r); const l = Math.round(255 - 70 * (y / h)); g.addColorStop(0, `rgba(${l},${l - 2},255,.8)`); g.addColorStop(.55, `rgba(${l},${l - 2},255,.5)`); g.addColorStop(1, `rgba(${l},${l - 2},255,0)`); c.fillStyle = g; c.fillRect(0, 0, w, h); } }));
const clouds = Array.from({length: 34}, (_, i) => { const d = i / 33, s = new THREE.Sprite(new THREE.SpriteMaterial({map: puffs[i % 4], color: new THREE.Color(1.9, 1.9, 2.05), transparent: true, depthWrite: false, opacity: .9, toneMapped: true})); const near_ = i > 28;
  const z = near_ ? 60 + 40 * rnd() : -260 - 560 * (1 - d), w = near_ ? 130 : 200 + 260 * rnd(); s.scale.set(w, w / 2, 1); s.userData = {y: near_ ? -95 - 40 * rnd() : -330 + 640 * rnd(), z, u: rnd(), laps: near_ ? 26 : 5 + Math.round(5 * d)}; s.renderOrder = near_ ? 5 : -5; sky.add(s); return s; });
{ // uçak: gövde, kanat, pilon
  const plane = new THREE.Group(); sky.add(plane);
  const livery = canvasTex(4096, 1024, (c, w, h) => { c.fillStyle = '#f6f8ff'; c.fillRect(0, 0, w, h); });
  const fm = new THREE.MeshPhysicalMaterial({color: 0xf6f8ff, metalness: .05, roughness: .3, clearcoat: 1, clearcoatRoughness: .12});
  fm.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vO;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvO=position;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vO;').replace('#include <color_fragment>', `float y=vO.y;vec3 c=vec3(.92,.94,1.);
     if(y<-14.)c=vec3(.42,.47,.66);float wv=2.5*sin(vO.x*.018);if(y<-1.+wv&&y>-13.+wv)c=vec3(1.,.07,.3);if(y<-14.5+wv&&y>-17.+wv)c=vec3(1.,.48,.02);
     vec2 q=vec2(mod(vO.x,11.)-5.5,y-13.);float d=length(max(abs(q)-vec2(1.3,2.4),0.))-1.1;if(vO.x>-95.){if(d<.7)c=vec3(.62,.66,.8);if(d<0.)c=vec3(.01,.02,.07);}
     float pl=min(abs(mod(vO.x,66.)-33.),9.);c*=1.-.25*smoothstep(.22,.08,pl);diffuseColor.rgb=c;`); };
  const fus = add(plane, lathe(tab([[-160, .5], [-157, 7], [-150, 14], [-138, 22], [-120, 30], [-95, 37], [-65, 40.5], [-40, 41], [400, 41]]), -160, 400, 160, 96), fm); fus.position.set(0, 50, -128);
  const wm = new THREE.MeshPhysicalMaterial({color: 0xcfd6e8, metalness: .55, roughness: .35, clearcoat: .5, side: THREE.DoubleSide}), foil = [];
  for (let i = 0; i < 40; i++) { const a = i / 40 * 2 * Math.PI, cx = .5 * Math.cos(a), th = .062 * Math.sin(a) * (1 - (cx + .5)) ** .55 * 1.5; foil.push([cx, th + .025 * (1 - 4 * cx * cx)]); }
  const secs = [[-125, 50, 125, 42], [-60, 62, 102, 44], [0, 76, 84, 47], [100, 104, 58, 52], [230, 140, 30, 60]], pos = [], ix = [];
  secs.forEach(([z, xc, ch, y], j) => foil.forEach(([a, b], i) => { pos.push(xc + ch * a, y + ch * b, z); if (j < secs.length - 1) { const p = j * 40 + i, q = j * 40 + (i + 1) % 40; ix.push(p, q, p + 40, q, q + 40, p + 40); } }));
  const wg = new THREE.BufferGeometry(); wg.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); wg.setIndex(ix); wg.computeVertexNormals(); add(plane, wg, wm);
  const ps = new THREE.Shape([[10, 34], [20, 43], [44, 50], [96, 47], [84, 32], [60, 30]].map(p => new THREE.Vector2(...p)));
  add(plane, new THREE.ExtrudeGeometry(ps, {depth: 2.4, bevelEnabled: true, bevelSize: 1, bevelThickness: 1.2, bevelSegments: 4}).translate(0, 0, -1.2), new THREE.MeshPhysicalMaterial({color: 0xe8ecfa, metalness: .1, roughness: .35, clearcoat: .7}));
  for (const [z, x] of [[50, 118], [118, 134]]) add(plane, new THREE.CapsuleGeometry(2.6, 26, 8, 16).rotateZ(Math.PI / 2).translate(x, 44 + z * .06, z), wm);
}

// ---------------------------------------------------------------- kamera + kare
const camera = new THREE.PerspectiveCamera(FOV, W / H, 5, 3000);
function setCam(c, S) {
  const [x, y, z, yaw, pitch, s0] = c, s = s0 * (1 + .03 * S.k), D = 640 / s / (2 * Math.tan(FOV * Math.PI / 360));
  const R = new THREE.Matrix4().makeRotationX(pitch * Math.PI / 180).multiply(new THREE.Matrix4().makeRotationY(yaw * Math.PI / 180)).transpose();
  camera.quaternion.setFromRotationMatrix(R); camera.position.set(0, 0, D).applyMatrix4(R).add(new V3(x, y, z));
  camera.near = Math.max(2, D - 260); camera.far = D + 1600; camera.setViewOffset(W, H, 0, 20, W, H); return s0;
}
const rt = new THREE.WebGLRenderTarget(W, H, {type: THREE.HalfFloatType, samples: 4});
const comp = new EffectComposer(renderer, rt), rp = new RenderPass(mech, camera), bloom = new UnrealBloomPass(new THREE.Vector2(W / 2, H / 2), .42, .55, .92);
comp.addPass(rp); comp.addPass(bloom); comp.addPass(new OutputPass());
const out = document.createElement('canvas'); out.width = W; out.height = H; const ctx = out.getContext('2d');
const pulse = (d, L) => d >= 0 && d < L ? 1 - d / L : 0;

function shot(S, isSky) {
  const sc = isSky ? sky : mech, c = isSky ? S.sky : S.mech, s = setCam(c, S); rp.scene = sc;
  sc.add(engine, streaks); caseP.constant = isSky ? 60 : S.cc; rotP.constant = isSky ? 60 : S.rc;
  core.visible = !isSky; LPg.rotation.x = S.lp; HPg.rotation.x = S.hp; HPg.visible = !isSky;
  capA.position.z = S.cc; capA.visible = S.cc < 37; capB.position.z = S.rc - .01; capB.visible = S.rc < 18.9;
  U.tf.value = S.clk; U.fire.value = S.fire; U.pw.value = S.thr; mLiner.emissiveIntensity = isSky ? 0 : .25 * S.fire;
  const fl = .9 + .1 * Math.sin(S.t * 41) + .06 * Math.sin(S.t * 67), lit = isSky || S.cc > 5 ? 0 : S.fire * fl;
  gT.material.opacity = lit * (.07 + .13 * S.thr); gB.material.opacity = gT.material.opacity; gT.scale.setScalar(26); gB.scale.setScalar(26); gT.visible = gB.visible = lit > .01;
  cl.forEach(l => l.intensity = lit * (45 + 90 * S.thr));
  sc.add(gE, exLight); gE.scale.setScalar(isSky ? 60 : 34 + 20 * S.thr); gE.material.opacity = isSky ? .55 * fl : S.fire * S.thr * .7 * fl; exLight.intensity = isSky ? 200 : 260 * S.thr * S.fire;
  if (isSky) for (const q of clouds) { const u = q.userData, sp = 1500; q.position.set(-650 + ((u.u + u.laps * S.t / TL.dur) % 1) * sp, u.y, u.z); q.material.opacity = .9 * Math.min(1, 6 * (((u.u + u.laps * S.t / TL.dur) % 1)), 6 * (1 - ((u.u + u.laps * S.t / TL.dur) % 1))); }
  else { bgU.k.value = S.k; bgU.kd.value = S.kd; bgU.t.value = S.t; rimL.intensity = 2 + 2.2 * S.k; rimP.intensity = .35 + .5 * S.k;
    let a = pulse(S.ign, .7), p = [58, 12, 6], R = 46; S.steps.forEach((d, i) => { const q = pulse(d, .55); if (q > 0) { a = q; p = [104, 0, 6]; R = 50 + 22 * i; } });
    shock.visible = a > 0; shock.position.set(...p); shock.material.opacity = a * .8; shock.scale.setScalar(R * (1 - a * a * a) + 2); }
  const fla = isSky ? 0 : .9 * pulse(S.ign, .22) + .5 * pulse(S.steps[3], .2);
  renderer.toneMappingExposure = (isSky ? 1.12 : 1.05) * (1 + .1 * S.k + fla); bloom.strength = isSky ? .22 : .42 + .1 * S.k;
  flow(S, isSky, s); comp.render();
}
window.draw = i => {
  const S = TL.frames[i];
  if (S.scene === 'desk' || S.scene === 'mech') { shot(S, S.scene === 'desk'); ctx.globalAlpha = 1; ctx.drawImage(renderer.domElement, 0, 0); }
  else { const inn = S.scene === 'trans_in', x = clamp(S.x), e = x * x * (3 - 2 * x); shot(S, inn); ctx.globalAlpha = 1; ctx.drawImage(renderer.domElement, 0, 0); shot(S, !inn); ctx.globalAlpha = e; ctx.drawImage(renderer.domElement, 0, 0); ctx.globalAlpha = 1; }
  return out.toDataURL('image/jpeg', .96).slice(23);
};
window.ready = true;
