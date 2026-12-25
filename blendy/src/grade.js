// Renk düzenleme, yeşil perde, piksel, kumlanma: tek WebGL geçişi
const FS=`precision highp float;varying vec2 u;uniform sampler2D t;uniform vec2 res;uniform float ex,co,sa,te,ti,fa,vi,gr,px,ky,kt,ks,se,sd;uniform vec3 kc;
float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233))+sd)*43758.5453);}
vec2 cc(vec3 c){return vec2(-.168736*c.r-.331264*c.g+.5*c.b,.5*c.r-.418688*c.g-.081312*c.b);}
void main(){vec2 p=u;if(px>0.){vec2 s=vec2(px)/res;p=(floor(p/s)+.5)*s;}vec4 q=texture2D(t,p);float a=q.a;vec3 c=a>0.?q.rgb/a:vec3(0.);
if(ky>.5){float d=distance(cc(c),cc(kc)),m=smoothstep(kt,kt+ks+.001,d);a*=m;float mx=kc.g>max(kc.r,kc.b)?max(c.r,c.b):c.g;if(kc.g>max(kc.r,kc.b))c.g=min(c.g,mx+.03);else if(kc.b>max(kc.r,kc.g))c.b=min(c.b,max(c.r,c.g)+.03);}
c*=exp2(ex);c*=vec3(1.+.22*te,1.+.06*ti*-1.,1.-.22*te);c=(c-.5)*co+.5;float l=dot(c,vec3(.2126,.7152,.0722));c=mix(vec3(l),c,sa);
if(se>0.){vec3 sh=vec3(-.05,.02,.07),hi=vec3(.08,.02,-.07);c+=se*mix(sh,hi,smoothstep(.15,.85,l));}
c=mix(c,c*.82+.1,fa);float r=distance(u,vec2(.5))*1.414;c*=1.-vi*smoothstep(.35,1.05,r);c+=gr*(h(gl_FragCoord.xy)-.5)*.35;c=clamp(c,0.,1.);gl_FragColor=vec4(c*a,a);}`;
let gl,cv,pr,loc,tex;const F=['ex','co','sa','te','ti','fa','vi','gr','px','ky','kt','ks','se'];
function init(){cv=document.createElement('canvas');gl=cv.getContext('webgl',{premultipliedAlpha:true,preserveDrawingBuffer:true});const sh=(t,s)=>{const o=gl.createShader(t);gl.shaderSource(o,s);gl.compileShader(o);if(!gl.getShaderParameter(o,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(o));return o};
  pr=gl.createProgram();gl.attachShader(pr,sh(gl.VERTEX_SHADER,'attribute vec2 p;varying vec2 u;void main(){u=p*.5+.5;gl_Position=vec4(p,0.,1.);}'));gl.attachShader(pr,sh(gl.FRAGMENT_SHADER,FS));gl.linkProgram(pr);gl.useProgram(pr);
  gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);const a=gl.getAttribLocation(pr,'p');gl.enableVertexAttribArray(a);gl.vertexAttribPointer(a,2,gl.FLOAT,false,0,0);
  loc=Object.fromEntries([...F,'sd','kc','res'].map(k=>[k,gl.getUniformLocation(pr,k)]));tex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tex);for(const[k,v]of[[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE],[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR]])gl.texParameteri(gl.TEXTURE_2D,k,v);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,true)}
export const G0={ex:0,co:1,sa:1,te:0,ti:0,fa:0,vi:0,gr:0,px:0,bl:0,se:0,ky:0,kt:.12,ks:.08,kc:'#00ff00'};
export const LOOKS={'Yok':{},'Sinema':{co:1.12,sa:.95,se:.8,vi:.35},'Canlı':{co:1.1,sa:1.4,ex:.08},'Sıcak':{te:.55,sa:1.1,ex:.05},'Soğuk':{te:-.55,sa:.95},'Siyah beyaz':{sa:0,co:1.25,vi:.3},'Eski film':{sa:.6,te:.4,fa:.8,gr:.5,vi:.55},'Piksel':{px:8,sa:1.3,co:1.1}};
export const needs=g=>!!g&&['ex','co','sa','te','ti','fa','vi','gr','px','ky','se'].some(k=>(g[k]??G0[k])!=G0[k]);
// src'yi w x h boyutunda işler; dönen tuval bir sonraki çağrıya kadar geçerlidir
export function grade(src,w,h,g,seed,scale){if(!gl)init();w=Math.max(1,Math.round(w));h=Math.max(1,Math.round(h));if(cv.width!=w||cv.height!=h){cv.width=w;cv.height=h}gl.viewport(0,0,w,h);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,src);
  for(const k of F)gl.uniform1f(loc[k],(g[k]??G0[k])*(k=='px'?scale:1));const c=parseInt((g.kc||G0.kc).slice(1),16);gl.uniform3f(loc.kc,(c>>16)/255,(c>>8&255)/255,(c&255)/255);gl.uniform1f(loc.sd,seed%10);gl.uniform2f(loc.res,w,h);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT);gl.drawArrays(gl.TRIANGLES,0,3);return cv}
