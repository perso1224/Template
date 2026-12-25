import * as THREE from 'three';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
import {OBJLoader} from 'three/examples/jsm/loaders/OBJLoader.js';
import {STLLoader} from 'three/examples/jsm/loaders/STLLoader.js';
// Dosyayı Blendy kayıtlarına çevirir; aynı konumdaki köşeler birleştirilir
export async function importModel(file){
  const ext=file.name.split('.').pop().toLowerCase(),base=file.name.replace(/\.[^.]+$/,'');let g;
  if(ext=='obj')g=new OBJLoader().parse(await file.text());
  else if(ext=='stl')g=new THREE.Mesh(new STLLoader().parse(await file.arrayBuffer()));
  else if(ext=='glb'||ext=='gltf')g=(await new GLTFLoader().parseAsync(await file.arrayBuffer(),'')).scene;
  else throw Error('desteklenmeyen dosya türü');
  g.updateMatrixWorld(true);const out=[],all=new THREE.Box3();
  g.traverse(o=>{if(!o.isMesh)return;const G=o.geometry,P=G.attributes.position,N=G.attributes.normal,ix=G.index,n=ix?ix.count:P.count;
    const seen=new Map(),norm=new Set(),v=[],f=[],p=new THREE.Vector3(),flip=o.matrixWorld.determinant()<0,at=i=>{const k=ix?ix.getX(i):i;p.fromBufferAttribute(P,k).applyMatrix4(o.matrixWorld);
      const key=[p.x,p.y,p.z].map(x=>x.toFixed(5)).join();if(N)norm.add(key+'|'+[N.getX(k),N.getY(k),N.getZ(k)].map(x=>x.toFixed(1)).join());if(!seen.has(key)){seen.set(key,v.length);v.push(p.toArray());all.expandByPoint(p)}return seen.get(key)};
    for(let i=0;i+2<n;i+=3){const a=at(i),b=at(i+1),c=at(i+2);if(a!=b&&b!=c&&a!=c)f.push(flip?[a,c,b]:[a,b,c])}
    if(!f.length)return;const M=Array.isArray(o.material)?o.material[0]:o.material;
    out.push({name:o.name||base,m:{v,f},smooth:!!N&&norm.size<v.length*1.3,color:'#'+(M?.color||new THREE.Color('#c8c8c8')).getHexString(),rough:M?.roughness??.5,metal:M?.metalness??0,alpha:M?.opacity??1})});
  if(!out.length)throw Error('dosyada ağ bulunamadı');
  const sz=all.getSize(new THREE.Vector3()),mx=Math.max(sz.x,sz.y,sz.z),k=mx>20||mx<.05?4/mx:1;
  return{scaled:k!=1,objs:out.map(r=>{const c=new THREE.Box3().setFromPoints(r.m.v.map(p=>new THREE.Vector3(...p))).getCenter(new THREE.Vector3());
    r.m.v=r.m.v.map(p=>[(p[0]-c.x)*k,(p[1]-c.y)*k,(p[2]-c.z)*k]);
    return{name:r.name,p:c.multiplyScalar(k).toArray(),q:[0,0,0,1],s:[1,1,1],m:r.m,smooth:r.smooth,mod:{subdiv:0,mirror:false,array:1,gap:2.5},mat:{color:r.color,rough:r.rough,metal:r.metal,emit:0,alpha:r.alpha,power:30}}})}}
