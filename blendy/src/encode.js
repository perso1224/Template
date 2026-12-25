// Tuvali kare kare MP4 (olmazsa WebM) videoya çevirir
import {Output,Mp4OutputFormat,WebMOutputFormat,BufferTarget,CanvasSource,AudioBufferSource,canEncodeVideo,canEncodeAudio} from 'mediabunny';
import {registerAacEncoder} from '@mediabunny/aac-encoder';
export async function encoder(canvas,{fps,bitrate=12e6,audio=null}){
  const o={width:canvas.width,height:canvas.height,bitrate};let codec=null;for(const c of ['avc','vp9','av1','vp8'])if(await canEncodeVideo(c,o)){codec=c;break}
  if(!codec)throw Error('Bu tarayıcı video kodlayamıyor. Güncel Chrome veya Edge dene.');
  const mp4=codec=='avc';let ac='opus';if(mp4){if(!await canEncodeAudio('aac'))registerAacEncoder();ac='aac'}
  const out=new Output({format:mp4?new Mp4OutputFormat({fastStart:'in-memory'}):new WebMOutputFormat(),target:new BufferTarget()}),v=new CanvasSource(canvas,{codec,bitrate,keyFrameInterval:1});out.addVideoTrack(v,{frameRate:fps});
  let a=null;if(audio){a=new AudioBufferSource({codec:ac,bitrate:192e3});out.addAudioTrack(a)}
  await out.start();if(a){await a.add(audio);a.close()}
  return{ext:mp4?'mp4':'webm',add:i=>v.add(i/fps,1/fps),cancel:()=>out.cancel(),async finish(){v.close();await out.finalize();return new Blob([out.target.buffer],{type:mp4?'video/mp4':'video/webm'})}}}
export const save=(blob,n)=>{const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=n;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),6e4)};
