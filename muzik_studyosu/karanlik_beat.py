# Karanlık rap beati: 105 BPM, Fa minör (frig renkli), uzun 808, koro, çan. Özgün melodi. Yapı: giriş 4, A 8, B 8, ara 4, A 8, çıkış 4 ölçü
from studyo import *
O=36;p=Parca(105,O*4,kuyruk=3.);r=np.random.default_rng(7)
A1,B1,AR,A2,CI=range(4,12),range(12,20),range(20,24),range(24,32),range(32,36);tam=[*A1,*B1,*A2]
KOK=lambda o:['F1','F1','Gb1','Gb1','F1','F1','Db1','Eb1'][o%8]      # 8 ölçülük dönüş
bas=[]
for o in tam:
    k=nota(KOK(o));t=o*4;bas+=[(t,k,1.45,118),(t+1.5,k,.9,104),(t+2.5,k,1.0,112)]
    if o%2:bas+=[(t+3.5,k+(12 if o%4==1 else 7),.5,104)]            # üstteki notaya kayar
    else:bas+=[(t+3.5,k,.42,96)]
for o in range(32,34):bas.append((o*4,nota('F1'),3.8,104))
kick=[(o*4+t,v) for o in tam for t,v in((0,1),(1.5,.8),(2.5,.95))]+[(o*4+3.75,.7) for o in tam if o%4==3]+[(o*4,.9) for o in(*AR,32,33)]
tr=[(o*4+t,1) for o in tam for t in(1,3)]+[(o*4+3,.8) for o in AR];hay=[(o*4+t,v) for o in tam for t,v in((1.75,.22),(2.25,.15),(3.75,.25)) if o%2]
zil=[]
for o in[*tam,*range(22,24)]:
    for i in range(8):zil.append((o*4+i/2,(.75 if i%2==0 else .5)*r.uniform(.85,1.1)))
    if o%2:zil+=[(o*4+3+i/6,.3+.07*i) for i in range(1,6)]           # üçleme hızlanma
    if o%4==2:zil+=[(o*4+1.5+i/8,.35+.05*i) for i in range(1,4)]
acik=[(o*4+2.5,.6) for o in[*B1,*A2] if o%2==0]
# çan motifi: dört ölçülük soru-cevap
MOT=[(0,'C5',1.5),(1.5,'Db5',.5),(2,'C5',1),(3,'Ab4',1),(4,'Bb4',2.5),(6.5,'F4',1.5),(8,'Gb4',1.5),(9.5,'Bb4',.5),(10,'Db5',1.5),(11.5,'C5',2.5),(14.5,'Ab4',.5),(15,'G4',1)]
def mot(ol):return[(o*4+t,'F4' if n=='G4' and o%8==0 else n,d,96+r.integers(-10,8)) for o in ol for t,n,d in MOT]
can=mot((0,4,8,12,16,20,24,28,32));AKR={'F':['F3','Ab3','C4'],'Gb':['Gb3','Bb3','Db4'],'Db':['F3','Ab3','Db4'],'Eb':['G3','Bb3','Eb4']}
koro=[(o*4,n,3.95,80) for o in[*range(2,4),*B1,*AR,*A2,*CI] for n in AKR[KOK(o)[:-1]]]
tel=[(o*4+i/2,nota(AKR[KOK(o)[:-1]][[0,2,1,2,0,2,1,2][i]])+12,.45,64+18*(i%4==0)) for o in[*B1,*A2] for i in range(8)]
p.kanal('kick',p.vur('kick',kick),-18.5);p.kanal('trampet',p.vur('trampet',tr)+.55*p.vur('alkis',tr)+p.vur('trampet',hay),-15.5,efekt=[('DragonflyRoomReverb',{'Late Level':12})])
p.kanal('zil',p.vur('zil',zil),-23,pan=.18,kes=5000);p.kanal('acikzil',p.vur('acikzil',acik),-25,pan=-.25,kes=5000)
def duck(a,N,m):   # kick anında bası/koroyu geri çeker
    g=np.ones(p.N)
    for t,v in N:i=int(t*p.b*SR);L=int(.16*SR);z=1-m*v*(1-np.arange(L)/L)**1.5;g[i:i+L]=np.minimum(g[i:i+L],z[:p.N-i])
    return a*g
p.kanal('808',duck(p.bas808(bas,sonum=.9,sur=4.),kick,.6),-20,kes=34)
p.kanal('can',p.gm(14,can)*.6+p.gm(11,[(t,nota(n)-12,d,v) for t,n,d,v in can]),-21.5,pan=-.12,kes=250,efekt=[('ZamDelay',{'Time':428,'Feedback':.35,'Dry/Wet':.28,'LPF':2800}),('DragonflyHallReverb',{'Late Level':34,'Decay':3})])
p.kanal('koro',duck(p.gm(52,koro),kick,.35),-24,kes=170,efekt=[('DragonflyHallReverb',{'Late Level':38,'Decay':3.5})])
p.kanal('tel',p.gm(45,tel),-25,pan=.35,kes=250,efekt=[('DragonflyPlateReverb',{'Decay':1.2})])
if __name__=='__main__':p.kaydet('karanlik_beat.wav',lufs=-12.5)
