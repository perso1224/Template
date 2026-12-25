"""Sesi "dinler": ne duyuluyor (YAMNet), hangi notalar çalıyor (Basic Pitch), tempo, ton, ses seviyesi ve olası kusurlar.
python kulak.py dosya.mp4 [dosya2.wav ...] [--nota]"""
import sys,os,re,csv,subprocess,warnings,logging,collections,io,contextlib;warnings.filterwarnings('ignore');logging.disable(50);os.environ['TF_CPP_MIN_LOG_LEVEL']='3'
import numpy as np,librosa
from ai_edge_litert.interpreter import Interpreter
H=os.path.dirname(os.path.abspath(__file__))+'/kulak_modelleri/';AD=[r[2] for r in list(csv.reader(open(H+'siniflar.csv')))[1:]];_i=None
def oku(f,sr,ch=1):return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-vn','-ac',str(ch),'-ar',str(sr),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).reshape(-1,ch).T
def yamnet(x):       # her 0,48 sn için 521 ses türünün olasılığı
    global _i
    if _i is None:_i=Interpreter(H+'yamnet.tflite');_i.allocate_tensors()
    a,b=_i.get_input_details()[0]['index'],_i.get_output_details()[0]['index'];x=np.pad(x,(0,max(0,15600-len(x))));R=[]
    for k in range(0,len(x)-15599,7680):_i.set_tensor(a,x[k:k+15600].astype(np.float32));_i.invoke();R.append(_i.get_tensor(b)[0].copy())
    return np.array(R)
def dinle(f,nota=False):
    s=oku(f,48000,2);m=s.mean(0);sn=s.shape[1]/48000;q=yamnet(oku(f,16000)[0]);print(f'\n=== {os.path.basename(f)} ({sn:.1f} sn)')
    o=q.mean(0);print('Duyduğum:',', '.join(f'{AD[i]} %{100*o[i]:.0f}' for i in np.argsort(-o)[:7] if o[i]>.03) or 'belirgin bir şey yok')
    n=max(1,round(len(q)/8));print('Zamanla :',' | '.join(f'{k*.48:.0f}s '+'+'.join(AD[i] for i in np.argsort(-q[k:k+n].mean(0))[:2]) for k in range(0,len(q),n)))
    t=subprocess.run(['ffmpeg','-hide_banner','-i',f,'-vn','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr;g=lambda p:float(re.findall(p,t)[-1]);I,LRA,TP=g(r'I:\s+(-?[\d.]+) LUFS'),g(r'LRA:\s+(-?[\d.]+)'),g(r'Peak:\s+(-?[\d.]+|-inf) dBFS')
    print(f'Seviye  : {I} LUFS, tepe {TP} dBTP, dinamik {LRA} LU')
    F=np.abs(librosa.stft(m,n_fft=4096))**2;fr=librosa.fft_frequencies(sr=48000,n_fft=4096);P=F.sum();B={a:100*F[(fr>=l)&(fr<h)].sum()/P for a,l,h in(('derin bas',20,60),('bas',60,250),('orta',250,2000),('parlak',2000,6000),('tiz',6000,2e4))};print('Denge   :',', '.join(f'{a} %{v:.0f}' for a,v in B.items()))
    ku=[]
    if TP>-.3:ku.append('tepe sınırda, telefonda cızırdayabilir')
    d=np.abs(s)>.985
    if (d[:,1:-1]&d[:,:-2]&d[:,2:]).sum()>20:ku.append('kırpılma (distorsiyon)')
    if I<-20:ku.append('Instagram için kısık (hedef yaklaşık -14)')
    if B['parlak']+B['tiz']<4:ku.append('boğuk, parlaklık az')
    if B['derin bas']+B['bas']>75:ku.append('telefon hoparlöründe büyük kısmı duyulmaz (hep bas)')
    if B['parlak']>45:ku.append('sert, kulak yorabilir')
    c=np.corrcoef(s)[0,1] if s.std(1).min()>1e-5 else 1
    if c<0:ku.append('sağ-sol ters fazda, tek hoparlörde kaybolur')
    r=librosa.feature.rms(y=m,frame_length=4800,hop_length=2400)[0]
    if (r<1e-4).mean()>.05:ku.append(f'%{100*(r<1e-4).mean():.0f} tam sessizlik')
    print('Kusur   :','; '.join(ku) or 'bulmadım')
    if o[AD.index('Music')]>.25 or nota:
        y=librosa.resample(m,orig_sr=48000,target_sr=22050);T,b=librosa.beat.beat_track(y=y,sr=22050);C=librosa.feature.chroma_cqt(y=librosa.effects.harmonic(y),sr=22050).mean(1);N='Do Do# Re Re# Mi Fa Fa# Sol Sol# La La# Si'.split()
        mj,mn=[6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88],[6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17];k=sorted([(np.corrcoef(C,np.roll(p,i))[0,1],N[i]+a) for i in range(12) for p,a in((mj,' majör'),(mn,' minör'))])[::-1];print(f'Müzik   : yaklaşık {float(np.atleast_1d(T)[0]):.0f} BPM, ton {k[0][1]} (ikinci tahmin {k[1][1]})')
    if nota:
        with contextlib.redirect_stdout(io.StringIO()):
            from basic_pitch.inference import predict
            from basic_pitch import ICASSP_2022_MODEL_PATH as M;import pathlib
            _,_,ev=predict(f,pathlib.Path(M).with_name('nmp.onnx'))
        ev=sorted(ev);print('Notalar :',' '.join(f'{e[0]:.2f}:{librosa.midi_to_note(e[2],unicode=False)}' for e in ev if e[3]>.45)[:900])
        return q,ev
    return q,None
if __name__=='__main__':
    for f in [a for a in sys.argv[1:] if a[0]!='-']:dinle(f,'--nota' in sys.argv)
