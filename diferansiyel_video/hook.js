// Blendy'nin main.js sonuna eklenir: sahneyi Blendy yükler ve çizer, biz sadece kare kare sorarız.
import * as SC from './scene.js';
const clean=o=>{o.forEach(x=>x.m&&(x.m.v=x.m.v.map(p=>p.map(a=>+a.toFixed(4)))));return o};
const file=o=>JSON.stringify({blendy:1,sel:-1,objs:clean(o)});
const idm=new THREE.ShaderMaterial({side:2,uniforms:{i:{value:0}},vertexShader:'varying vec3 n;void main(){n=normalize(normalMatrix*normal);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'varying vec3 n;uniform float i;void main(){vec3 m=normalize(n);if(!gl_FrontFacing)m=-m;gl_FragColor=vec4(m.xy*.5+.5,i,1.);}'});
let cur=null;const RW=540,RH=960,rt=new THREE.WebGLRenderTarget(RW,RH),c2=document.createElement('canvas');c2.width=RW;c2.height=RH;const g2=c2.getContext('2d');
window.B={files(){const d=SC.dif(),a=SC.araba();SC.bakeDif(d);SC.bakeAraba(a);return{dif:file(d),araba:file(a)}},
 init(){R.setAnimationLoop(null);R.setPixelRatio(1);R.setSize(RW,RH);cam.aspect=RW/RH;cam.updateProjectionMatrix();help.visible=false;tc.detach();$('shade').value='render'},
 draw(kind,st,cp,tg){if(cur!=kind){load(file(SC[kind]()));select(null);$('shade').value='render';shade();cur=kind}
  const P=SC[kind+'Pose'](st);root.children.forEach(o=>{const q=P[o.name];if(q){o.position.fromArray(q[0]);o.quaternion.fromArray(q[1]);o.scale.fromArray(q[2])}if(o.userData.light)o.material.visible=false;if(o.name=='Buz')o.visible=st.ice>.01});
  help.visible=false;cam.position.fromArray(cp);cam.up.set(0,1,0);cam.lookAt(...tg);cam.updateMatrixWorld();
  R.setRenderTarget(null);R.render(scene,cam);const a=cv.toDataURL('image/png').slice(22);
  const ms=root.children.map(o=>o.material),bg=scene.background;scene.background=null;R.setClearColor(0,0);root.children.forEach((o,i)=>{if(o.userData.light)return;const m=o.userData.idm||(o.userData.idm=idm.clone());m.uniforms.i.value=(i*5+20)/255;o.material=m});
  const sh=R.shadowMap.autoUpdate;R.shadowMap.autoUpdate=false;R.setRenderTarget(rt);R.clear();R.render(scene,cam);const px=new Uint8Array(RW*RH*4);R.readRenderTargetPixels(rt,0,0,RW,RH,px);R.setRenderTarget(null);R.shadowMap.autoUpdate=sh;
  root.children.forEach((o,i)=>o.material=ms[i]);scene.background=bg;const im=g2.createImageData(RW,RH);for(let y=0;y<RH;y++)im.data.set(px.subarray(y*RW*4,(y+1)*RW*4),(RH-1-y)*RW*4);for(let i=3;i<px.length;i+=4)im.data[i]=255;g2.putImageData(im,0,0);
  return[a,c2.toDataURL('image/png').slice(22)]}};
