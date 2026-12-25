# "Çehre": sinematik karanlık trap, 105 BPM, Sol frig, 56 ölçü. Notalar cehre_plan.py içinde; burada düzen, ses tasarımı, otomasyon ve miks
from studyo import *;from araclar import *;from cehre_plan import *;import time
T0=time.time();p=Parca(105,224,kuyruk=4.);r=np.random.default_rng(21);V=lambda o:(o-1)*4
def yay(T,sec=None,ok=0):return[(V(b)+t+max(0,r.normal(.012,.01)),nota(n)+ok,d,int(np.clip(v+r.integers(-6,6),20,120))) for b,N in T.items() if sec is None or b in sec for t,n,d,v in N]
norm=lambda a:a/np.abs(a).max()
lp=lambda a,f:sosfilt(butter(2,f,'low',fs=SR,output='sos'),a)
bp=lambda a,l,h:sosfilt(butter(2,[l,h],'band',fs=SR,output='sos'),a)
# davul + 808
kick=[];bas=[];cl=[];hh=[];oh=[];rim=[];rul=[]
for b in range(1,57):
    k,s=P[DES[b-1]];o=V(b);kick+=[(o+t,1. if t==0 else .82) for t in k];bas+=[(o+t,nota(KOK[HARM[b-1]])+q,d,118 if t==0 else 106) for t,d,q in s]
    if 5<=b<=20 or 21<=b<=28 or 33<=b<=52:
        if b not in(20,44):cl.append((o+2+.021,1))
        if b in(12,16,28,36,48):cl+=[(o+3.5+.02,.35),(o+3.75+.02,.5)]
        if 33<=b<=44:g=[i/3 for i in range(12) if i%3!=1]
        elif 21<=b<=28 or b>=45:g=[i/2 for i in range(8)]
        else:g=list(range(4))+([.5,2.5] if b>12 else [])
        if b not in(8,20,28,44,52):hh+=[(o+t+(.02 if t%1 else 0),(.7 if t%1==0 else .42)*r.uniform(.8,1.1)) for t in g]
        for st,n,ad in {6:((3,6,1/8),),10:((1,4,1/12),),11:((3.5,4,1/8),),14:((2.5,3,1/6),(3.25,6,1/8)),18:((3,6,1/6),),22:((1.5,4,1/8),),25:((3,8,1/8),),34:((3,9,1/9),),38:((1,6,1/12),),39:((3,4,1/4),),46:((3,6,1/8),(1.5,3,1/6)),50:((2.5,12,1/8),)}.get(b,()):rul.append((o+st,n,ad,b))
        if b in(9,17,21,23,26,33,45,47,49,51):oh.append((o+(3.5 if b%2 else 1.5),.6))
        if b%4 in(2,3):rim.append((o+(1.75 if b%4==2 else 3.25),.5))
K=p.vur('kick',kick)
def orn(n,N,kit=25):   # gerçek 808 davul örnekleri (soundfont), vuruş vuruş yerleştirilir
    z=dilim(p,p.gm(kit,[(0,n,.9,115)],davul=True),0,1);z/=np.abs(z).max();o=p.bos()
    for t,v in N:koy(p,o,z,t,v,.3)
    return o
def duck(a,m,ms=130):
    g=np.ones(p.N)
    for t,v in kick:i=int(t*p.b*SR);L=int(ms/1000*SR);z=1-m*v*(1-np.arange(L)/L)**1.5;g[i:i+L]=np.minimum(g[i:i+L],z[:p.N-i])
    return a*g
sub=duck(p.bas808(bas,sonum=.7,sur=2.6,kay=.09),.7);orta=bp(np.tanh(norm(sub)*7),250,1400)
G=2.2;B808=norm(sub)+G*norm(orta)
p.kanal('kick',norm(doygun(K,2.2))+1.5*norm(bp(orn(36,kick,0),900,7000)),-17.5);p.kanal('808',B808,-20.5,kes=32)
CL=.5*norm(p.vur('alkis',cl))+.7*orn(39,cl)+.45*orn(38,cl);p.kanal('clap',CL,-16.5,kes=250,efekt=[('DragonflyRoomReverb',{'Late Level':14,'Size':14,'Decay':.6,'Low Cut':300 if 0 else 200})])
hat=orn(42,hh)+.25*norm(p.vur('zil',hh));p.kanal('hat',lp(hat,14000),-20.5,pan=.15,kes=3000);p.kanal('oh',p.vur('acikzil',oh),-21,pan=-.25,kes=5000)
# hızlı zil dizileri: her vuruşta perde kayar, yönü ölçüye göre değişir, sağdan sola gezer
tek=dilim(p,orn(42,[(0,1)]),0,.5);RU=p.bos()
for t,n,ad,b in rul:
    yon=1 if b%4 in(2,3) else -1
    for i in range(n):
        q=i/max(1,n-1);z=hiz(tek,2**(yon*7*q/12));pa=(-.5+q)*yon;koy(p,RU,z*np.array([[1-max(0,pa)],[1+min(0,pa)]]),t+i*ad,.3+.45*q,.2)
p.kanal('rulo',lp(RU,14000),-21.5,kes=3000)
# tahta vuruşu: bir sağda bir solda
rk=p.bos();x=np.arange(int(.09*SR))/SR;zz=np.sin(2*np.pi*(1750*x+.6*(1-np.exp(-300*x))))*np.exp(-75*x)+.5*np.sin(2*np.pi*2630*x)*np.exp(-110*x)
for i,(t,v) in enumerate(rim):w=.85*(1 if i%2 else -1);koy(p,rk,np.stack([zz*(1-max(0,w)),zz*(1+min(0,w))]),t,v,.3)
p.kanal('rim',rk,-23,kes=600,efekt=[('DragonflyRoomReverb',{'Late Level':18,'Decay':.7})])
# alkışın iki hali: bölüme giren ters yankılı alkış ve kalın, yavaş alkış
bir=p.vur('alkis',[(0,1)]);ya=p.efekt(bir,[('DragonflyHallReverb',{'Dry Level':20,'Late Level':70,'Decay':3})]);tz=dilim(p,ya,0,2)[:,::-1];al=p.bos()
for b in(21,33,45):koy(p,al,tz/np.abs(tz).max(),V(b)-2,.8)
kal=hiz(dilim(p,bir,0,.8),.6)
for b in(15,42):koy(p,al,kal/np.abs(kal).max(),V(b)+2.02,.9)
p.kanal('alkisfx',al,-22,kes=120)
# plak cızırtısı: davulsuz bölümlerde
g=np.random.default_rng(4);ci=lp(g.standard_normal((2,p.N)),3500)*.02;q=g.random(p.N)<9/SR;ci+=lp(np.where(q,g.uniform(-1,1,p.N)*14,0)[None].repeat(2,0),5000)
ci*=np.interp(np.arange(p.N)/SR/p.b,[0,1,V(4)+2,V(5),V(28)+3,V(29),V(32),V(32)+2.5,V(52)+2,V(53),V(56)+2,V(57)],[0,1,1,0,0,1,1,0,0,1,1,0]);p.kanal('plak',ci,-35,kes=300)
# tonal
L=yay(LEAD);ld=.75*norm(p.synth('Cold Piano',L))+.5*norm(p.synth('Sombre Rhodes 2',L))+.35*norm(p.gm(11,[(t,n-12,d,v) for t,n,d,v in L]))
ld=salinim(doygun(ld,1.8),.0010,.6);ld=suzgec(p,ld,[(0,350),(V(4),700),(V(5),2400),(V(13),2600),(V(17),3400),(V(21),4200),(V(29),900),(V(45),5000),(V(53),2600),(V(56),350)])
ld=ters(p,ld,V(2)+2,V(3));ld=kekele(p,ld,V(16)+2,V(17),.25);ld=sustur(p,ld,V(20)+1.5,V(21));ld=teyp_dur(p,ld,V(56),V(57))
th=firlat(p,ld,[(V(b)+2,V(b)+3.5) for b in(6,12,19,46,54)],[('ZamDelay',{'Time':857,'Feedback':.45,'Dry/Wet':1.,'LPF':1800}),('DragonflyHallReverb',{'Dry Level':0,'Late Level':60,'Decay':4})])
p.kanal('lead',ld,-20.5,pan=-.1,kes=130,efekt=[('DragonflyPlateReverb',{'Dry Level':80,'Wet Level':16,'Decay':1.4,'High Cut':5000})]);p.kanal('throw',th,-29,kes=250)
k=yay(KORO);ko=norm(p.gm(53,k))+.8*norm(p.synth('Hum Mmm',[(t,n-12,d,v) for t,n,d,v in k]))+.35*norm(p.synth('Choirlike',k))
k2=[x for x in k if x[0]>=V(45)-.1];ko=ko+.8*norm(p.gm(48,[(t,n+12,d,v) for t,n,d,v in k2]))
ko=duck(salinim(doygun(ko,1.5),.0015,.35),.35,180);p.kanal('koro',genis(p,ko,[(V(21),.6),(V(28),1.2),(V(45),.8),(V(52),1.5)]),-21,kes=280,efekt=[('DragonflyHallReverb',{'Late Level':28,'Decay':3.2,'Low Cut':200,'High Cut':7000})])
pl=norm(p.synth('OD Keyboards',yay(PLUK)))+1.*norm(p.synth('Sombre Rhodes 2',yay(PLUK,None,-12)));pl=ez(pl,9,2);pl=suzgec(p,pl,[(0,900),(V(33),1900),(V(41),4200),(V(44),1800)]);pl=kekele(p,pl,V(43)+3,V(44)+2,1/6,-.5,.3)
p.kanal('pluk',pl,-19,pan=.12,kes=70,efekt=[('ZamDelay',{'Time':381,'Feedback':.3,'Dry/Wet':.18,'LPF':2200}),('DragonflyRoomReverb',{'Late Level':10,'Decay':.8})])
c=yay(CELLO);p.kanal('cello',genis(p,doygun(p.gm(42,c)*.8+p.gm(43,c)*.4,2),[(0,.35),(224,.35)]),-21.5,pan=.2,kes=70,efekt=[('DragonflyHallReverb',{'Late Level':26,'Decay':2.8})])
ped=[(V(b),nota(n+'3')-(12 if n in('G','Ab','Bb') else 0),3.95,70) for b in[*range(1,17),*range(21,33),*range(41,53),*range(53,56)] for n in CH[HARM[b-1]][::2]]
pd=duck(norm(p.synth('Choirlike',ped))+.4*norm(p.gm(48,ped)),.4,200);pd=suzgec(p,pd,[(0,180),(V(5),420),(V(9),500),(V(20),350),(V(21),900),(V(29),600),(V(32)+3,2500),(V(41),300),(V(45),1100),(V(53),900),(V(56),200)])
p.kanal('pad',genis(p,pd,[(0,1.4),(V(57),1.4)]),-27.5,kes=180)
br=[(V(b)+t,nota(KOK[HARM[b-1]])+q,.9,v) for b in range(45,53) for t,v in(((0,112),(2.5,96)) if b<52 else ((0,115),)) for q in(12,19)]
p.kanal('bras',doygun(p.gm(57,br)+.6*p.gm(58,br),2.5),-21,kes=90,efekt=[('DragonflyHallReverb',{'Late Level':18,'Decay':2})])
fx=sum(yukselen(p,V(a),V(b2),f1=f) for a,b2,f in((19,21,5000),(31,33,7000),(43,44.5,6000)))+sum(k*darbe(p,V(b)) for b,k in((5,2),(21,2),(33,2.6),(45,3),(53,.7)));p.kanal('fx',fx,-25)
p.kanal('pthrow',firlat(p,pl,[(V(34)+3,V(35)),(V(37)+5/3,V(38)-1)],[('ZamDelay',{'Time':762,'Feedback':.55,'Dry/Wet':1.,'LPF':2600}),('DragonflyHallReverb',{'Dry Level':40,'Late Level':50,'Decay':3})]),-26,kes=200)
p.k['pluk']=genis(p,p.k['pluk'],[(0,1.8),(224,1.8)])
for ad in('kick','clap','rim'):p.k[ad]=suzgec(p,p.k[ad],[(0,20000),(V(19),20000),(V(20)+3.5,500),(V(21)-.02,20000),(224,20000)],q=.71)   # davullar suya batar gibi boğulur, nakaratta açılır
for ad in p.k:                                                             # gerçek sessizlikler: vuruştan hemen önce her şey kesilir
    if ad!='throw':
        p.k[ad]=sustur(p,p.k[ad],V(33)-(.25 if ad=='alkisfx' else .75),V(33)-.02)
        if ad not in('fx','alkisfx'):p.k[ad]=sustur(p,p.k[ad],V(44)+2,V(45)-.02)
    p.k[ad]=sustur(p,p.k[ad],V(21)-.25,V(21)-.02)
for a,c in(('clap',.32),('hat',.16),('rulo',.16),('oh',.2),('rim',.25),('kick',.4)):p.k[a]=c*np.tanh(p.k[a]/c)   # tepe yumuşatma, sınırlayıcı ezmesin
if __name__=='__main__':
    y=p.kaydet('cehre.wav',-11.5);print('sure',time.time()-T0)
    act=lambda a:20*np.log10(np.sqrt((lambda w:w[w>w.max()*1e-4].mean())((a**2).mean(0))))
    print({k:round(act(v),1) for k,v in p.k.items()})
    print('telefon 300-3k',{k:round(act(bp(v,300,3000)),1) for k,v in p.k.items()})
    q=lambda f:20*np.log10(np.sqrt((f**2).mean())+1e-9)
    for i in range(0,56,4):s=dilim(p,y,V(i+1),V(i+5));print(i+1,'tam %.1f sub %.1f orta %.1f tiz %.1f korel %.2f'%(q(s),q(bp(s,30,120)),q(bp(s,300,3000)),q(bp(s,5000,15000)),np.corrcoef(s)[0,1]))
    # 808 boşluk oranı (40 ms pencereler, tepe -25 dB altı)
    for a,b in((5,21),(21,29),(33,45),(45,53)):e=np.sqrt((dilim(p,p.k['808'],V(a),V(b)).mean(0)[:(lambda n:n//1920*1920)(int((V(b)-V(a))*p.b*SR))].reshape(-1,1920)**2).mean(1));print('808 bos',a,b,round((e<e.max()*.056).mean(),2))
