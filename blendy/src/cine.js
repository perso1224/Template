// Son render: "hızlı" (çok örnekli: yumuşak gölge, odak ve hareket bulanıklığı) ve "gerçekçi" (ışığı gerçekten izler)
import * as THREE from 'three';
import {UnrealBloomPass} from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import {FullScreenQuad} from 'three/examples/jsm/postprocessing/Pass.js';
import {RoomEnvironment} from 'three/examples/jsm/environments/RoomEnvironment.js';
import {HDRLoader} from 'three/examples/jsm/loaders/HDRLoader.js';
import {WebGLPathTracer,PhysicalCamera,ShapedAreaLight,DenoiseMaterial} from 'three-gpu-pathtracer';
import {envTexture,equi} from './look.js';
import {get} from './db.js';
export const DEF={len:120,fps:24,env:'Nötr',envI:.5,envR:0,sun:2,sunC:'#ffffff',sunA:50.2,sunE:52,soft:2,exp:1,bg:'renk',bgC:'#393939',bgB:0,bloom:0,ao:.8,fov:45,dof:0,foc:0,blur:.5,w:1080,h:1920,spp:24,eng:'hizli',camOn:true,cam:[]};
const D=Math.PI/180,v3=()=>new THREE.Vector3();
export function cine({R,scene,root,help,cam,orb,sun,cfg,pose}){
  const pm=new THREE.PMREMGenerator(R),env0=pm.fromScene(new RoomEnvironment(),.04).texture,cache={};let hdr=null,envNow=null;
  const sunDir=()=>v3().set(Math.cos(cfg().sunE*D)*Math.sin(cfg().sunA*D),Math.sin(cfg().sunE*D),Math.cos(cfg().sunE*D)*Math.cos(cfg().sunA*D));
  const equirect=()=>cfg().env=='Dosya'?hdr:envTexture(cfg().env);
  function apply(){const c=cfg(),e=equirect();if(envNow!=(e||env0)){envNow=e||env0;scene.environment=e?(cache[e.uuid]??=pm.fromEquirectangular(e).texture):env0}
    scene.environmentIntensity=c.envI;scene.environmentRotation.y=c.envR*D;sun.intensity=c.sun;sun.color.set(c.sunC);sun.position.copy(sunDir()).multiplyScalar(12.7);
    if(c.bg=='ortam'&&e){scene.background=e;scene.backgroundBlurriness=c.bgB;scene.backgroundIntensity=c.envI;scene.backgroundRotation.y=c.envR*D}else{if(!scene.background?.isColor)scene.background=new THREE.Color();scene.background.set(c.bgC);scene.backgroundIntensity=1}
    R.toneMappingExposure=c.exp;if(cam.fov!=c.fov&&!(c.camOn&&c.cam.length)){cam.fov=c.fov;cam.updateProjectionMatrix()}}
  async function setHdr(blob,name){const u=URL.createObjectURL(blob);try{hdr=equi(/\.hdr$/i.test(name)?await new HDRLoader().setDataType(THREE.FloatType).loadAsync(u):await picture(u))}finally{URL.revokeObjectURL(u)}envNow=null;apply()}
  async function picture(u){const t=await new THREE.TextureLoader().loadAsync(u),i=t.image,w=Math.min(2048,i.width),h=w/2,c=document.createElement('canvas');c.width=w;c.height=h;const g=c.getContext('2d');g.translate(0,h);g.scale(1,-1);g.drawImage(i,0,0,w,h);const p=g.getImageData(0,0,w,h).data,f=new Float32Array(w*h*4);
    for(let k=0;k<p.length;k++)f[k]=k%4==3?1:Math.pow(p[k]/255,2.2)*(p[k]>250?4:1);return new THREE.DataTexture(f,w,h,THREE.RGBAFormat,THREE.FloatType)}
  const restore=async()=>{const b=await get('hdr').catch(()=>null);if(b)await setHdr(b.blob,b.name)};
  // --- ortak: boyut değiştir, bitince geri al
  const fr={w:0,h:0};let busy=false;
  function hold(w,h){const z=R.getSize(new THREE.Vector2()),pr=R.getPixelRatio(),as=cam.aspect,vis=help.visible,L=root.children.filter(o=>o.userData.light),old=L.map(o=>o.material.visible);busy=true;
    R.setPixelRatio(1);R.setSize(w,h,false);cam.aspect=w/h;cam.updateProjectionMatrix();help.visible=false;L.forEach(o=>o.material.visible=false);
    return()=>{R.setPixelRatio(pr);R.setSize(z.x,z.y);cam.aspect=as;cam.clearViewOffset();cam.updateProjectionMatrix();help.visible=vis;L.forEach((o,i)=>o.material.visible=old[i]);busy=false}}
  const focus=()=>cfg().foc>0?cfg().foc:cam.position.distanceTo(orb.target);
  const add=new THREE.ShaderMaterial({uniforms:{t:{value:null},k:{value:1},z:{value:null},ao:{value:0},sd:{value:0},P:{value:new THREE.Matrix4()},I:{value:new THREE.Matrix4()}},vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}',fragmentShader:`varying vec2 u;uniform sampler2D t,z;uniform float k,ao,sd;uniform mat4 P,I;
vec3 vp(vec2 q){vec4 p=I*vec4(vec3(q,texture2D(z,q).r)*2.-1.,1.);return p.xyz/p.w;}float h(vec3 p){return fract(sin(dot(p,vec3(12.9898,78.233,37.719)))*43758.5453);}
void main(){vec3 c=min(texture2D(t,u).rgb,vec3(60.));if(ao>0.&&texture2D(z,u).r<1.){vec2 e=1./vec2(textureSize(z,0));vec3 p=vp(u),a=vp(u+vec2(e.x,0.))-p,b=p-vp(u-vec2(e.x,0.)),d=vp(u+vec2(0.,e.y))-p,f=p-vp(u-vec2(0.,e.y)),n=normalize(cross(abs(a.z)<abs(b.z)?a:b,abs(d.z)<abs(f.z)?d:f));float o=0.,r=.55;
for(int i=0;i<8;i++){vec3 s=vec3(gl_FragCoord.xy,sd+float(i)*7.);float y=h(s)*2.-1.,q=h(s+3.1)*6.2832,m=sqrt(1.-y*y);vec3 v=normalize(n*1.001+vec3(m*cos(q),m*sin(q),y))*r*(.05+.95*h(s+5.7));vec3 w=p+n*(.004-.002*p.z)+v;vec4 g=P*vec4(w,1.);vec2 l=g.xy/g.w*.5+.5;if(l.x<0.||l.y<0.||l.x>1.||l.y>1.)continue;float j=vp(l).z-w.z;if(j>0.)o+=smoothstep(1.,0.,j/(r*2.));}c*=1.-ao*o/8.;}gl_FragColor=vec4(c*k,k);}`,blending:THREE.CustomBlending,blendEquation:THREE.AddEquation,blendSrc:THREE.OneFactor,blendDst:THREE.OneFactor,depthTest:false,depthWrite:false});
  const outM=new THREE.ShaderMaterial({uniforms:{t:{value:null}},vertexShader:add.vertexShader,fragmentShader:'varying vec2 u;uniform sampler2D t;void main(){gl_FragColor=vec4(texture2D(t,u).rgb,1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}',depthTest:false,depthWrite:false});
  const qa=new FullScreenQuad(add),qo=new FullScreenQuad(outM);let kit=null;
  function tools(w,h){if(kit&&kit.w==w&&kit.h==h)return kit;if(kit){kit.acc.dispose();kit.one.dispose();kit.one.depthTexture.dispose();kit.bl.dispose()}
    const o={type:THREE.HalfFloatType},one=new THREE.WebGLRenderTarget(w,h,{...o,depthTexture:new THREE.DepthTexture(w,h,THREE.UnsignedIntType)}),bl=new UnrealBloomPass(new THREE.Vector2(w,h),0,.5,1);return kit={w,h,one,bl,acc:new THREE.WebGLRenderTarget(w,h,{...o,depthBuffer:false})}}
  const rad=(i,b)=>{let f=1,r=0;while(i){f/=b;r+=f*(i%b);i=i/b|0}return r},disk=(a,b)=>{const r=Math.sqrt(a),t=b*2*Math.PI;return[r*Math.cos(t),r*Math.sin(t)]};
  // f: kare numarası (kesirli olabilir). Sonuç R tuvalinde kalır.
  function fast(f,w,h,n){const c=cfg(),k=tools(w,h),S=sunDir(),sx=v3().crossVectors(S,Math.abs(S.y)>.95?v3().set(1,0,0):v3().set(0,1,0)).normalize(),sy=v3().crossVectors(sx,S),lt=root.children.filter(o=>o.userData.light).map(o=>o.children[0]);
    const U=add.uniforms;R.setRenderTarget(k.acc);R.setClearColor(0,0);R.clear();const ac=R.autoClear;
    const p0=v3(),t0=v3(),r=v3(),u=v3();
    for(let i=0;i<n;i++){if(c.blur>0||i==0)pose(f+(n>1?c.blur*((i+rad(i,7))/n-.5):0));if(i==0||c.blur>0){p0.copy(cam.position);t0.copy(cam.getWorldDirection(v3())).multiplyScalar(focus()).add(p0)}
      const a=disk(rad(i,2),rad(i,3)),b=disk(rad(i+1,5),rad(i+1,2));if(n>1)cam.setViewOffset(w,h,rad(i+1,2)-.5,rad(i+1,3)-.5,w,h);
      const q0=cam.quaternion.clone();if(c.dof>0&&n>1){cam.updateMatrixWorld();r.setFromMatrixColumn(cam.matrixWorld,0);u.setFromMatrixColumn(cam.matrixWorld,1);cam.position.copy(p0).addScaledVector(r,a[0]*c.dof).addScaledVector(u,a[1]*c.dof);cam.up.copy(u);cam.lookAt(t0);cam.up.set(0,1,0)}
      if(n>1){const z=12.7*Math.tan(c.soft*D);sun.position.copy(S).multiplyScalar(12.7).addScaledVector(sx,b[0]*z).addScaledVector(sy,b[1]*z);lt.forEach(l=>l.position.set(b[0]*.12,a[1]*.12,b[1]*.12))}
      cam.updateMatrixWorld();R.setRenderTarget(k.one);R.render(scene,cam);U.z.value=k.one.depthTexture;U.ao.value=c.ao;U.sd.value=i*1.37;U.P.value.copy(cam.projectionMatrix);U.I.value.copy(cam.projectionMatrixInverse);cam.position.copy(p0);cam.quaternion.copy(q0);U.t.value=k.one.texture;U.k.value=1/n;R.setRenderTarget(k.acc);R.autoClear=false;qa.render(R);R.autoClear=ac}
    lt.forEach(l=>l.position.set(0,0,0));sun.position.copy(S).multiplyScalar(12.7);cam.clearViewOffset();finish(k)}
  function finish(k){const b=cfg().bloom;if(b>0){k.bl.strength=b;k.bl.render(R,null,k.acc,0,false)}R.setRenderTarget(null);outM.uniforms.t.value=k.acc.texture;qo.render(R)}
  let pt=null,dq=null,roomCube=null;
  async function real(f,w,h,n,tick){const c=cfg();pose(f);
    if(!pt){pt=new WebGLPathTracer(R);pt.renderDelay=0;pt.minSamples=0;pt.fadeDuration=0;pt.rasterizeScene=false;pt.renderToCanvas=false;pt.filterGlossyFactor=.5;pt.bounces=6;pt.transmissiveBounces=8;dq=new FullScreenQuad(new DenoiseMaterial())}
    const t=Math.max(1,Math.ceil(w*h/1.1e6));pt.tiles.set(t,t);
    const s=new THREE.Scene();let e=equirect();if(!e){if(!roomCube){const rt=new THREE.WebGLCubeRenderTarget(256,{type:THREE.HalfFloatType}),cc=new THREE.CubeCamera(.1,100,rt);cc.update(R,new RoomEnvironment());roomCube=rt.texture}e=roomCube}
    s.environment=e;s.environmentIntensity=c.envI;s.environmentRotation.y=c.envR*D;if(c.bg=='ortam'&&equirect()){s.background=e;s.backgroundBlurriness=c.bgB;s.backgroundIntensity=c.envI;s.backgroundRotation.y=c.envR*D}else s.background=new THREE.Color(c.bgC);
    root.updateMatrixWorld(true);root.children.forEach(o=>{if(o.userData.light){const l=new THREE.PointLight(o.userData.mat.color,o.userData.mat.power);l.position.copy(o.position);s.add(l)}else{const m=new THREE.Mesh(o.geometry,o.userData.M);m.matrixAutoUpdate=false;m.matrix.copy(o.matrixWorld);s.add(m)}});
    if(c.sun>0){const d=150,z=2*d*Math.tan(Math.max(.3,c.soft)*D),l=new ShapedAreaLight(c.sunC,c.sun*d*d/(Math.PI*z*z/4),z,z);l.isCircular=true;l.position.copy(sunDir()).multiplyScalar(d);l.lookAt(0,0,0);s.add(l)}
    const p=new PhysicalCamera(cam.fov,w/h,cam.near,cam.far);p.position.copy(cam.position);p.quaternion.copy(cam.quaternion);p.focusDistance=focus();p.bokehSize=Math.max(1e-4,c.dof*2000);p.updateMatrixWorld();pt.setScene(s,p);
    let last=performance.now();while(pt.samples<n){pt.renderSample();if(pt.isCompiling||performance.now()-last>60){if(tick&&await tick(pt.samples/n)===false)throw new DOMException('İptal edildi','AbortError');await new Promise(r=>setTimeout(r,pt.isCompiling?30:0));last=performance.now()}else if(pt.samples%1==0){R.getContext().flush()}}
    const k=tools(w,h);R.setRenderTarget(k.acc);dq.material.map=pt.target.texture;dq.material.sigma=n>=400?1.2:n>=120?2:3;dq.material.threshold=n>=400?.02:.045;const ac=R.autoClear;R.autoClear=false;dq.render(R);R.autoClear=ac;finish(k)}
  // kareyi çizer ve 2B tuvale kopyalar
  async function shot(f,w,h,{eng=cfg().eng,spp=cfg().spp,to,tick}={}){const back=hold(w,h);try{if(eng=='gercek')await real(f,w,h,spp,tick);else fast(f,w,h,spp);const c=to||document.createElement('canvas');if(c.width!=w||c.height!=h){c.width=w;c.height=h}c.getContext('2d').drawImage(R.domElement,0,0,w,h);return c}finally{back()}}
  function quick(f,w,h,to){const back=hold(w,h);try{pose(f);R.setRenderTarget(null);R.render(scene,cam);to.getContext('2d').drawImage(R.domElement,0,0,to.width,to.height);return to}finally{back()}}
  return{apply,setHdr,restore,shot,quick,get busy(){return busy}}}
