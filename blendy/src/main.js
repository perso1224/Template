import * as THREE from 'three';
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js';
import {TransformControls} from 'three/examples/jsm/controls/TransformControls.js';
import {GLTFExporter} from 'three/examples/jsm/exporters/GLTFExporter.js';
import {OBJExporter} from 'three/examples/jsm/exporters/OBJExporter.js';
import {STLExporter} from 'three/examples/jsm/exporters/STLExporter.js';
import {importModel} from './import.js';
import {prims,modify,extrude,inset,subdivide,compact,faceNormal} from './mesh.js';
import {applyMat,envNames,envSun,texNames} from './look.js';
import {cine,DEF} from './cine.js';
import {encoder,save as saveBlob} from './encode.js';
import {put} from './db.js';
import {studio} from './studio.js';
const $=i=>document.getElementById(i),V=(...a)=>new THREE.Vector3(...a),view=$('v');let set=structuredClone(DEF),pane='nesne',C=null,studioOn=false;
const R=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});R.setPixelRatio(Math.min(devicePixelRatio,2));R.shadowMap.enabled=true;R.toneMapping=THREE.ACESFilmicToneMapping;view.prepend(R.domElement);
const cv=R.domElement,scene=new THREE.Scene(),root=new THREE.Group(),help=new THREE.Group();scene.add(root,help);scene.background=new THREE.Color('#393939');

const sun=new THREE.DirectionalLight('#fff',2);sun.position.set(6,10,5);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);sun.shadow.normalBias=.03;Object.assign(sun.shadow.camera,{left:-12,right:12,top:12,bottom:-12});scene.add(sun);
const cam=new THREE.PerspectiveCamera(45,1,.05,500);cam.position.set(6,4.5,7);
const orb=new OrbitControls(cam,cv);C=cine({R,scene,root,help,cam,orb,sun,cfg:()=>set,pose:f=>poseAt(f)});const grid=new THREE.GridHelper(20,20,'#777','#505050');help.add(grid);
const ax=(a,b,c)=>new THREE.Line(new THREE.BufferGeometry().setFromPoints([a,b]),new THREE.LineBasicMaterial({color:c}));help.add(ax(V(-10,.002,0),V(10,.002,0),'#c04050'),ax(V(0,.002,-10),V(0,.002,10),'#4070d0'));
const tc=new TransformControls(cam,cv);tc.setSize(.8);help.add(tc.getHelper());
const pivot=new THREE.Object3D();scene.add(pivot);
const solid=new THREE.MeshStandardMaterial({color:'#aaa',roughness:.7,side:2}),wire=new THREE.MeshBasicMaterial({color:'#ccc',wireframe:true});
let multi=new Set(),addMode=false,grp=null,boxes=[]; // multi: aktif nesne (sel) dışındaki seçililer
let sel=null,ed=null,modal=null,frame=1,playing=false,hist=[],hi=-1,ptr={x:0,y:0},pivotInv=null,tool='translate';
const st=t=>$('st').textContent=t;
// Üçgenlere çevirir. smooth: 40 derecenin altındaki kenarlar yumuşar. uk: doku ölçeği (kutu izdüşümü)
function geo(m,smooth,uk=1){const g=new THREE.BufferGeometry(),p=[],nr=[],uv=[],ix=[],tf=[],fn=m.f.map(f=>faceNormal(m,f)),un=fn.map(n=>{const l=Math.hypot(...n)||1;return[n[0]/l,n[1]/l,n[2]/l]});let VF=null;
  if(smooth&&!m.n){VF=m.v.map(()=>[]);m.f.forEach((f,i)=>f.forEach(a=>VF[a].push(i)))}
  m.f.forEach((f,fi)=>{const s=p.length/3,u=un[fi],a=u.map(Math.abs),k=a[1]>=a[0]&&a[1]>=a[2]?1:a[0]>=a[2]?0:2;f.forEach(i=>{const q=m.v[i];p.push(q[0],q[1],q[2]);uv.push((k==0?q[2]:q[0])*uk*.5,(k==1?q[2]:q[1])*uk*.5);
      if(m.n)nr.push(...m.n[i]);else if(VF){let x=0,y=0,z=0;for(const t of VF[i]){const w=un[t];if(w[0]*u[0]+w[1]*u[1]+w[2]*u[2]>.766){x+=fn[t][0];y+=fn[t][1];z+=fn[t][2]}}const l=Math.hypot(x,y,z)||1;nr.push(x/l,y/l,z/l)}else nr.push(u[0],u[1],u[2])});
    for(let i=1;i<f.length-1;i++){ix.push(s,s+i,s+i+1);tf.push(fi)}});
  g.setAttribute('position',new THREE.Float32BufferAttribute(p,3));g.setAttribute('normal',new THREE.Float32BufferAttribute(nr,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));g.setIndex(ix);g.userData={};return{g,tf}}
function rebuild(o){const d=o.userData;if(d.light)return;o.geometry.dispose();o.geometry=geo(modify(d.m,d.mod),d.smooth,d.mat.tscale||1).g}
function shade(){const s=$('shade').value;C.apply();root.children.forEach(o=>{const d=o.userData;if(d.light){o.children[0].intensity=s=='render'?d.mat.power:0;o.material.color.set(d.mat.color);o.children[0].color.set(d.mat.color);return}
  applyMat(d.M,d.mat);o.material=s=='solid'?solid:s=='wire'?wire:d.M;o.castShadow=o.receiveShadow=s=='render'})}
function make(r){let o;if(r.light){o=new THREE.Mesh(new THREE.SphereGeometry(.12),new THREE.MeshBasicMaterial());const l=new THREE.PointLight('#fff',30);l.castShadow=true;l.shadow.normalBias=.03;o.add(l)}else o=new THREE.Mesh(new THREE.BufferGeometry(),solid);
  o.name=r.name;o.position.fromArray(r.p);o.quaternion.fromArray(r.q);o.scale.fromArray(r.s);
  o.userData={light:r.light,m:r.m,smooth:r.smooth,mod:r.mod,mat:r.mat,keys:r.keys||[],lin:r.lin||false,M:new THREE.MeshPhysicalMaterial({side:2})};root.add(o);rebuild(o);return o}
const pack=o=>{const d=o.userData;return{name:o.name,light:d.light,p:o.position.toArray(),q:o.quaternion.toArray(),s:o.scale.toArray(),m:d.m,smooth:d.smooth,mod:d.mod,mat:d.mat,keys:d.keys,lin:d.lin}};
const dump=()=>JSON.stringify({blendy:1,set,sel:sel?root.children.indexOf(sel):-1,objs:root.children.map(pack)});
function load(j){const d=JSON.parse(j);if(!Array.isArray(d.objs))throw Error('biçim');endEdit();sel=null;tc.detach();
  [...root.children].forEach(o=>{o.geometry.dispose();root.remove(o)});set={...structuredClone(DEF),...d.set};$('fl').value=set.len;d.objs.forEach(make);shade();select(root.children[d.sel]||null)}
function push(){const s=dump();if(s==hist[hi])return;hist.length=hi+1;hist.push(s);while(hist.length>60||hist.length>2&&hist.reduce((a,x)=>a+x.length,0)>1e8)hist.shift();hi=hist.length-1;try{localStorage.blendy=s}catch{}}
function go(n){if(!hist[hi+n])return;hi+=n;load(hist[hi]);try{localStorage.blendy=hist[hi]}catch{}}
function uniq(n){let k=n,i=1;while(root.children.some(o=>o.name==k))k=n+'.'+String(i++).padStart(3,'0');return k}
function add(n){endEdit();const L=n=='Işık',o=make({name:uniq(n),light:L,p:L?[2,3,2]:[0,n=='Düzlem'||n=='Izgara'?0:n=='Halka'?.35:1,0],q:[0,0,0,1],s:[1,1,1],m:L?null:prims[n](),smooth:n=='Küre'||n=='Halka',mod:{subdiv:0,mirror:false,array:1,gap:2.5},mat:{color:L?'#ffd9a0':'#c8c8c8',rough:.5,metal:0,emit:0,alpha:1,power:30}});shade();select(o);push();return o}
const box=new THREE.BoxHelper(new THREE.Object3D(),'#ff9040');box.visible=false;help.add(box);
const chosen=()=>sel?[sel,...multi]:[];
function pickObj(o,more){if(!more)return select(o);if(!o)return;if(o==sel){const n=[...multi].pop()||null,m=multi;m.delete(n);select(n);multi=m}else if(multi.has(o))multi.delete(o);else{const m=multi;if(sel)m.add(sel);select(o);multi=m}ui()}
function grabGroup(){if(!sel)return;sel.updateMatrix();grp={inv:sel.matrix.clone().invert(),o:[...multi].map(o=>{o.updateMatrix();return[o,o.matrix.clone()]})}}
function moveGroup(){if(!grp)return;sel.updateMatrix();const M=sel.matrix.clone().multiply(grp.inv);grp.o.forEach(([o,m])=>M.clone().multiply(m).decompose(o.position,o.quaternion,o.scale))}
function select(o){multi=new Set();sel=o;if(o){tc.attach(o);box.setFromObject(o)}else tc.detach();ui()}
// --- Düzenleme modu
function startEdit(){if(!sel||sel.userData.light)return;multi.clear();ed={kind:'f',sel:new Set(),g:new THREE.Group()};help.add(ed.g);drawEdit();ui()}
function endEdit(){if(!ed)return;clearG();help.remove(ed.g);ed=null;if(sel)tc.attach(sel);ui()}
function clearG(){ed.g.children.slice().forEach(c=>{c.geometry.dispose();c.material.dispose();ed.g.remove(c)})}
const selV=()=>ed.kind=='v'?[...ed.sel]:[...new Set([...ed.sel].flatMap(i=>sel.userData.m.f[i]))];
function drawEdit(keep){const m=sel.userData.m;clearG();sel.updateMatrixWorld();ed.g.matrixAutoUpdate=false;ed.g.matrix.copy(sel.matrixWorld);ed.g.matrixWorldNeedsUpdate=true;
  const c=geo(m,false);ed.tf=c.tf;ed.pick=new THREE.Mesh(c.g,new THREE.MeshBasicMaterial({transparent:true,opacity:0,depthWrite:false,side:2}));
  const e=[];m.f.forEach(f=>f.forEach((a,i)=>e.push(...m.v[a],...m.v[f[(i+1)%f.length]])));
  const lg=new THREE.BufferGeometry();lg.setAttribute('position',new THREE.Float32BufferAttribute(e,3));ed.g.add(ed.pick,new THREE.LineSegments(lg,new THREE.LineBasicMaterial({color:'#111'})));
  if(ed.kind=='v'){const pg=new THREE.BufferGeometry(),col=[];m.v.forEach((_,i)=>col.push(...(ed.sel.has(i)?[1,.45,.05]:[0,0,0])));pg.setAttribute('position',new THREE.Float32BufferAttribute(m.v.flat(),3));pg.setAttribute('color',new THREE.Float32BufferAttribute(col,3));ed.g.add(new THREE.Points(pg,new THREE.PointsMaterial({size:7,sizeAttenuation:false,vertexColors:true})))}
  else if(ed.sel.size)ed.g.add(new THREE.Mesh(geo({v:m.v,f:[...ed.sel].map(i=>m.f[i])},false).g,new THREE.MeshBasicMaterial({color:'#ff8020',transparent:true,opacity:.5,side:2,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2})));
  if(!keep){const vs=selV();if(vs.length){const c=V();vs.forEach(i=>c.add(V(...m.v[i])));pivot.position.copy(c.divideScalar(vs.length).applyMatrix4(sel.matrixWorld));pivot.quaternion.identity();pivot.scale.set(1,1,1);tc.attach(pivot);grab()}else tc.detach()}}
function grab(){pivot.updateMatrixWorld();pivotInv=pivot.matrixWorld.clone().invert();ed.start=selV().map(i=>[i,V(...sel.userData.m.v[i]).applyMatrix4(sel.matrixWorld)])}
function changed(){if(ed){pivot.updateMatrixWorld();const M=pivot.matrixWorld.clone().multiply(pivotInv).premultiply(sel.matrixWorld.clone().invert());ed.start.forEach(([i,p])=>sel.userData.m.v[i]=p.clone().applyMatrix4(M).toArray());rebuild(sel);drawEdit(true)}else{moveGroup();nums()}}
function done(){grp=null;if(ed)drawEdit();push();ui()}
tc.addEventListener('objectChange',changed);tc.addEventListener('dragging-changed',e=>{orb.enabled=!e.value;if(!e.value)done();else if(!ed)grabGroup()});
function topo(fn){if(!ed)return st('Önce Düzenle moduna geç (Tab)');const m=sel.userData.m;fn(m);rebuild(sel);drawEdit();push();ui()}
function faceN(){const m=sel.userData.m,n=V();ed.sel.forEach(i=>{const f=m.f[i].map(a=>V(...m.v[a]).applyMatrix4(sel.matrixWorld));n.add(f[1].clone().sub(f[0]).cross(f[2].clone().sub(f[0])).normalize())});return n.length()<1e-6?V(0,1,0):n.normalize()}
function doExtrude(key){if(!ed||ed.kind!='f'||!ed.sel.size)return st('Extrude için Düzenle modunda yüz seç');const n=faceN();extrude(sel.userData.m,ed.sel);rebuild(sel);drawEdit();
  if(key)startModal('translate',n);else{pivot.position.addScaledVector(n,.5);changed();done()}}
// --- Blender tarzı G/R/S
const tgt=()=>ed?(ed.sel.size?pivot:null):sel;
function startModal(t,axis=null){const o=tgt();if(!o||modal)return;if(!ed)grabGroup();modal={t,axis,o,p:o.position.clone(),q:o.quaternion.clone(),s:o.scale.clone(),x:ptr.x,y:ptr.y,num:''};orb.enabled=tc.enabled=false;runModal()}
function runModal(){const m=modal,o=m.o;o.position.copy(m.p);o.quaternion.copy(m.q);o.scale.copy(m.s);const r=cv.getBoundingClientRect(),c=m.p.clone().project(cam),cx=(c.x+1)/2*r.width+r.left,cy=(1-c.y)/2*r.height+r.top,n=parseFloat(m.num),has=!isNaN(n);let info;
  if(m.t=='translate'){const w=(x,y)=>V((x-r.left)/r.width*2-1,1-(y-r.top)/r.height*2,c.z).unproject(cam),d=w(ptr.x,ptr.y).sub(w(m.x,m.y));if(m.axis)d.copy(m.axis).multiplyScalar(has?n:d.dot(m.axis));else if(has)d.set(n,0,0);o.position.add(d);info='Taşı '+d.toArray().map(x=>x.toFixed(2)).join(', ')}
  else if(m.t=='rotate'){const dir=cam.getWorldDirection(V()).negate(),a=m.axis||dir;let g=Math.atan2(cy-ptr.y,ptr.x-cx)-Math.atan2(cy-m.y,m.x-cx);if(a.dot(dir)<0)g=-g;if(has)g=n*Math.PI/180;o.quaternion.premultiply(new THREE.Quaternion().setFromAxisAngle(a,g));info='Döndür '+(g*180/Math.PI).toFixed(1)+'°'}
  else{const k=has?n:Math.hypot(ptr.x-cx,ptr.y-cy)/Math.max(10,Math.hypot(m.x-cx,m.y-cy));if(m.axis)['x','y','z'].forEach(a=>{if(Math.abs(m.axis[a])>.5)o.scale[a]*=k});else o.scale.multiplyScalar(k);info='Ölçekle '+k.toFixed(2)}
  changed();st(info+'  |  X/Y/Z eksen, sayı yaz, tık/Enter onay, Esc iptal')}
function endModal(ok){const m=modal;if(!ok){m.o.position.copy(m.p);m.o.quaternion.copy(m.q);m.o.scale.copy(m.s);changed()}modal=null;orb.enabled=tc.enabled=true;done()}
addEventListener('pointermove',e=>{ptr={x:e.clientX,y:e.clientY};if(modal)runModal()});
let down=null;cv.addEventListener('contextmenu',e=>e.preventDefault());
view.addEventListener('pointerdown',e=>{if(e.target!=cv)return;document.activeElement?.blur();if(modal){e.stopPropagation();endModal(e.button==0);down=null}else down=e.button==0&&!tc.axis?{x:e.clientX,y:e.clientY}:null},true);
cv.addEventListener('pointerup',e=>{if(!down||tc.dragging||Math.hypot(e.clientX-down.x,e.clientY-down.y)>5)return;down=null;const r=cv.getBoundingClientRect(),rc=new THREE.Raycaster();rc.setFromCamera(new THREE.Vector2((e.clientX-r.left)/r.width*2-1,1-(e.clientY-r.top)/r.height*2),cam);
  if(!ed)return pickObj(rc.intersectObjects(root.children,false)[0]?.object||null,e.shiftKey||addMode);
  let hit=null;if(ed.kind=='f'){const h=rc.intersectObject(ed.pick)[0];if(h)hit=ed.tf[h.faceIndex]}else{let b=18;sel.userData.m.v.forEach((p,i)=>{const s=V(...p).applyMatrix4(sel.matrixWorld).project(cam),d=Math.hypot((s.x+1)/2*r.width+r.left-e.clientX,(1-s.y)/2*r.height+r.top-e.clientY)+s.z;if(d<b){b=d;hit=i}})}
  const had=ed.sel.has(hit);if(!e.shiftKey&&!addMode)ed.sel.clear();if(hit!=null)had?ed.sel.delete(hit):ed.sel.add(hit);drawEdit()});
// --- Animasyon
function camAt(f){const k=set.cam;let a=k[0],b=k.at(-1);for(const x of k){if(x.f<=f)a=x;if(x.f>=f){b=x;break}}let t=b.f>a.f?Math.max(0,Math.min(1,(f-a.f)/(b.f-a.f))):0;t=t*t*(3-2*t);
  const A=V(...a.p).sub(V(...a.t)),B=V(...b.p).sub(V(...b.t)),sa=new THREE.Spherical().setFromVector3(A),sb=new THREE.Spherical().setFromVector3(B);let d=sb.theta-sa.theta;d-=Math.round(d/6.28318)*6.28318;
  orb.target.set(...a.t).lerp(V(...b.t),t);cam.position.setFromSpherical(new THREE.Spherical(sa.radius*(sb.radius/sa.radius)**t,sa.phi+(sb.phi-sa.phi)*t,sa.theta+d*t)).add(orb.target);cam.fov=a.v+(b.v-a.v)*t;cam.updateProjectionMatrix();cam.lookAt(orb.target)}
// arayüze dokunmadan sahneyi verilen kareye getirir
function poseAt(f){const u=playing;playing=true;quiet=true;try{setFrame(f)}finally{playing=u;quiet=false}}
let quiet=false;
function setFrame(f){frame=Math.max(1,Math.min(set.len,f));if(set.camOn&&set.cam.length)camAt(frame);root.children.forEach(o=>{const k=o.userData.keys;if(!k.length)return;let a=k[0],b=k.at(-1);for(const x of k){if(x.f<=frame)a=x;if(x.f>=frame){b=x;break}}
  let t=b.f>a.f?(frame-a.f)/(b.f-a.f):0;t=Math.max(0,Math.min(1,t));if(!o.userData.lin)t=t*t*(3-2*t);o.position.fromArray(a.p).lerp(V(...b.p),t);o.quaternion.fromArray(a.q).slerp(new THREE.Quaternion(...b.q),t);o.scale.fromArray(a.s).lerp(V(...b.s),t)});if(quiet)return;tline();if(!playing)nums()}
function tline(){const f=Math.round(frame);$('fr').textContent=f+' / ';$('tl').innerHTML=(sel?sel.userData.keys.map(k=>`<u style="left:${(k.f-1)/(set.len-1)*100}%"></u>`).join(''):'')+set.cam.map(k=>`<u class="k" style="left:${(k.f-1)/(set.len-1)*100}%"></u>`).join('')+`<i style="left:${(frame-1)/(set.len-1)*100}%"></i>`}
const scrub=e=>{if(ed)endEdit();const r=$('tl').getBoundingClientRect();setFrame(Math.round((e.clientX-r.left)/r.width*(set.len-1))+1)};
$('tl').onpointerdown=e=>{$('tl').setPointerCapture(e.pointerId);scrub(e)};$('tl').onpointermove=e=>e.buttons&&scrub(e);
// --- Komutlar
const show=h=>{$('dc').innerHTML=h;$('dlg').showModal()};
function dl(data,n){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([data]));a.download=n;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5e3)}
let working=false,stopJob=false;
async function job(fn){if(working)return;working=true;stopJob=false;if(playing)A.play();const t0=performance.now();$('ro').innerHTML='<progress id="rp" max="1"></progress> <button data-a="stop">Durdur</button> <span id="rt"></span>';let last=0;
  const tick=async p=>{if(stopJob)throw new DOMException('Durduruldu','AbortError');const n=performance.now();if(n-last>120&&$('rp')){last=n;$('rp').value=p;const l=(n-t0)/p*(1-p)/1e3;$('rt').textContent='%'+Math.floor(p*100)+(p>.03?', kalan '+(l>90?Math.round(l/60)+' dk':Math.ceil(l)+' sn'):'');await new Promise(r=>setTimeout(r))}};
  try{await tick(1e-4);await fn(tick)}catch(e){$('ro').textContent=e.name=='AbortError'?'Durduruldu.':'Olmadı: '+e.message;console.warn(e)}finally{working=false}}
const A={undo:()=>go(-1),redo:()=>go(1),save:()=>dl(dump(),'sahne.json'),open:()=>$('file').click(),
  play(){playing=!playing;if(playing)endEdit();document.querySelector('[data-a=play]').textContent=playing?'❚❚':'▶';if(!playing)setFrame(Math.round(frame))},
  key(){if(!sel)return st('Önce nesne seç');const f=Math.round(frame);chosen().forEach(t=>{const k=t.userData.keys,o=pack(t),n={f,p:o.p,q:o.q,s:o.s},i=k.findIndex(x=>x.f==f);i<0?k.push(n):k[i]=n;k.sort((a,b)=>a.f-b.f)});tline();push()},
  unkey(){if(!sel)return;chosen().forEach(o=>o.userData.keys=o.userData.keys.filter(k=>k.f!=Math.round(frame)));tline();push()},
  render(){endEdit();const o=(l,a)=>a.map(([v,t])=>`<option value="${v}" ${String(set[l])==String(v)?'selected':''}>${t}</option>`).join(''),z=set.w+'x'+set.h,Z=[['1080x1920','1080×1920 dikey (Reels)'],['1920x1080','1920×1080 yatay'],['1080x1350','1080×1350 gönderi'],['1080x1080','1080×1080 kare'],['540x960','540×960 deneme'],['2160x3840','2160×3840 dikey 4K']];if(!Z.some(a=>a[0]==z))Z.push([z,z]);
    show(`<h3>Render al</h3><div class="rd"><label>Yöntem<select id="r1">${o('eng',[['hizli','Hızlı: yumuşak gölge, odak'],['gercek','Gerçekçi: ışığı izler (yavaş)']])}</select></label><label>Boyut<select id="r2">${Z.map(a=>`<option value="${a[0]}" ${a[0]==z?'selected':''}>${a[1]}</option>`).join('')}</select></label><label>Örnek sayısı<input id="r3" type="number" min="1" max="4000" value="${set.spp}"></label></div><p class="mut" id="r4"></p><p><button data-a="rstill" class="on">Bu kareyi çiz</button> <button data-a="ranim">Animasyonu video yap (${(set.len/set.fps).toFixed(1)} sn)</button></p><div id="ro"></div>`);
    const up=()=>{set.eng=$('r1').value;[set.w,set.h]=$('r2').value.split('x').map(Number);set.spp=Math.max(1,Math.min(4000,+$('r3').value||1));$('r4').textContent=set.eng=='gercek'?'Örnek arttıkça kumlanma azalır, süre uzar. Deneme için 50, son kare için 300 ve üstü iyi olur. Ekran kartı önemli.':'8 deneme, 24 iyi, 64 çok temiz.'};$('r1').onchange=()=>{$('r3').value=$('r1').value=='gercek'?150:24;up()};$('r2').onchange=$('r3').onchange=up;up()},
  rstill:()=>job(async tick=>{const f=frame,c=await C.shot(f,set.w,set.h,{tick:p=>tick(p)});setFrame(f);const b=await new Promise(r=>c.toBlob(r,'image/png')),u=URL.createObjectURL(b);$('ro').innerHTML=`<img alt="Render" src="${u}"><p><a style="color:#ff9040" download="render.png" href="${u}">PNG indir</a></p>`}),
  ranim:()=>job(async tick=>{const f0=frame,n=set.len,c=document.createElement('canvas');c.width=set.w;c.height=set.h;const e=await encoder(c,{fps:set.fps,bitrate:set.w*set.h*set.fps*.22});let blob;
    try{for(let i=0;i<n;i++){await C.shot(i+1,set.w,set.h,{to:c,tick:p=>tick((i+p)/n)});await e.add(i);await tick((i+1)/n)}blob=await e.finish()}catch(x){await e.cancel().catch(()=>{});throw x}finally{setFrame(f0)}
    const u=URL.createObjectURL(blob),n1='animasyon.'+e.ext;$('ro').innerHTML=`<video controls loop autoplay muted playsinline src="${u}"></video><p><a style="color:#ff9040" download="${n1}" href="${u}">Videoyu indir</a> <button id="tok">Kurguya ekle</button></p>`;$('tok').onclick=async()=>{$('dlg').close();mode3(true);await K.addFile(new File([blob],n1,{type:blob.type}),true)}}),
  stop(){stopJob=true},
  ckey(){const f=Math.round(frame),k={f,p:cam.position.toArray(),t:orb.target.toArray(),v:cam.fov},i=set.cam.findIndex(x=>x.f==f);i<0?set.cam.push(k):set.cam[i]=k;set.cam.sort((a,b)=>a.f-b.f);tline();push();ui();st('Kamera anahtarı: '+f+'. kare. Kareyi değiştir, görüşü ayarla, tekrar bas.')},
  cunkey(){const f=Math.round(frame);set.cam=set.cam.filter(k=>k.f!=f);tline();push();ui()},ccl(){set.cam=[];tline();push();ui()},
  pobj(){pane='nesne';ui()},pset(){pane='sahne';ui()},hdr:()=>$('file3').click(),img:()=>$('file4').click(),
  help:()=>show('<table>'+[['G / R / S','Taşı / döndür / ölçekle'],['X Y Z, sonra sayı','Eksene kilitle, kesin değer'],['Tab','Düzenleme modu'],['1 / 3','Köşe / yüz seçimi'],['Shift+tık, A','Çoklu seçim, tümü'],['E / I','Extrude / inset'],['X, Delete','Sil'],['Shift+D','Çoğalt'],['K, Boşluk','Anahtar kare, oynat'],['Ctrl+Z / Ctrl+Y','Geri / ileri'],['F','Seçime odaklan'],['C','Kamera anahtarı koy'],['Fare','Sol: döndür, sağ: kaydır, tekerlek: yakınlaş']].map(r=>`<tr><td><b>${r[0]}</b><td>${r[1]}`).join('')+'</table>'),
  dup(){if(!sel||ed)return;const n=chosen().map(src=>{const r=JSON.parse(JSON.stringify(pack(src)));r.name=uniq(r.name.replace(/\.\d+$/,''));r.p[0]+=.5;r.keys.forEach(k=>k.p[0]+=.5);return make(r)});shade();select(n[0]);multi=new Set(n.slice(1));push();ui()},
  del(){if(ed)return ed.sel.size&&topo(m=>{const f=m.f.filter((q,i)=>ed.kind=='f'?!ed.sel.has(i):!q.some(a=>ed.sel.has(a)));if(!f.length)return st('Son yüz silinemez');m.f=f;compact(m);ed.sel.clear()});if(sel){const l=chosen();select(null);l.forEach(o=>{o.geometry.dispose();root.remove(o)});push();ui()}},
  ext:()=>doExtrude(false),ins(){if(!ed||ed.kind!='f'||!ed.sel.size)return st('Inset için yüz seç');topo(m=>inset(m,ed.sel))},
  sub:()=>topo(()=>{sel.userData.m=subdivide(sel.userData.m,false);ed.sel.clear()}),
  multi(){addMode=!addMode;ui()},imp:()=>$('file2').click(),
  all(){if(!ed){const a=root.children,f=chosen().length==a.length,s=sel||a[0]||null;select(f?null:s);if(!f)multi=new Set(a.filter(o=>o!=s));return ui()}const m=sel.userData.m,n=(ed.kind=='v'?m.v:m.f).length,f=ed.sel.size==n;ed.sel=new Set(f?[]:Array(n).keys());drawEdit()},
  kv(){ed.kind='v';ed.sel.clear();drawEdit();ui()},kf(){ed.kind='f';ed.sel.clear();drawEdit();ui()},
  translate(){tool='translate';tc.setMode(tool);ui()},rotate(){tool='rotate';tc.setMode(tool);ui()},scale(){tool='scale';tc.setMode(tool);ui()}};
const toggle=()=>ed?endEdit():startEdit();
document.addEventListener('click',e=>{const a=e.target.closest('[data-a]');if(a){A[a.dataset.a]();a.blur()}});$('mode').onclick=toggle;
$('add').innerHTML+=[...Object.keys(prims),'Işık'].map(n=>`<option>${n}</option>`).join('');$('add').onchange=e=>{add(e.target.value);e.target.value='';e.target.blur()};
$('shade').onchange=e=>{shade();e.target.blur()};
$('file').onchange=async e=>{const f=e.target.files[0];if(f)try{load(await f.text());push()}catch{show('<p>Bu dosya bir Blendy sahnesi değil.</p>')}e.target.value=''};
async function bring(f){st('Yükleniyor: '+f.name);try{const{objs,scaled}=await importModel(f);endEdit();const n=objs.map(r=>{r.name=uniq(r.name);return make(r)});shade();select(n[0]);multi=new Set(n.slice(1));push();ui();
  const c=new THREE.Box3();n.forEach(o=>c.expandByObject(o));const S=c.getBoundingSphere(new THREE.Sphere()),d=cam.position.clone().sub(orb.target).normalize();orb.target.copy(S.center);cam.position.copy(S.center).addScaledVector(d,Math.max(1,S.radius*3.2));st(n.length+' nesne içe aktarıldı'+(scaled?' (boyut 4 birime ölçeklendi)':''))}
  catch(e){show('<p>İçe aktarılamadı: '+esc(e.message)+'</p><p>GLTF için tek dosyalık .glb kullan; Draco sıkıştırması desteklenmiyor.</p>')}}
$('file2').onchange=async e=>{for(const f of [...e.target.files])await bring(f);e.target.value=''};
view.addEventListener('dragover',e=>e.preventDefault());view.addEventListener('drop',async e=>{e.preventDefault();for(const f of [...e.dataTransfer.files])await bring(f)});
$('exp').onchange=async e=>{const t=e.target.value;e.target.value='';endEdit();const g=new THREE.Group();root.children.forEach(o=>{if(o.userData.light)return;const c=new THREE.Mesh(o.geometry,o.userData.M);c.name=o.name;c.position.copy(o.position);c.quaternion.copy(o.quaternion);c.scale.copy(o.scale);g.add(c)});g.updateMatrixWorld(true);
  if(t=='GLB')dl(await new GLTFExporter().parseAsync(g,{binary:true}),'sahne.glb');if(t=='OBJ')dl(new OBJExporter().parse(g),'sahne.obj');if(t=='STL')dl(new STLExporter().parse(g,{binary:true}),'sahne.stl')};
addEventListener('keydown',e=>{if(studioOn||working||$('dlg').open||/INPUT|SELECT|TEXTAREA/.test(e.target.tagName))return;const k=e.key.toLowerCase(),c=e.ctrlKey||e.metaKey;
  if(modal){e.preventDefault();if(k=='escape')endModal(false);else if(k=='enter')endModal(true);else{if('xyz'.includes(k)){const a=V(+(k=='x'),+(k=='y'),+(k=='z'));modal.axis=modal.axis?.equals(a)?null:a}else if(/^[\d.-]$/.test(k))modal.num+=k;else if(k=='backspace')modal.num=modal.num.slice(0,-1);runModal()}return}
  if(c){if(k=='z'){e.preventDefault();go(e.shiftKey?1:-1)}else if(k=='y'){e.preventDefault();go(1)}else if(k=='s'){e.preventDefault();A.save()}return}
  const f={tab:toggle,g:()=>startModal('translate'),r:()=>startModal('rotate'),s:()=>startModal('scale'),e:()=>doExtrude(true),i:A.ins,x:A.del,delete:A.del,a:A.all,k:A.key,c:A.ckey,' ':A.play,f12:A.render,1:()=>ed&&A.kv(),3:()=>ed&&A.kf(),d:()=>e.shiftKey&&A.dup(),f(){const o=tgt();if(o)orb.target.copy(o.position)}}[k];if(f){e.preventDefault();f()}});
// --- Arayüz
const esc=s=>String(s).replace(/[&<>"]/g,c=>'&#'+c.charCodeAt()+';');
function ui(){$('mode').classList.toggle('on',!!ed);const b=(a,t,on)=>`<button data-a="${a}" class="${on?'on':''}">${t}</button>`;
  $('tools').innerHTML=b('translate','Taşı',tool=='translate')+b('rotate','Döndür',tool=='rotate')+b('scale','Ölçekle',tool=='scale')+(ed?b('kv','Köşe',ed.kind=='v')+b('kf','Yüz',ed.kind=='f')+b('ext','Extrude')+b('ins','Inset')+b('sub','Böl'):b('dup','Çoğalt'))+b('all','Tümü')+b('multi','Çoklu',addMode)+b('del','Sil');
  $('ol').innerHTML=root.children.map((o,i)=>`<div data-i="${i}" class="${o==sel?'on':multi.has(o)?'also':''}"><span>${esc(o.name)}</span><span>${o.userData.light?'ışık':o.userData.m.f.length+' yüz'}</span></div>`).join('')||'<div>Sahne boş</div>';
  st(ed?'Düzenleme: tıkla seç, E extrude, I inset, G taşı':sel?(multi.size?multi.size+1+' nesne':sel.name)+' seçili. G taşı, R döndür, S ölçekle, Tab düzenle':'Bir nesneye tıkla veya + Ekle');
  document.querySelectorAll('#pt button').forEach(b=>b.classList.toggle('on',b.dataset.a==(pane=='sahne'?'pset':'pobj')));tline();if(pane=='sahne')return scenePane();if(!sel)return $('pr').innerHTML='<p class="mut">Nesne seçili değil.</p>';const d=sel.userData,a=d.mat,row=(l,h)=>`<div class="r"><span>${l}</span>${h}</div>`,tri=p=>[0,1,2].map(i=>`<input type="number" step="0.1" data-t="${p}${i}" aria-label="${p}${i}">`).join(''),rg=(p,mx,s=.01,mn=0)=>`<input class="w" type="range" min="${mn}" max="${mx}" step="${s}" data-p="${p}" value="${p.split('.').reduce((o,k)=>o[k],d)??(/tscale|bump/.test(p)?1:0)}">`,ck=(p,v)=>`<input type="checkbox" data-p="${p}" ${v?'checked':''}>`;
  $('pr').innerHTML='<h3>Dönüşüm</h3>'+row('Ad',`<input class="w" id="nm" value="${esc(sel.name)}">`)+row('Konum',tri('p'))+row('Dönüş °',tri('r'))+row('Ölçek',tri('s'))+'<h3>Malzeme</h3>'+row('Renk',`<input class="w" type="color" data-p="mat.color" value="${esc(a.color)}">`)+(d.light?row('Güç',rg('mat.power',200,1)):row('Pürüz',rg('mat.rough',1))+row('Metal',rg('mat.metal',1))+row('Işıma',rg('mat.emit',5))+row('Opaklık',rg('mat.alpha',1))+row('Doku',`<select class="w" data-p="mat.tex">${texNames.map(n=>`<option ${n==(a.tex||'Yok')?'selected':''}>${n}</option>`).join('')}</select>`)+(a.tex=='Dosya'?row('',`<button class="w" data-a="img">Resim seç</button>`):'')+(a.tex&&a.tex!='Yok'?row('Doku ölçeği',rg('mat.tscale',6,.05,.1))+row('Kabartma',rg('mat.bump',3)):'')+row('Vernik',rg('mat.coat',1))+row('Cam',rg('mat.glass',1))+'<h3>Modifier</h3>'+row('Kenar yuvarla',rg('mod.bevel',.3,.005))+row('Yumuşak',ck('smooth',d.smooth))+row('Subdivision',rg('mod.subdiv',3,1))+row('Ayna X',ck('mod.mirror',d.mod.mirror))+row('Dizi adedi',rg('mod.array',12,1,1))+row('Dizi aralığı',rg('mod.gap',6,.1)))+'<h3>Animasyon</h3>'+row('Sabit hız',ck('lin',d.lin));nums()}
function scenePane(){const row=(l,h)=>`<div class="r"><span>${l}</span>${h}</div>`,rg=(p,a,b,s)=>`<input class="w" type="range" min="${a}" max="${b}" step="${s}" data-g="${p}" value="${set[p]}">`,sl=(p,o)=>`<select class="w" data-g="${p}">${o.map(([v,t])=>`<option value="${v}" ${set[p]==v?'selected':''}>${t}</option>`).join('')}</select>`,cl=p=>`<input class="w" type="color" data-g="${p}" value="${set[p]}">`;
  $('pr').innerHTML='<h3>Işık ortamı</h3>'+row('Ortam',sl('env',envNames.map(n=>[n,n=='Dosya'?'HDR / 360° resim':n])))+(set.env=='Dosya'?row('',`<button class="w" data-a="hdr">Dosya seç (.hdr, .jpg)</button>`):'')+row('Parlaklık',rg('envI',0,3,.01))+row('Döndür °',rg('envR',0,360,1))+row('Arka plan',sl('bg',[['renk','Düz renk'],['ortam','Ortam görünsün']]))+(set.bg=='renk'?row('Renk',cl('bgC')):row('Bulanıklık',rg('bgB',0,1,.01)))
    +'<h3>Güneş</h3>'+row('Güç',rg('sun',0,8,.05))+row('Renk',cl('sunC'))+row('Yön °',rg('sunA',0,360,1))+row('Yükseklik °',rg('sunE',3,89,1))+row('Gölge yumuş.',rg('soft',0,12,.1))
    +'<h3>Kamera</h3>'+row('Görüş açısı',rg('fov',10,90,1))+row('Odak bulanık.',rg('dof',0,.4,.002))+row('Odak uzaklığı',rg('foc',0,40,.1))+'<p class="mut">0 = bakılan noktaya odaklan (F ile nesneyi ortala). Bulanıklık render alınca görünür.</p>'+row('Pozlama',rg('exp',.2,3,.01))+row('Parlama',rg('bloom',0,1.5,.01))+row('Köşe gölgesi',rg('ao',0,1,.01))+row('Hareket bul.',rg('blur',0,1,.01))
    +'<h3>Kamera yolu</h3>'+row('Kullan',`<input type="checkbox" data-g="camOn" ${set.camOn?'checked':''}>`)+`<p class="bt"><button data-a="ckey">◆ Anahtar koy (C)</button><button data-a="cunkey">Bu karedekini sil</button><button data-a="ccl">Temizle</button></p><p class="mut">${set.cam.length?set.cam.length+' anahtar: '+set.cam.map(k=>k.f).join(', '):'Anahtar yok. Kareyi seç, görüşü ayarla, C bas.'}</p>`
    +'<h3>Süre</h3>'+row('Kare / sn',sl('fps',[[24,24],[25,25],[30,30],[60,60]]))}

function nums(){if(!sel)return;const e=new THREE.Euler().setFromQuaternion(sel.quaternion),v={p:sel.position.toArray(),r:[e.x,e.y,e.z].map(x=>x*180/Math.PI),s:sel.scale.toArray()};document.querySelectorAll('#pr [data-t]').forEach(i=>{if(i!=document.activeElement)i.value=+v[i.dataset.t[0]][i.dataset.t[1]].toFixed(3)})}
$('ol').onclick=e=>{const i=e.target.closest('[data-i]');if(i){endEdit();pickObj(root.children[i.dataset.i],e.shiftKey||e.ctrlKey||addMode)}};
$('pr').oninput=e=>{const i=e.target,g=i.dataset.g;if(g){if(g=='envR'){set.sunA=((set.sunA+ +i.value-set.envR)%360+360)%360;const q=$('pr').querySelector('[data-g=sunA]');if(q)q.value=set.sunA}set[g]=i.type=='checkbox'?i.checked:i.type=='range'||g=='fps'?+i.value:i.value;if(g=='env'){set.envR=0;const s=envSun(i.value);if(s)[set.sun,set.sunC,set.sunA,set.sunE]=s;else if(i.value=='Nötr')for(const k of ['sun','sunC','sunA','sunE'])set[k]=DEF[k];set.envI=i.value=='Nötr'?.5:1;set.bg=/Nötr|Stüdyo|Atölye/.test(i.value)?'renk':'ortam'}shade();return}
  if(i.id=='nm'){sel.name=i.value;return}
  if(i.dataset.t){const v=[...document.querySelectorAll(`[data-t^=${i.dataset.t[0]}]`)].map(x=>+x.value||0);({p:()=>sel.position.fromArray(v),r:()=>sel.rotation.set(...v.map(x=>x*Math.PI/180)),s:()=>sel.scale.fromArray(v)})[i.dataset.t[0]]()}
  else{const p=i.dataset.p.split('.'),l=p.pop(),o=p.reduce((o,k)=>o[k],sel.userData);o[l]=i.type=='checkbox'?i.checked:i.type=='range'?+i.value:i.value;if(p[0]!='mat'||l=='tscale')rebuild(sel);if(l=='lin')setFrame(frame);shade()}if(ed)drawEdit()};
$('pr').onchange=()=>{push();ui()};
$('fl').onchange=e=>{set.len=Math.max(2,Math.min(3600,Math.round(+e.target.value)||120));e.target.value=set.len;setFrame(Math.min(frame,set.len));push()};
$('file3').onchange=async e=>{const f=e.target.files[0];e.target.value='';if(!f)return;try{await C.setHdr(f,f.name);set.env='Dosya';set.bg='ortam';await put('hdr',{blob:f,name:f.name}).catch(()=>{});shade();push();ui()}catch(x){show('<p>Bu dosya ortam ışığı olarak açılamadı.</p>')}};
$('file4').onchange=async e=>{const f=e.target.files[0];e.target.value='';if(!f||!sel)return;try{const b=await createImageBitmap(f),k=Math.min(1,1024/Math.max(b.width,b.height)),c=document.createElement('canvas');c.width=b.width*k;c.height=b.height*k;c.getContext('2d').drawImage(b,0,0,c.width,c.height);chosen().forEach(o=>{o.userData.mat.tex='Dosya';o.userData.mat.img=c.toDataURL('image/jpeg',.88)});shade();push();ui()}catch{show('<p>Resim açılamadı.</p>')}};
addEventListener('doku',()=>shade());
new ResizeObserver(()=>{const w=view.clientWidth,h=view.clientHeight;if(!w||!h||C.busy)return;R.setSize(w,h);cam.aspect=w/h;cam.updateProjectionMatrix()}).observe(view);
let last=0;R.setAnimationLoop(t=>{const dt=Math.min(.1,(t-last)/1e3);last=t;if(studioOn||working||C.busy)return;if(playing)setFrame(frame+dt*set.fps>set.len?1:frame+dt*set.fps);if(!(playing&&set.camOn&&set.cam.length))orb.update();box.visible=!!sel&&!ed;if(box.visible)box.setFromObject(sel);const ex=ed?[]:[...multi];while(boxes.length<ex.length){const b=new THREE.BoxHelper(sel,'#c05a20');boxes.push(b);help.add(b)}boxes.forEach((b,i)=>{b.visible=i<ex.length;if(b.visible)b.setFromObject(ex[i])});if(!$('dlg').open)R.render(scene,cam)});
let ok=false;try{if(localStorage.blendy){load(localStorage.blendy);ok=root.children.length>0}}catch{}
if(!ok){const f=add('Düzlem');f.scale.set(6,1,6);f.userData.mat.color='#59636e';const h=add('Halka');h.position.set(-2.6,.35,.8);Object.assign(h.userData.mat,{color:'#e0a030',metal:1,rough:.25});add('Işık').position.set(-3,3.5,3);const c=add('Küp');c.userData.mat.color='#e2622b';shade();select(c);hist=[];hi=-1}
push();ui();
C.restore().then(()=>{if(set.env=='Dosya')shade()});
// --- Kurgu bölümü
const K=studio({frame3:(t,w,h,to,q)=>{const f=1+((t*set.fps)%set.len+set.len)%set.len;return q?C.shot(f,w,h,{to,eng:q.eng,spp:q.spp}):C.quick(f,w,h,to)},len3:()=>set.len/set.fps,show,saveBlob});
function mode3(on){if(working||K.busy())return;studioOn=on;if(on){endEdit();if(playing)A.play()}else setFrame(frame);document.body.classList.toggle('kg',on);$('m3').classList.toggle('on',!on);$('mk').classList.toggle('on',on);K.active(on)}
$('dlg').addEventListener('close',()=>{if(working)stopJob=true});
$('m3').onclick=()=>mode3(false);$('mk').onclick=()=>mode3(true);
