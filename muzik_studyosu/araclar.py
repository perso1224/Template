"""Ses araçları: süzgeç taraması, ters çevirme, kekeleme, teyp durması, yükselen gürültü, darbe, yankı fırlatma, eskitme. a: (2, örnek)"""
import numpy as np
from scipy.signal import butter,sosfilt,resample
SR=48000
def egri(p,noktalar,ln=False):      # otomasyon: [(vuruş, değer), ...] -> örnek başına eğri
    t=np.arange(p.N)/SR/p.b;x,y=zip(*noktalar);return np.exp(np.interp(t,x,np.log(y))) if ln else np.interp(t,x,y)
def suzgec(p,a,noktalar,tip='low',q=.8):   # zamanla değişen süzgeç (Hz), kısa parçalar halinde yumuşak geçişle
    f=np.clip(egri(p,noktalar,True),25,20000);w=2048;h=w//2;n=a.shape[1];o=np.zeros((2,n+w));g=np.hanning(w+1)[:-1];X=np.pad(a,((0,0),(h,w*2)));o=np.zeros_like(X);F=np.fft.rfftfreq(w*2,1/SR)
    for i in range(0,n+h,h):
        c=f[min(max(i-h//1,0),n-1)];r=F/c;H=1/np.sqrt((1-r**2)**2+(r/q)**2) if tip=='low' else r**2/np.sqrt((1-r**2)**2+(r/q)**2)
        # sıfır fazlı süzme: iki yanı boş pencere
        z=np.zeros((2,w*2));z[:,h:h+w]=X[:,i:i+w]*g;y=np.fft.irfft(np.fft.rfft(z)*H,w*2);s=max(0,i-h);d=s-(i-h);o[:,s:i-h+w*2][:, :y.shape[1]-d]+=y[:,d:d+o[:,s:i-h+w*2].shape[1]]
    return o[:,h:h+n]
def dilim(p,a,v0,v1):return a[:,int(v0*p.b*SR):int(v1*p.b*SR)].copy()
def koy(p,o,z,v,k=1.,ms=3):         # z parçasını v vuruşuna ekler, uçlarını yumuşatır
    i=int(v*p.b*SR);z=z[:,:max(0,p.N-i)].copy();n=min(int(ms*SR/1000),z.shape[1]//2)
    if n:z[:,:n]*=np.linspace(0,1,n);z[:,-n:]*=np.linspace(1,0,n)
    o[:,i:i+z.shape[1]]+=z*k;return o
def sustur(p,a,v0,v1,k=0.,ms=6):
    i,j=int(v0*p.b*SR),min(p.N,int(v1*p.b*SR));n=int(ms*SR/1000);g=np.ones(p.N);g[i:j]=k;g[max(0,i-n):i]=np.linspace(1,k,min(n,i)) if i else 1;e=min(n,p.N-j);g[j:j+e]=np.linspace(k,1,n)[:e];return a*g
def ters(p,a,v0,v1):o=sustur(p,a,v0,v1);return koy(p,o,dilim(p,a,v0,v1)[:,::-1],v0)
def kekele(p,a,v0,v1,adim,perde=0.,sonuc=1.):   # v0'daki küçük parçayı v1'e dek tekrarlar; perde: her tekrarda yarım ton
    o=sustur(p,a,v0,v1);z=dilim(p,a,v0,v0+adim);n=int(round((v1-v0)/adim))
    for k in range(n):
        y=z
        if perde:y=hiz(z,2**(perde*k/12));y=np.pad(y,((0,0),(0,max(0,z.shape[1]-y.shape[1]))))[:,:z.shape[1]]
        koy(p,o,y,v0+k*adim,1+(sonuc-1)*k/max(1,n-1))
    return o
def hiz(z,r):x=np.arange(0,z.shape[1]-1,r);return np.stack([np.interp(x,np.arange(z.shape[1]),c) for c in z])   # perde ve hız birlikte
def teyp_dur(p,a,v0,v1):            # v0-v1 arası yavaşlayarak durur
    z=dilim(p,a,v0,v1);n=z.shape[1];t=np.arange(n)/n;poz=n*(t-t**2/2);y=np.stack([np.interp(poz,np.arange(n),c) for c in z])*(1-t**3);return koy(p,sustur(p,a,v0,v1),y,v0)
def salinim(a,derin=.0012,hz=.7):   # teyp gibi hafif perde dalgalanması
    n=a.shape[1];t=np.arange(n)/SR;q=np.arange(n)+derin*SR*(np.sin(2*np.pi*hz*t)+.35*np.sin(2*np.pi*hz*7.3*t+1));return np.stack([np.interp(q,np.arange(n),c) for c in a])
def ez(a,bit=8,ornek=3):b=np.repeat(a[:,::ornek],ornek,1)[:,:a.shape[1]];m=np.abs(a).max()+1e-9;return np.round(b/m*2**(bit-1))/2**(bit-1)*m
def yukselen(p,v0,v1,f0=300,f1=9000,tohum=3):
    r=np.random.default_rng(tohum);a=p.bos();n=int((v1-v0)*p.b*SR);koy(p,a,r.standard_normal((2,n))*np.linspace(0,1,n)**2*.3,v0);return suzgec(p,suzgec(p,a,[(v0,f0*2.5),(v1,f1*1.5)]),[(v0,f0),(v1,f1*.5)],'high')
def darbe(p,v,sur=2.5,f=38):       # derin sinematik vuruş
    x=np.arange(int(sur*SR))/SR;r=np.random.default_rng(int(v)+5);y=np.sin(2*np.pi*(f*x+3*(1-np.exp(-20*x))))*np.exp(-2.2*x);g=sosfilt(butter(2,[200,2500],'band',fs=SR,output='sos'),r.standard_normal((2,len(x))))*np.exp(-9*x);return koy(p,p.bos(),y+.5*g,v,1,1)
def firlat(p,a,yerler,zincir):      # yalnız seçilen (v0, v1) dilimlerini efekte yollar
    o=p.bos()
    for v0,v1 in yerler:koy(p,o,dilim(p,a,v0,v1),v0)
    return p.efekt(o,zincir)
def genis(p,a,noktalar):w=egri(p,noktalar);m=a.mean(0);s=(a[0]-a[1])/2*w;return np.stack([m+s,m-s])
def doygun(a,k):m=np.abs(a).max()+1e-9;return np.tanh(a/m*k)/np.tanh(k)*m
