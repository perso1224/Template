# "Taç": kendi bestelettiğim iki parçadan (ornekler/) kesilip çevrilen karanlık trap beati. 132.14 BPM, Fa# minör -> Si minör dönüş, 72 ölçü
from studyo import *;from araclar import *;import sys,time
R12=2**(-1/12);BPM=140*R12;OL=72;p=Parca(BPM,OL*4,kuyruk=3.5);V=lambda o:o*4   # ölçüler 0'dan başlar
def yukle(f,kay):
    a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',os.path.dirname(os.path.abspath(__file__))+'/ornekler/'+f,'-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).reshape(-1,2).T.astype(float)
    return hiz(a[:,int(kay*SR):],R12)          # yarım ton aşağı, plak gibi hem perde hem hız; ızgarası artık projeyle aynı
KO,IL=yukle('korku.mp3',.07),yukle('ilahi.mp3',.029);BS=p.b*SR
KAY={'KO':{20:.07,28:.07,24:.04},'IL':{27:.06}}   # akoru ölçüye geç giren yerler (sn)
def al(src,k,v,u,yt=0,ters_=False):            # kaynak ölçü k, içindeki vuruş v, uzunluk u (vuruş); yt: yarım ton
    r=2**(yt/12);i=int((k*4+v)*BS+KAY['KO' if src is KO else 'IL'].get(k,0)*SR);z=src[:,i:i+int(u*BS*r)+8];z=hiz(z,r) if yt else z;return z[:,::-1] if ters_ else z
def dok(o,src,olcu,k,kalip,g=1.):              # kalıp: (nereye, nereden, uzunluk[, yarım ton[, ters[, şiddet]]])
    for x in kalip:
        d,v,u,yt,t,q=(*x,0,0,1.)[:6] if len(x)==3 else (*x,0,1.)[:6] if len(x)==4 else (*x,1.)[:6];
        bos_=not t and d+u<3.99 and not any(d-.01<y[0]<=d+u+.2 and y is not x for y in kalip)   # ardı boşsa kes değil, söndür
        z=al(src,k,v,u+(.35 if bos_ else 0),yt,t)
        if bos_:n=int(.35*BS);z[:,-n:]*=(.5+.5*np.cos(np.linspace(0,np.pi,n)))**1.5
        koy(p,o,z,V(olcu)+d,g*q,9)
# --- kesim kalıpları: imza kesiği (IM) dönüp gelir, aralar her seferinde başka
IM=[(0,0,1.5),(1.5,0,.5),(2,2,2)];S6=[(0,0,2.6)];TAM=[(0,0,4)]
A1=[(0,2,1),(1,2,.5),(1.5,2,.5,0,0,.8),(2,0,1.25),(3.5,1,.5)];A2=[(0,0,3),(3,0,1,0,1)];A3=[(.5,1,.5),(1.5,1,1),(3,3,1)]
A4=[(0,0,.75),(.75,0,.75),(1.5,0,.5),(2,2,1)]+[(3+i/3,2,1/3,0,0,.6+.15*i) for i in range(3)];A5=[(0,0,2),(2,0,.5,12,0,.6),(2.5,0,.5,12,0,.45),(3,2,1)];A6=[(0,3,1,0,1),(1,0,3)];A7=[(0,0,1),(1.5,0,1),(3,0,.5),(3.5,0,.25),(3.75,0,.25)]
dus=p.bos();ana=p.bos();alt=p.bos();dn=p.bos()
for o in range(8):dok(dus,KO,o,o,TAM if o<7 else [(0,0,2.5)])                              # giriş: parça olduğu gibi, uzaktan
VERSE=[(8,IM),(1,S6),(10,A1),(3,A2),(4,IM),(5,A4),(6,S6),(7,A3),(8,A7),(9,A5),(2,A6),(11,S6),(24,IM),(25,A1),(14,A4),(15,[(0,0,2),(2,2,.5),(2.5,2,.5),(3,2,.25),(3.25,2,.25)])]
for i,(k,t) in enumerate(VERSE):dok(ana,KO,8+i,k,t)
for i in range(8):dok(ana,KO,24+i,16+i,TAM if i<7 else [(0,0,2),(2,2,1),(3,2,.5),(3.5,2,.5)],1.15);dok(alt,KO,24+i,16+i//2*2,[(0,0,4,-12)])   # nakarat: yükseliş + bir oktav alttan yarım hız gölge
for i,k in enumerate((8,9,28,30)):dok(dus,KO,32+i,k,[(0,0,4,0,1)] if i==1 else TAM if i<3 else [(0,0,2)])                                     # köprü
DON=[(21,TAM),(22,S6),(23,A1),(24,[(0,0,1),(1.5,0,.5),(2.5,0,1.5)]),(25,TAM),(26,A3),(27,IM),(28,A2),(1,A7),(2,S6),(3,[(0,0,2),(2+2/3,0,2/3),(3+1/3,0,2/3)]),(5,A1),(25,A4),(26,S6),(7,A6),(20,[(0,0,1.5),(1.5,0,.5),(2,2,1)])]
for i,(k,t) in enumerate(DON):dok(dn,IL,36+i,k,t)
Y1=[(0,0,1),(1,0,.5,12,0,.55),(1.5,0,1),(2.5,2,.5,12,0,.55),(3,2,1)];Y2=[(0,0,1.5),(1.5,0,.25),(1.75,0,.25),(2,2,1),(3,0,1,12,1,.5)];Y3=[(0,2,2),(2,0,1.5),(3.5,0,.5,12,0,.6)]
SON=[(24,TAM),(25,TAM),(26,IM),(27,A2),(28,TAM),(29,A4),(30,TAM),(31,[(0,0,2),(2,2,.5),(2.5,2,.5),(3,2,.25),(3.25,2,.25),(3.5,2,.25),(3.75,2,.25)]),(20,Y1),(21,Y3),(18,IM),(19,Y2),(16,Y1),(17,A1),(22,TAM),(23,[(0,0,2)]+[(2+q/4,2,.25,q,0,.6+.05*q) for q in range(8)])]   # son nakarat: önce hiç duyulmamış yarı, sonra ilk nakaratın yeniden doğranmış hali
for i,(k,t) in enumerate(SON):dok(ana,KO,52+i,k,t,1.2);dok(alt,KO,52+i,k//2*2,[(0,0,4,-12)])
for i,k in enumerate((8,9,10,11)):dok(dus,KO,68+i,k,TAM if i<3 else [(0,0,3)])
# --- her ölçünün 808 kökü (yarım ton aşağı alınmış akorlar)
F,D,C,E,B=30,26,25+12,28,35
KOK=[F]*4+[C,C,D,D]+[F,F,F,F,C,C,D,D,F,F,F,F,D,D,C,C]+[D,D,F,F,D,D,E,E]+[F,F,C,C]+[B,B,B,B,E,E,F,F,B,B,B,B,E,E,B,F]+[D,D,F,F,C,C,C,C,D,D,F,F,D,D,E,E]+[F]*4
BOL=[];
for t,n in(('giris',8),('verse',16),('hook',8),('kopru',4),('switch',16),('hook2',16),('son',4)):BOL+=[{'tip':t,'i':i,'n':n} for i in range(n)]
for b,k in zip(BOL,KOK):b['kok']=k
assert len(BOL)==len(KOK)==OL
# --- davul ve 808
import davul2;DR=davul2.uret(BOL,bpm=BPM);DR={k:np.pad(v,((0,0),(0,max(0,p.N-v.shape[1]))))[:,:p.N] for k,v in DR.items()}
norm=lambda a:a/(np.abs(a).max()+1e-9)
zarf=np.abs(DR['kick']).max(0);zarf=np.maximum.reduceat(zarf,np.arange(0,p.N,480));zarf=zarf/zarf.max()
for i in range(1,len(zarf)):zarf[i]=max(zarf[i],zarf[i-1]*.88)       # yaklaşık 80 ms'de bırakır
zarf=np.interp(np.arange(p.N),np.arange(len(zarf))*480,zarf);pompa=lambda a,m:a*(1-m*zarf)
# --- sample zinciri: bölüme göre açılan süzgeç, alt temizliği, teyp dokusu, genişlik
VD,VH,VK,VS,VH2,VE=V(8),V(24),V(32),V(36),V(52),V(68)
def zincir(a,lo,hi,doy,gen,yanki):
    a=suzgec(p,suzgec(p,a,hi),lo,'high');a=salinim(doygun(a,doy),.0004,.5);return p.efekt(genis(p,a,gen),yanki)
d1=zincir(dus,[(0,90),(VK,90),(VE,120)],[(0,420),(V(4),900),(V(7),3500),(VK-.1,5000),(VK,700),(V(35),3000),(VE,2600),(V(71),500)],1.6,[(0,.5),(V(7),1.),(V(72),1.)],[('DragonflyHallReverb',{'Late Level':26,'Decay':3.5,'Low Cut':200})])
d1=teyp_dur(p,d1,V(35)+1,V(36)-.25);d1=teyp_dur(p,d1,V(70)+2,V(71)+3)
a1=zincir(ana,[(0,170),(VH-.1,170),(VH,130),(VK,130),(VH2,130)],[(VD,2600),(V(16),4200),(V(23),1800),(VH-.05,3000),(VH,13000),(VK,13000),(VH2,14000)],2.,[(VD,.7),(VH-.1,.8),(VH,1.25),(VH2,1.3)],[('DragonflyPlateReverb',{'Dry Level':80,'Wet Level':11,'Decay':1.1,'Low Cut':300})])
b1=zincir(dn,[(0,170)],[(VS,3200),(V(44),6500),(VH2,9000)],2.4,[(0,.8)],[('DragonflyRoomReverb',{'Late Level':12,'Decay':.8})])
g1=p.efekt(suzgec(p,suzgec(p,alt,[(0,1400)]),[(0,140)],'high'),[('DragonflyHallReverb',{'Late Level':30,'Decay':3})])
# kelime arası yankı: imza kesiğinin son vuruşu ara sıra uzaklara fırlatılır
yk=firlat(p,a1+b1,[(V(o)+2.5,V(o)+3.5) for o in(9,14,19,22,37,41,46,50)],[('ZamDelay',{'Time':681,'Feedback':.5,'Dry/Wet':1.,'LPF':2400}),('DragonflyHallReverb',{'Dry Level':20,'Late Level':50,'Decay':4})])
# nakarata giren ters yankı: nakaratın ilk akoru geriye doğru büyür
tn=p.bos();koy(p,tn,al(KO,16,0,1.5),0);tn=dilim(p,p.efekt(tn,[('DragonflyHallReverb',{'Dry Level':0,'Late Level':80,'Decay':5})]),0,6)[:,::-1];gir=p.bos()
for o in(24,52):koy(p,gir,norm(tn),V(o)-6-.05)
ti=p.bos();koy(p,ti,al(IL,21,0,1.5),0);koy(p,gir,norm(dilim(p,p.efekt(ti,[('DragonflyHallReverb',{'Dry Level':0,'Late Level':80,'Decay':5})]),0,4)[:,::-1]),V(36)-4-.05,.8)
fx=sum(k*darbe(p,V(o),3,34) for o,k in((8,.8),(24,1.2),(36,1.),(52,1.4),(68,.6)))+.5*(yukselen(p,V(22),V(24),f1=7000)+yukselen(p,V(50),V(52),f1=8000))
p.kanal('uzak',d1,-19);p.kanal('sample',pompa(a1,.6),-19);p.kanal('donus',pompa(b1,.55),-19.5);p.kanal('golge',pompa(g1,.4),-25);p.kanal('yanki',yk,-29,kes=300);p.kanal('gir',gir,-23,kes=150);p.kanal('vurus',fx,-24,kes=30)
KZ={'kick':-12.5,'808':-15.5,'clap':-12.5,'hat':-22,'perc':-26,'fx':-23}
for k,v in DR.items():p.kanal(k,v,KZ[k])
for k,c in(('clap',.75),('hat',.22),('kick',.85),('perc',.25),('fx',.3)):p.k[k]=c*np.tanh(p.k[k]/c)
# gerçek boşluklar: bölüm değişmeden hemen önce her şey susar
for o,u in((8,.5),(24,1.),(52,.75)):
    for k in p.k:
        if k not in('gir','yanki'):p.k[k]=sustur(p,p.k[k],V(o)-u,V(o)-.02)
if __name__=='__main__':
    y=p.kaydet('tac.wav',-11);q=lambda f:20*np.log10(np.sqrt((f**2).mean())+1e-9);bp=lambda a,l,h:sosfilt(butter(2,[l,h],'band',fs=SR,output='sos'),a)
    for ad,a,b in(('giriş',0,8),('verse',8,16),('verse b',16,24),('nakarat',24,32),('köprü',32,36),('dönüş',36,44),('dönüş b',44,52),('nakarat2',52,60),('nakarat2b',60,68),('son',68,72)):z=dilim(p,y,V(a),V(b));print(ad.ljust(10),'tam %.1f sub %.1f orta %.1f tiz %.1f korel %.2f'%(q(z),q(bp(z,30,120)),q(bp(z,300,3000)),q(bp(z,5000,15000)),np.corrcoef(z)[0,1]))
