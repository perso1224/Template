"""Örnekleyici: sesler/ klasöründeki gerçek kayıtları nota nota çalar. enst: cello kontrbas korno trombon arp piyano koro kadin can bras"""
import json,os,re,glob,subprocess,functools,numpy as np
from scipy.signal import butter,sosfilt
from studyo import SR,nota
H=os.path.dirname(os.path.abspath(__file__))+'/sesler/';PR=json.load(open(H+'perdeler.json'))
@functools.lru_cache(None)
def ses(ad):return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',H+ad+'.ogg','-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).reshape(-1,2).T.astype(float)
def vur(p,ad,N,k=1.):                # tek vuruşlu ses: N=[(vuruş, şiddet)]; ad bir liste ise vuruşlar sırayla dağılır
    o=p.bos();ad=[ad] if isinstance(ad,str) else ad
    for j,(t,v) in enumerate(N):
        z=ses('_'+ad[j%len(ad)]);i=int(t*p.b*SR);z=z[:,:max(0,p.N-i)];o[:,i:i+z.shape[1]]+=z*v*k
    return o
def cal(p,enst,N,birak=.25,giris=.002,bas=0.,tohum=1,parlak=True):   # N=[(vuruş, nota, uzunluk, şiddet)]; bas: örneğin başından atlanan sn (yumuşak girişli sesler için)
    o=p.bos();r=np.random.default_rng(tohum);B={}
    for ad,pr in PR.items():
        if pr is not None and re.fullmatch(enst+r'(8|4)?_\w+',ad) and os.path.exists(H+ad+'.ogg'):B.setdefault('4' if ad.startswith(enst+'4') else '8',[]).append((pr,ad))
    for t,n,d,v in N:
        n=nota(n) if isinstance(n,str) else n;kat=B.get('4' if v<85 else '8') or next(iter(B.values()));mes=sorted(abs(x[0]-n) for x in kat)[0];ad=[x for x in kat if abs(x[0]-n)<mes+.4];pr,ad=ad[r.integers(len(ad))]
        z=ses(ad);hz_=2**((n-pr+r.normal(0,.02))/12);m=int((d*p.b+birak)*SR);x=bas*SR+np.arange(m)*hz_;L=z.shape[1]
        if x[-1]>L-2:                 # örnek bitiyorsa orta bölümü ileri geri dolaşır
            a,b_=.35*L,.8*L;u=x-b_;w=b_-a;q=np.abs((u%(2*w))-w)+a;x=np.where(x<b_,x,q)
        y=np.stack([np.interp(x,np.arange(L),c) for c in z]);tt=np.arange(m)/SR;e=np.clip(tt/giris,0,1)*np.clip((d*p.b+birak-tt)/birak,0,1)**1.5
        if parlak and v<115:y=sosfilt(butter(1,900+(v/115)**2*13000,'low',fs=SR,output='sos'),y)
        i=int(t*p.b*SR);y=(y*e*(v/110)**1.3)[:,:max(0,p.N-i)];o[:,i:i+y.shape[1]]+=y
    return o
