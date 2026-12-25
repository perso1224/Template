"""Ekransız müzik stüdyosu: VST eklentileri, GM enstrümanları, atari sesleri ve davul. Çalıştırma: xvfb-run -a python parca.py
Notalar: (vuruş, nota, uzunluk[, şiddet 0-127]); nota 'C4' ya da MIDI numarası. Efekt: ('EklentiAdı', {'Ayar': gerçek değer})"""
import glob,os,re,subprocess,tempfile,numpy as np,dawdreamer as dd
from scipy.signal import butter,sosfilt
SR=48000;V3='/usr/lib/vst3/%s.vst3';SF='/usr/share/sounds/sf2/FluidR3_GM.sf2'
def nota(n):
    if not isinstance(n,str):return int(n)
    m=re.fullmatch(r'([A-G])([#b]?)(-?\d)',n);return 'C D EF G A B'.index(m[1])+{'#':1,'b':-1,'':0}[m[2]]+12*(int(m[3])+1)
hz=lambda n:440*2**((nota(n)-69)/12)
def tablo(x):return{d['name']:d['index'] for d in x.get_parameters_description()}
def ayarla(x,ay):       # gerçek birimle ayar: eklentinin kendi göstergesine bakıp ikiye bölerek arar
    T=tablo(x)
    for k,v in ay.items():
        i=T[k];o=lambda p:(x.set_parameter(i,p),float(re.search(r'-?[\d.]+',x.get_parameter_text(i))[0]))[1]
        a,b=0.,1.;up=o(1.)>=o(0.)
        for _ in range(24):
            m=(a+b)/2
            if(o(m)<v)==up:a=m
            else:b=m
        q=o(b)
        if abs(q-v)>max(.02*abs(v),.06):print(f'uyarı: {k} için {v} istendi, {q} oldu')
# amsynth hazır sesleri (24 banka)
ARALIK=dict(amp_attack=(0,2.5),amp_decay=(0,2.5),amp_release=(0,2.5),filter_attack=(0,2.5),filter_decay=(0,2.5),filter_release=(0,2.5),osc1_waveform=(0,4),osc2_waveform=(0,4),filter_resonance=(0,.97),filter_env_amount=(-16,16),filter_cutoff=(-.5,1.5),osc2_detune=(-1,1),lfo_freq=(0,7.5),lfo_waveform=(0,6),osc2_range=(-3,4),osc_mix=(-1,1),freq_mod_amount=(0,1.25992105),filter_mod_amount=(-1,1),amp_mod_amount=(-1,1),distortion_crunch=(0,.9),keyboard_mode=(0,2),osc2_pitch=(-12,12),filter_type=(0,4),freq_mod_osc=(0,2))
def sesler():
    R={}
    for f in sorted(glob.glob('/usr/share/amsynth/banks/*')):
        for b in open(f,errors='ignore').read().split('<preset>')[1:]:
            n=re.search(r'<name> (.*)',b)[1].strip()
            if n:R.setdefault(n,{k:float(v) for k,v in re.findall(r'<parameter> (\w+) (\S+)',b)})
    return R
def temiz(a,ad):
    if not np.isfinite(a).all():raise RuntimeError(ad+' bozuk ses (NaN) verdi')
    return a
class Parca:
    def __init__(s,bpm,vurus,kuyruk=2.,dongu=False):s.bpm,s.vurus,s.dongu=bpm,vurus,dongu;s.b=60/bpm;s.L=int(vurus*s.b*SR);s.N=s.L+int(kuyruk*SR);s.k={}
    def bos(s):return np.zeros((2,s.N))
    def _nota(s,N):return[(t*s.b,nota(n),d*s.b,(v+[100])[0]) for t,n,d,*v in N]
    def vst(s,yol,N,ayar=None,ses=None):     # VST enstrüman; ses: amsynth hazır sesi
        e=dd.RenderEngine(SR,256);x=e.make_plugin_processor('p',yol if '/' in yol else V3%yol)
        if ses:
            T=tablo(x)
            for k,v in {**sesler()[ses],**(ayar or {})}.items():
                a,b=ARALIK.get(k,(0,1));x.set_parameter(T[k],float(np.clip((v-a)/(b-a),0,1)))
        elif ayar:ayarla(x,ayar)
        for t,n,d,v in s._nota(N):x.add_midi_note(n,int(v),t,d)
        e.load_graph([(x,[])]);e.render(s.N/SR+.01);return temiz(np.array(e.get_audio()[:2],float),yol)[:,:s.N]
    def synth(s,ses,N,**ayar):return s.vst('/usr/lib/vst/amsynth_vst.so',N,ayar,ses)
    def gm(s,prog,N,davul=False):            # gerçek enstrüman örnekleri; prog: General MIDI 0-127
        ol=[]
        for t,n,d,v in s._nota(N):ol+=[(t,1,n,int(v)),(t+d,0,n,0)]
        ol.sort();ch=9 if davul else 0;tk=960;vl=lambda x:bytes([(x>>7*i&127)|(128 if i else 0) for i in range(3,-1,-1) if x>>7*i or not i]);d=b'\xff\x51\x03'+(500000).to_bytes(3,'big');d=b'\0'+d+b'\0'+bytes([192|ch,prog]);p=0
        for t,on,n,v in ol:q=round(t*2*tk);d+=vl(q-p)+bytes([(144 if on else 128)|ch,n,v]);p=q
        d+=b'\0\xff\x2f\0';m=b'MThd'+(6).to_bytes(4,'big')+b'\0\0\0\1'+tk.to_bytes(2,'big')+b'MTrk'+len(d).to_bytes(4,'big')+d
        with tempfile.TemporaryDirectory() as D:
            open(D+'/a.mid','wb').write(m);subprocess.run(['fluidsynth','-q','-ni','-R','0','-C','0','-g','.6','-r',str(SR),'-O','float','-T','raw','-F',D+'/a.raw',SF,D+'/a.mid'],check=True,capture_output=True);a=np.fromfile(D+'/a.raw',np.float32).reshape(-1,2).T
        o=s.bos();n=min(s.N,a.shape[1]);o[:,:n]=a[:,:n];return o
    def atari(s,N,duty=.5,dalga='kare',sonum=6.,titre=0.,arp=None):   # chiptune kanalı; arp: her 1/50 sn'de nota atlar
        o=s.bos()
        for t,n,d,v in s._nota(N):
            m=int(d*SR);x=np.arange(m)/SR;f=np.full(m,hz(n))
            if arp:f=f*2**(np.array(arp)[(x*50).astype(int)%len(arp)]/12)
            if titre:f=f*2**(titre*np.sin(2*np.pi*6*x)*np.clip((x-.15)*5,0,1)/12)
            ph=np.cumsum(f)/SR%1;dt=f/SR
            blep=lambda p:np.where(p<dt,2*p/dt-(p/dt)**2-1,np.where(p>1-dt,((p-1)/dt)**2+2*(p-1)/dt+1,0))
            y=np.where(ph<duty,1.,-1.)+blep(ph)-blep((ph-duty)%1)-(2*duty-1) if dalga=='kare' else np.round((4*np.abs(ph-.5)-1)*7.5)/7.5
            en=(np.exp(-x*sonum)*.75+.25)*np.clip(x/.002,0,1)*np.clip((d-x)/.006,0,1);i=int(t*SR);y=(y*en*v/127*.3)[:max(0,s.N-i)];o[:,i:i+len(y)]+=y
        return o
    def davul(s,**k):    # k='x---x---' (16'lık adımlar, X vurgulu); adlar: kick, trampet, zil, acikzil, alkis
        o=s.bos();r=np.random.default_rng(1);bp=lambda y,a,b:sosfilt(butter(2,[a,b],'band',fs=SR,output='sos'),y)
        def tek(ad):
            x=np.arange(int(.5*SR))/SR;g=r.standard_normal(len(x))
            if ad=='kick':return np.sin(2*np.pi*(47*x+130/38*(1-np.exp(-38*x))))*np.exp(-7*x)+.25*bp(g,1500,6000)*np.exp(-220*x)
            if ad=='trampet':return .5*np.sin(2*np.pi*(185*x+1.6*(1-np.exp(-40*x))))*np.exp(-22*x)+.75*bp(g,900,9000)*np.exp(-17*x)
            if ad=='alkis':return 1.1*bp(g,900,3800)*(sum(np.where(x>=q,np.exp(-190*(x-q).clip(0)),0) for q in(0,.011,.023))*.6+np.where(x>.03,np.exp(-20*(x-.03).clip(0)),0))
            return .5*bp(g,7000,16000)*np.exp(-x*(12 if ad=='acikzil' else 65))
        for ad,p in k.items():
            y=tek(ad)
            for i in range(int(s.vurus*4)):
                c=p[i%len(p)]
                if c in'-. ':continue
                q=int(i/4*s.b*SR);z=y[:s.N-q]*(1. if c=='X' else .72);o[:,q:q+len(z)]+=z*.8
        return o
    def bas808(s,N,sonum=1.1,sur=1.8,kay=.07):   # uzun 808; önceki nota hâlâ çalıyorsa sese kayarak (glide) geçer
        o=s.bos()[0];N=sorted(s._nota(N));f=np.zeros(s.N);en=np.zeros(s.N);son=None
        for j,(t,n,d,v) in enumerate(N):
            i=int(t*SR);m=min(int((d+.05)*SR),s.N-i);x=np.arange(m)/SR;h=hz(n);bag=son is not None and son[1]>=t-.01
            g=son[0]*(h/son[0])**np.clip(x/kay,0,1) if bag else h*(1+2.2*np.exp(-x*55));f[i:i+m]=g;y=np.exp(-x*sonum)*v/127*np.clip((d+.05-x)/.05,0,1)
            if not bag:y*=np.clip(x/.0015,0,1)
            en[i:i+m]=np.where(y>0,y,en[i:i+m]);son=(h,t+d)
        y=np.sin(2*np.pi*np.cumsum(f)/SR)*en;y=np.tanh(y*sur)+.18*np.tanh(y*sur*3)**3;return np.stack([y,y])
    def vur(s,ad,N):         # serbest zamanlı davul: N=[(vuruş, şiddet 0-1)]; hızlı zil dizileri için
        o=s.bos();s2=Parca(60,1,0);s2.vurus=.25;y=s2.davul(**{ad:'X'})
        s2.N=int(.5*SR);y=s2.davul(**{ad:'X'})
        for t,v in N:
            q=int(t*s.b*SR);z=y[:,:max(0,s.N-q)];o[:,q:q+z.shape[1]]+=z*v
        return o
    def efekt(s,a,zincir):
        for ad,ay in zincir:
            e=dd.RenderEngine(SR,256);x=e.make_plugin_processor('p',V3%ad);ayarla(x,ay);a=a if x.get_num_input_channels()>1 else a.mean(0,keepdims=True);e.load_graph([(e.make_playback_processor('i',np.pad(a,((0,0),(0,960))).astype(np.float32)),[]),(x,['i'])]);e.render(s.N/SR+.01);a=temiz(np.array(e.get_audio()[:2],float),ad)[:,:s.N];a=np.repeat(a,2,0) if len(a)==1 else a
        return a
    def kanal(s,ad,a,db=-24.,pan=0.,efekt=(),pompa=None,kes=None):   # db: kanalın hedef RMS seviyesi, pan: -1 sol, 1 sağ, kes: altını kes (Hz)
        if kes:a=sosfilt(butter(2,kes,'high',fs=SR,output='sos'),a)
        a=s.efekt(a,efekt);w=(a**2).mean(0);w=w[w>w.max()*1e-4];a=a*10**(db/20)/np.sqrt(w.mean());a=a*np.array([[np.cos((pan+1)*np.pi/4)],[np.sin((pan+1)*np.pi/4)]])*2**.5
        if pompa:       # davulla nefes alma (sidechain)
            q=s.b*SR*pompa[0];t=np.arange(s.N)%q/q;a=a*(1-pompa[1]*(1-np.clip(t/.45,0,1))**2)
        s.k[ad]=a;return a
    def kaydet(s,yol,lufs=-14.,kanallar=False):
        y=sum(s.k.values());y=sosfilt(butter(2,28,'high',fs=SR,output='sos'),y)
        if s.dongu:y[:,:s.N-s.L]+=y[:,s.L:];y=y[:,:s.L]
        ol=lambda f:float(re.findall(r'I:\s+(-?[\d.]+) LUFS',subprocess.run(['ffmpeg','-hide_banner','-f','f64le','-ar',str(SR),'-ac','2','-i','-','-af','ebur128','-f','null','-'],input=f.T.tobytes(),capture_output=True).stderr.decode())[-1])
        for _ in range(4):
            y0=y*10**((lufs-ol(y))/20);p=np.abs(y0).max(0);n=240;pk=np.maximum.reduceat(p,np.arange(0,len(p),n));g=np.minimum(1,.88/np.maximum(pk,1e-9));g=np.array([g[max(0,i-1):i+2].min() for i in range(len(g))])
            for i in range(1,len(g)):g[i]=min(g[i],g[i-1]+.03)
            y=y0*np.interp(np.arange(y.shape[1]),(np.arange(len(g))+.5)*n,g)
        subprocess.run(['ffmpeg','-v','error','-y','-f','f64le','-ar',str(SR),'-ac','2','-i','-','-af','aresample=192000,alimiter=limit=0.84:attack=2:release=60:level=false:latency=true,aresample=48000','-c:a','pcm_s16le',yol],input=y.T.tobytes(),check=True)
        print(os.path.basename(yol),f'{y.shape[1]/SR:.2f} sn, {ol(y):.1f} LUFS, tepe {np.abs(y).max():.2f}');[print(f'  {k:10s} rms {20*np.log10(np.sqrt((v**2).mean())+1e-9):6.1f} dB') for k,v in s.k.items()];return y
