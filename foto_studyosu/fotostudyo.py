"""Fotoğraf stüdyosu: bulut makinede kodla kullanılan, katman + maske mantığında fotoğraf düzeltme motoru.
Bütün işlem doğrusal ışıkta, float32 ve sınırsız aralıkta yapılır (1.0 = kâğıt beyazı, üstü HDR'ye kalır).
    f=Foto('a.jpg'); f.katman('yüz ışığı',pozlama(1.2),f.maske('konu')); f.kaydet('cikti',uzun=7680)"""
import os,sys,subprocess,tempfile,hashlib,functools,struct,shutil,time
import numpy as np,cv2
B=os.path.dirname(os.path.abspath(__file__));M=os.environ.get('FOTO_MODEL',B+'/modeller');UHDR=os.environ.get('UHDR',B+'/araclar/ultrahdr_app')
F=np.float32;W=np.array([.22897,.69174,.07929],F)       # çalışma uzayı: doğrusal Display P3 (iPhone renkleri kırpılmaz)
S2P=np.array([[.8224621,.1775380,0],[.0331941,.9668058,0],[.0170827,.0723974,.9105199]],F);P2S=np.linalg.inv(S2P).astype(F)
P3XYZ=np.array([[.51512,.29198,.15710],[.24120,.69225,.06657],[-.00105,.04189,.78407]]);SXYZ=np.array([[.43607,.38515,.14307],[.22249,.71687,.06061],[.01392,.09708,.71410]])   # D50
def srgbye(a):return np.maximum(a@P2S.T,0)
def p3e(a):return np.maximum(a@S2P.T,0)
def srgb(x):x=np.clip(x,0,None);return np.where(x<=.0031308,x*12.92,1.055*np.power(np.maximum(x,1e-8),1/2.4)-.055).astype(F)
def dogrusal(x):return np.where(x<=.04045,x/12.92,np.power((np.maximum(x,0)+.055)/1.055,2.4)).astype(F)
def isik(a):return np.maximum(a@W,1e-6)
def omuz(x,d=.8):                                   # parlakları kırpmadan yumuşakça beyaza indirir
    return np.where(x<=d,x,d+(1-d)*(1-np.exp(-(np.maximum(x,d)-d)/(1-d)))).astype(F)
def ters_omuz(y,d=.8):return np.where(y<=d,y,d-(1-d)*np.log(np.maximum(1-(y-d)/(1-d),1e-3))).astype(F)
def adim(a,b,x):t=np.clip((x-a)/(b-a),0,1);return (t*t*(3-2*t)).astype(F)
def kılavuz(k,m,r,e):return cv2.ximgproc.guidedFilter(k.astype(F),m.astype(F),int(max(r,1)),e)
def bul(a,s):return cv2.GaussianBlur(a,(0,0),max(s,.3))
def boy(a):return max(a.shape[:2])

# ---------- ayarlar: her biri (a, f) -> a döndüren bir işlev üretir ----------
def ayar(g):
    @functools.wraps(g)
    def d(*x,**k):h=lambda a,f:g(a,f,*x,**k);h.ad=g.__name__+str(x or'')+(str(k)if k else'');return h
    return d
def _oran(a,Y,Y2):return a*(Y2/Y)[...,None]
@ayar
def pozlama(a,f,ev):return a*F(2**ev)
@ayar
def isi(a,f,sicak=0.,ton=0.):                       # + sıcak / - soğuk, ton + macenta / - yeşil
    k=np.array([1+.25*sicak+.05*ton,1-.1*ton,1-.3*sicak+.05*ton],F);k/=k@W;return a*k
@ayar
def beyaz(a,f,guc=.6,m=None):                       # otomatik beyaz ayarı (gri kenar + gri dünya)
    s=cv2.resize(np.clip(a,0,1),None,fx=512/boy(a),fy=512/boy(a),interpolation=cv2.INTER_AREA);g=np.stack([np.abs(cv2.Laplacian(bul(s[...,i],1.5),cv2.CV_32F))for i in range(3)],-1)
    o=(isik(s)>.02)&(s.max(-1)<.95)
    if o.sum()<200 or g[o].max(0).min()<1e-6:return a
    e=np.power((g[o]**5).mean(0),1/5)/(np.power((g[o]**5).mean(0),1/5).mean())+np.power((s[o]**5).mean(0),1/5)/np.power((s[o]**5).mean(0),1/5).mean();k=np.clip((2/e)**guc,.4,2.5);k/=k@W;return a*k.astype(F)
@ayar
def ton(a,f,golge=0.,isiklar=0.,siyah=0.,r=.02):    # yerel ton: gölgeyi açar/ışığı indirir, ayrıntı ve kenar korunur
    Y=isik(a);l=np.log2(Y);t=kılavuz(l,l,boy(a)*r,.4);d=l-t
    t2=t+golge*2.2*(1-adim(-6.5,-1.8,t))+isiklar*1.6*adim(-2.2,.6,t)-siyah*1.5*(1-adim(-9,-5,t));return _oran(a,Y,np.exp2(t2+d))
@ayar
def kontrast(a,f,k,orta=.18):Y=isik(a);return _oran(a,Y,orta*np.power(Y/orta,1+k)*np.exp2(-k*2.5*adim(.18,1.5,Y)))
@ayar
def egri(a,f,*n):                                   # ((giriş,çıkış),...) sRGB 0-1, parlaklığa uygulanır
    from scipy.interpolate import PchipInterpolator;p=sorted(set(((0,0),(1,1))+tuple(n)));c=PchipInterpolator(*zip(*p));Y=isik(a);s=srgb(Y);return _oran(a,Y,np.where(s<1,dogrusal(c(np.clip(s,0,1)).astype(F)),Y))
@ayar
def netlik(a,f,k,r=.012):Y=isik(a);l=np.log2(Y);t=kılavuz(l,l,boy(a)*r,.12);o=np.exp(-((t+2.5)/2.6)**2);return _oran(a,Y,np.exp2(l+k*o*(l-t)))
@ayar
def doku(a,f,k):Y=isik(a);l=np.log2(Y);s=boy(a)/2000;d=bul(l,1.1*s)-bul(l,4.5*s);return _oran(a,Y,np.exp2(l+k*np.tanh(d*2)/2))
@ayar
def keskin(a,f,k=.6,s=.9):Y=isik(a);l=srgb(Y);d=l-bul(l,s*max(1,boy(a)/3000));d=np.sign(d)*np.maximum(np.abs(d)-.004,0);return _oran(a,Y,np.maximum(dogrusal(np.maximum(l+k*2*np.clip(d,-.06,.06),0)),1e-6))
@ayar
def pus(a,f,k=.5):                                  # pus/sis giderme (karanlık kanal)
    s=cv2.resize(a,None,fx=800/boy(a),fy=800/boy(a),interpolation=cv2.INTER_AREA)if boy(a)>800 else a;d=cv2.erode(s.min(-1),np.ones((15,15)));A=np.percentile(s[d>=np.percentile(d,99.5)],90,axis=0)
    t=1-k*cv2.erode((s/A).min(-1).astype(F),np.ones((15,15)));t=cv2.resize(t,a.shape[1::-1]);t=kılavuz(srgb(isik(a)),t,boy(a)*.02,1e-3);return np.maximum((a-A)/np.clip(t,.25,1)[...,None]+A,0).astype(F)
@ayar
def doygunluk(a,f,k,canli=0.):                      # canli: soluk renkleri çok, doymuş ve ten renklerini az artırır
    Y=isik(a)[...,None];mx,mn=a.max(-1),a.min(-1);s=(mx-mn)/(mx+1e-6);ten=np.exp(-((_ton(a)-25)/22)**2)*.6;return np.maximum(Y+(a-Y)*(1+k+canli*(1-s)*(1-ten))[...,None],0)
def _ton(a):return cv2.cvtColor(np.clip(a/(a.max(-1,keepdims=True)+1e-6),0,1),cv2.COLOR_RGB2HSV)[...,0]
@ayar
def renk(a,f,ton_,kay=0.,doy=0.,par=0.,en=30):      # tek rengi ayarla: ton_ derece (0 kırmızı, 120 yeşil, 220 mavi)
    h=_ton(a);d=(h-ton_+180)%360-180;w=np.exp(-(d/en)**2)*adim(.04,.2,(a.max(-1)-a.min(-1))/(a.max(-1)+1e-6));w=bul(w.astype(F),1.5)[...,None];Y=isik(a)[...,None]
    b=a
    if kay:n=a.max(-1,keepdims=True)+1e-6;q=cv2.cvtColor((a/n).astype(F),cv2.COLOR_RGB2HSV);q[...,0]=(q[...,0]+kay)%360;b=cv2.cvtColor(q,cv2.COLOR_HSV2RGB)*n
    b=np.maximum(Y+(b-isik(b)[...,None])*(1+doy),0)*F(2**par);return a*(1-w)+b*w
@ayar
def tonla(a,f,golge=(220,.0),isiklar=(40,.0)):      # film rengi: gölgeye ve ışığa ayrı renk (derece, güç)
    c=lambda h,g:(1+g*(cv2.cvtColor(np.array([[[h,1,1]]],F),cv2.COLOR_HSV2RGB)[0,0]-.5)).astype(F);s=adim(.02,.5,srgb(isik(a))-.1)[...,None];k=c(*golge)*(1-s)+c(*isiklar)*s;return a*k/(k@W)[...,None]
@ayar
def gurultu(a,f,k=.5,renkli=.8):                    # parlaklık ve renk gürültüsünü ayrı ayrı temizler
    c=np.clip(a,0,1);x=srgb(c);L8=cv2.cvtColor((x*255+.5).astype(np.uint8),cv2.COLOR_RGB2LAB)[...,0];t=cv2.cvtColor(x,cv2.COLOR_RGB2LAB);l0=t[...,0]/100;x0=cv2.cvtColor(t,cv2.COLOR_LAB2RGB)
    t[...,0]+=bul(cv2.fastNlMeansDenoising(L8,None,3+9*k,5,15).astype(F)-L8,.5)*(100/255*min(1,k*1.4))
    for i in(1,2):t[...,i]+=(kılavuz(l0,t[...,i]/255,max(4,boy(a)/400),2e-4)*255-t[...,i])*renkli
    return dogrusal(np.clip(x+cv2.cvtColor(t,cv2.COLOR_LAB2RGB)-x0,0,1))+(a-c)
@ayar
def puruz(a,f,r=4,e=6e-4,k=1.):                     # kenarı koruyan kum temizliği; doku eklemez (r piksel, e büyüdükçe güçlenir)
    x=srgb(a);y=isik(x);t=np.stack([kılavuz(y,x[...,i],r,e)for i in range(3)],-1);return dogrusal(np.maximum(x+(t-x)*k,0))
@ayar
def kenar(a,f,k=.5,yer=None):h,w=a.shape[:2];x,y=yer or(.5,.5);Y,X=np.mgrid[0:h,0:w].astype(F);d=np.hypot((X/w-x),(Y/h-y)*h/w*1.2)/.62;return a*np.exp2(-k*1.6*adim(.35,1.25,d))[...,None]
@ayar
def gren(a,f,k=.3,s=1.2):
    n=bul(np.random.default_rng(7).standard_normal(a.shape[:2]).astype(F),s*max(1,boy(a)/3000));n/=n.std();Y=isik(a);return a*np.exp2(k*.16*n*np.exp(-((np.log2(Y)+2.5)/2.5)**2))[...,None]
@ayar
def bulanik(a,f,s=.008,disari=None):                # mercek bulanıklığı: parlak noktalar daire olur; disari maskesi bulaşmaz
    r=int(boy(a)*s);y,x=np.mgrid[-r:r+1,-r:r+1];K=(np.hypot(x,y)<=r+.3).astype(F);K/=K.sum();w=np.ones(a.shape[:2],F)if disari is None else np.clip(1-disari,1e-3,1);b=np.minimum(a,1)+np.maximum(a-.85,0)*2.5
    return cv2.filter2D(b*w[...,None],-1,K,borderType=cv2.BORDER_REFLECT)/np.maximum(cv2.filter2D(w,-1,K,borderType=cv2.BORDER_REFLECT),1e-3)[...,None]
@ayar
def parilti(a,f,k=.2,s=.02):p=np.maximum(a-.6,0);return a+k*(bul(p,boy(a)*s)+.5*bul(p,boy(a)*s*3))
@ayar
def cilt(a,f,k=.4,s=.006):                          # frekans ayrımı: orta boy lekeleri/geçişleri yumuşatır, gözenek dokusu aynen kalır
    l=srgb(a);u=boy(a);ince=l-bul(l,u*.0011);orta=l-ince;yumus=np.stack([kılavuz(orta.mean(-1),orta[...,i],u*s,.004)for i in range(3)],-1);return np.where(a>1,a,dogrusal(np.clip(orta+(yumus-orta)*k+ince,0,1)))

# ---------- rötuş: ışık, ten, mercek ----------
@ayar
def kaldir(a,f,ev,p=.7):                            # dolgu ışığı: karanlığı 2^ev açar, beyaza yaklaştıkça etkisi söner; eğri hep artan olduğu için kenar ışığında hale/düz bant olmaz
    Y=isik(a);l=np.log2(Y);t=np.exp2(kılavuz(l,l,boy(a)*.004,.3));q=np.minimum(np.maximum(Y,t),1);g=2.**ev;return a*(g/(1+(g-1)*q**p)).astype(F)[...,None]
@ayar
def gunes(a,f,indir=.4,guc=1.,renk_=(1.,.93,.8)):   # gökyüzü: orta tonları indirir; güneşin patlak göbeğini griye düşürmeden sıcak ve parlak bırakır (>1 = HDR payı)
    Y=isik(a);u=boy(a);c=bul(adim(.9,.995,np.minimum(Y,1)),u*.004);p=np.clip(bul(c,u*.022)*1.15,0,1)*(.35+.65*c);s=bul(Y,u*.002);e=-indir*adim(.05,.3,s)*(1-p);r=np.array(renk_,F);r/=r@W
    h=np.clip(bul(c,u*.045)*1.6,0,1)*(1-.8*p);return a*(np.exp2(e)*(1+guc*p))[...,None]*(1+(r-1)*h[...,None])
@ayar
def ten_esit(a,f,k=.6,hedef=(200,157,134),s=.011,m=None):   # ten rengini birleştirir: geniş alan renk farkı (kızarıklık/yeşil) hedefe çekilir, parlaklık ve ince doku durur
    m=f.maske('ten')if m is None else m;l=np.log(np.maximum(a,1e-5));c=np.stack([l[...,0]-l[...,1],l[...,2]-l[...,1]],-1);w=np.clip(m,0,1)*(1-adim(.6,.8,srgb(isik(a))))+1e-4;d=boy(a)*s
    o=np.stack([bul(c[...,i]*w,d)for i in(0,1)],-1)/bul(w,d)[...,None];h=np.log(dogrusal(np.array(hedef,F)/255));q=(np.array([h[0]-h[1],h[2]-h[1]],F)-o)*k
    b=a*np.exp(np.stack([q[...,0],0*q[...,0],q[...,1]],-1));return b*(isik(a)/isik(b))[...,None]
#            yüz noktaları, yarıçap (yüz eni oranı), güç (+ dodge / - burn)
YUZ_ISIK=[((151,9),.13,.55),((6,197,195),.035,.45),((4,),.03,.25),((117,118),.07,.6),((346,347),.07,.45),((199,),.05,.3),((0,),.022,.25),((159,145),.05,.45),((386,374),.05,.6),((205,),.06,-.25),((425,),.06,-.35),
          ((172,136),.09,-.55),((397,365),.09,-.65),((21,54),.08,-.5),((251,284),.09,-.6),((234,),.06,-.3),((454,),.07,-.45),((198,),.025,-.2),((420,),.025,-.3)]
@ayar
def dodge_burn(a,f,k=.4,yon=.15,harita=YUZ_ISIK):   # yüzü ışıkla şekillendirir; yon: + ışık soldan, - sağdan
    h,w=a.shape[:2];o=4;Y,X=np.mgrid[0:h:o,0:w:o].astype(F);E=np.zeros(Y.shape,F)
    for l in f.yuz():
        en=np.ptp(l[:,0]);x=l[454]-l[234];x/=np.hypot(*x)
        for ix,r,g in harita:
            c=l[list(ix)].mean(0);dx,dy=X-c[0],Y-c[1];E+=g*k*np.exp(-(dx*dx+dy*dy)/(2*(r*en)**2))
        c=l[[234,454]].mean(0);u=((X-c[0])*x[0]+(Y-c[1])*x[1])/(en*.5);E-=yon*np.tanh(u)*np.exp(-((Y-c[1])/(en*1.1))**2)
    return a*np.exp2(cv2.resize(E,(w,h),interpolation=cv2.INTER_CUBIC))[...,None]
def _disk(r):n=int(np.ceil(r))+1;y,x=np.mgrid[-n:n+1,-n:n+1];K=np.clip(r+.5-np.hypot(x,y),0,1).astype(F);return K/K.sum()
@ayar
def mercek(a,f,s=.0075,derinlik=1.,konu=None,kat=5):# derinliğe göre bulanıklık; derinlik: 0 net .. 1 en uzak (sayı ya da harita), konu arka plana bulaşmaz
    h,w=a.shape[:2];d=np.broadcast_to(np.asarray(derinlik,F),(h,w))*boy(a)*s;m=np.zeros((h,w),F)if konu is None else cv2.dilate(konu,np.ones((int(boy(a)*.003)|1,)*2));g=np.clip(1-m,1e-4,1)**2
    b=np.minimum(a,1)+np.maximum(np.minimum(a,2.5)-.8,0)*1.2;R=np.linspace(0,float(d.max()),kat+1);o=a.copy();on=a
    for i in range(1,kat+1):
        K=_disk(R[i]);z=cv2.filter2D(b*g[...,None],-1,K,borderType=cv2.BORDER_REFLECT)/np.maximum(cv2.filter2D(g,-1,K,borderType=cv2.BORDER_REFLECT),1e-5)[...,None];t=np.clip((d-R[i-1])/(R[i]-R[i-1]),0,1)[...,None];o=np.where(d[...,None]>R[i-1],on*(1-t)+z*t,o);on=z
    return o
@ayar
def film(a,f,k=.5):Y=isik(a);s=srgb(Y);q=np.clip(s,0,1);e=q+k*.5*(q*q*(3-2*q)-q);return _oran(a,Y,np.where(s<1,dogrusal(e.astype(F)),Y))   # yumuşak S eğrisi, 1'in üstüne dokunmaz

# ---------- yapay zekâ parçaları ----------
@functools.lru_cache(None)
def _onnx(ad):import onnxruntime as o;return o.InferenceSession(f'{M}/{ad}.onnx')
def _mp(u):import mediapipe as mp;return mp,mp.Image(image_format=mp.ImageFormat.SRGB,data=np.ascontiguousarray(u))
def konu_ayir(u):
    x=cv2.resize(u,(1024,1024),interpolation=cv2.INTER_AREA).astype(F);x=(x-128)/256;return np.clip(cv2.resize(_onnx('isnet').run(None,{'input':x.transpose(2,0,1)[None]})[0][0,0],u.shape[1::-1],interpolation=cv2.INTER_CUBIC),0,1)
def bolgeler(u,kutu=None):                          # 0 arka 1 saç 2 beden teni 3 yüz teni 4 kıyafet 5 aksesuar
    mp,_=_mp(u);h,w=u.shape[:2];x0,y0,x1,y1=kutu or(0,0,w,h);v=mp.tasks.vision;s=v.ImageSegmenter.create_from_options(v.ImageSegmenterOptions(base_options=mp.tasks.BaseOptions(model_asset_path=M+'/selfie_multiclass_256x256.tflite'),output_confidence_masks=True))
    r=s.segment(_mp(u[y0:y1,x0:x1])[1]).confidence_masks;o=np.zeros((6,h,w),F)
    for i,c in enumerate(r):o[i,y0:y1,x0:x1]=cv2.resize(np.squeeze(c.numpy_view()),(x1-x0,y1-y0),interpolation=cv2.INTER_LINEAR)
    return o
def noktadan(u,x,y):                                # dokunulan nesneyi seçer (magic touch): 4. kanal dokunma noktası
    from ai_edge_litert.interpreter import Interpreter;t=Interpreter(M+'/magic_touch.tflite',num_threads=4);t.allocate_tensors();g=t.get_input_details()[0];n=g['shape'][1];Y,X=np.mgrid[0:n,0:n].astype(F);p=(np.hypot(X-x*n,Y-y*n)<=n*.012).astype(F)
    t.set_tensor(g['index'],np.dstack([cv2.resize(u,(n,n),interpolation=cv2.INTER_AREA).astype(F)/255,p])[None].astype(F));t.invoke();return np.squeeze(t.get_tensor(t.get_output_details()[0]['index'])).astype(F)
def yuzler(u,n=8):mp,g=_mp(u);v=mp.tasks.vision;r=v.FaceLandmarker.create_from_options(v.FaceLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_path=M+'/face_landmarker.task'),num_faces=n,min_face_detection_confidence=.3)).detect(g);h,w=u.shape[:2];return [np.array([(p.x*w,p.y*h)for p in q],F)for q in r.face_landmarks]
def lama(u,m,pay=1.8):                              # u: kodlanmış RGB float 0-1 (ya da uint8), m: 0-1 maske; (sonuç, karışım maskesi) döner
    o=(u.astype(F)/255 if u.dtype==np.uint8 else u.astype(F).copy());h,w=m.shape;Q=np.zeros((h,w),F);n,_,st,_=cv2.connectedComponentsWithStats((cv2.dilate(m,np.ones((9,9)))>.3).astype(np.uint8));K=[]
    for x,y,a,b,_ in sorted(st[1:],key=lambda q:-q[4]):
        s=int(min(max(a,b,170)*pay,h,w));L=max(a,b)
        if L*1.25>min(h,w)or(L>700 and min(a,b)<L*.5):  # uzun şeyler (kablo, direk): 512'lik karelerle yürü
            t=min(512,h,w);K+=[(xx,yy,t)for yy in range(max(0,y-t//4),max(y-t//4,0)+b+t//2,t//2)for xx in range(max(0,x-t//4),max(x-t//4,0)+a+t//2,t//2)]
        else:K.append((int(x+a/2-s/2),int(y+b/2-s/2),s))
    kalan=(m>.3).astype(F)
    for x,y,s in K:
        x,y=int(np.clip(x,0,w-s)),int(np.clip(y,0,h-s));z=(slice(y,y+s),slice(x,x+s));mm=kalan[z]
        if mm.max()<.3:continue
        i=cv2.resize(o[z],(512,512),interpolation=cv2.INTER_AREA if s>512 else cv2.INTER_CUBIC).clip(0,1);k=(cv2.resize(mm,(512,512))>.05).astype(F);r=_onnx('lama').run(None,{'image':i.transpose(2,0,1)[None],'mask':k[None,None]})[0][0].transpose(1,2,0)
        if r.max()>2:r=r/255
        r=cv2.resize(np.clip(r,0,1).astype(F),(s,s),interpolation=cv2.INTER_CUBIC);q=np.clip(bul(cv2.dilate(mm,np.ones((3,3))),1.5),0,1)[...,None];o[z]=np.clip(o[z]*(1-q)+r*q,0,1);Q[z]=1-(1-Q[z])*(1-q[...,0]);kalan[z]=0
    return o,Q
def buyut(u,uzun,model='high-fidelity-4x',log=print,kare=192,pay=20,gec=8,ayrinti=.85,harita=None):   # u: kodlanmış RGB float 0-1. Real-ESRGAN ×4, örtüşen kareler yumuşak geçişle; kaldığı yerden devam eder
    asil=u=(u.astype(F)/255 if u.dtype==np.uint8 else u.astype(F));H,Wd=u.shape[:2];s=uzun/max(H,Wd);bh,bw=round(H*s),round(Wd*s);buy=lambda x,i:cv2.resize(x,(bw,bh),interpolation=i);duz=buy(asil,cv2.INTER_CUBIC)
    if s<=1.5 or ayrinti<=0:return np.clip(duz,0,1)                # gerçek piksel zaten yeterli: model uydurmasın
    import ncnn;g=min(1,max(uzun/4,2560)/max(H,Wd))
    if g<1:u=cv2.resize(u,None,fx=g,fy=g,interpolation=cv2.INTER_AREA)
    u=np.clip(u,0,1);h,w=u.shape[:2];kok=tempfile.gettempdir();kls=f"{kok}/buyut_{hashlib.md5(u.tobytes()+f'{model},{kare},{pay},v2'.encode()).hexdigest()[:12]}";os.makedirs(kls,exist_ok=True)
    n=ncnn.Net();n.opt.num_threads=os.cpu_count();n.load_param(f'{M}/{model}.param');n.load_model(f'{M}/{model}.bin');p=cv2.copyMakeBorder(u,pay,pay+kare,pay,pay+kare,cv2.BORDER_REFLECT_101)
    o=np.zeros((h*4,w*4,3),F);T=np.zeros((h*4,w*4,1),F);K=[(y,x)for y in range(0,h,kare)for x in range(0,w,kare)];t=time.time();G=gec*4;r1=np.clip((np.arange(kare*4+2*G)+.5)/(2*G),0,1);r1=np.minimum(r1,r1[::-1]).astype(F);ag=(r1[:,None]*r1[None])[...,None];ic=pay*4-G
    for i,(y,x)in enumerate(K):
        yol=f'{kls}/{y}_{x}.npy'
        if os.path.exists(yol):z=np.load(yol)
        else:
            a=np.ascontiguousarray(p[y:y+kare+2*pay,x:x+kare+2*pay].transpose(2,0,1));m=ncnn.Mat(a).clone();e=n.create_extractor();e.input('data',m);_,r=e.extract('output');r=np.array(r)
            if not(np.isfinite(r).all()and np.abs(r).max()<4):raise RuntimeError(f'büyütme bozuk çıktı {y},{x}')
            z=np.clip(r,0,1).transpose(1,2,0)[ic:-ic,ic:-ic].astype(np.float16);np.save(yol+'.tmp.npy',z);os.replace(yol+'.tmp.npy',yol)
        y0,x0=y*4-G,x*4-G;a,b,c,d=max(y0,0),min(y0+z.shape[0],h*4),max(x0,0),min(x0+z.shape[1],w*4);d_=(slice(a-y0,b-y0),slice(c-x0,d-x0));o[a:b,c:d]+=z[d_].astype(F)*ag[d_];T[a:b,c:d]+=ag[d_]
        if i%20==0:log(f'  büyütme {i+1}/{len(K)} kare, {time.time()-t:.0f} sn',flush=True)
    o/=np.maximum(T,1e-6);del T,p
    if o.shape[:2]!=(bh,bw):o=buy(o,cv2.INTER_AREA if bw<o.shape[1]else cv2.INTER_CUBIC)
    if harita is not None:asil=asil-(asil-bul(asil,1.))*(1-harita[...,None]);duz=buy(asil,cv2.INTER_CUBIC)   # tende piksel kafesi büyütülmesin, dokuyu tane verir
    y=asil.mean(-1);kok_=lambda d:np.sqrt(bul(d*d,3.));y1=bul(y,.8);ince,orta=kok_(y-y1),kok_(y1-bul(y,2.4))   # netlik haritası: asılda net olmayan (bulanık arka plan) yere model çizgi uydurmasın
    k=adim(.3,.6,ince/(orta+2e-3))*adim(.0012,.004,ince);k=bul(cv2.erode(k,np.ones((5,5))),1.5)*F(ayrinti)
    if harita is not None:k=k*harita
    ks=np.ones((3,3));al,ust=[buy(q,cv2.INTER_LINEAR)for q in(cv2.erode(asil,ks)-F(.015),cv2.dilate(asil,ks)+F(.015))]   # komşu gerçek piksellerin aralığı dışına çıkamaz: siyah kontur/hale olmaz
    o=np.minimum(np.maximum(o,al),ust);del al,ust;o=duz+(o-duz)*buy(k,cv2.INTER_LINEAR)[...,None]
    for _ in range(2):
        d=asil-cv2.resize(o,(Wd,H),interpolation=cv2.INTER_AREA)
        if harita is not None:dl=bul(d,2.);d=dl+(d-dl)*.6*harita[...,None]
        o+=buy(d,cv2.INTER_CUBIC)   # geri izdüşüm: sonuç küçültülünce aslıyla aynı kalır, renk/ışık/gerçek ayrıntı kaymaz
    return np.clip(o,0,1)
# ---------- fotoğraf ----------
def icc_yap(ad,m):                                  # küçük v4 matris profili (sRGB eğrisi)
    f=lambda v:struct.pack('>i',int(round(v*65536)));xyz=lambda v:b'XYZ \0\0\0\0'+b''.join(map(f,v));ml=lambda t:b'mluc\0\0\0\0'+struct.pack('>II2s2sII',1,12,b'en',b'US',len(t)*2,28)+t.encode('utf-16-be')
    e=b'para\0\0\0\0\0\3\0\0'+b''.join(map(f,(2.4,1/1.055,.055/1.055,1/12.92,.04045)));ch=b'sf32\0\0\0\0'+b''.join(map(f,(1.04788,.02292,-.05022,.02959,.99048,-.01707,-.00925,.01508,.75168)))
    T=[(b'desc',ml(ad)),(b'cprt',ml('CC0')),(b'wtpt',xyz((.9642,1,.8249))),(b'chad',ch)]+[(k,xyz(m[:,i]))for i,k in enumerate((b'rXYZ',b'gXYZ',b'bXYZ'))]+[(k,e)for k in(b'rTRC',b'gTRC',b'bTRC')];o=132+12*len(T);tb=struct.pack('>I',len(T));d=b''
    for k,v in T:v+=b'\0'*(-len(v)%4);tb+=k+struct.pack('>II',o+len(d),len(v));d+=v
    n=o+len(d);return struct.pack('>I4sI4s4s4s6H4s4sIIIQI',n,b'\0\0\0\0',0x04300000,b'mntr',b'RGB ',b'XYZ ',2026,1,1,0,0,0,b'acsp',b'\0'*4,0,0,0,0,0)[:68]+b''.join(map(f,(.9642,1,.8249)))+b'\0'*48+tb+d
ICC_P3,ICC_S=icc_yap('Display P3',P3XYZ),icc_yap('sRGB',SXYZ)
def icc_coz(p):                                     # matris profilini kayıpsız float çözer; (RGB->doğrusal P3 matrisi, eğriler)
    if p[16:20]!=b'RGB ' or b'A2B0' in p[128:132+12*struct.unpack('>I',p[128:132])[0]]:return None
    t={p[i:i+4]:struct.unpack('>II',p[i+4:i+12])for i in range(132,132+12*struct.unpack('>I',p[128:132])[0],12)};s15=lambda o,n:np.array(struct.unpack(f'>{n}i',p[o:o+4*n]))/65536
    if not all(k in t for k in(b'rXYZ',b'gXYZ',b'bXYZ',b'rTRC',b'gTRC',b'bTRC')):return None
    def egri_(o):
        if p[o:o+4]==b'curv':
            n=struct.unpack('>I',p[o+8:o+12])[0]
            if n==0:return lambda x:x
            v=np.array(struct.unpack(f'>{n}H',p[o+12:o+12+2*n]));return(lambda x:np.power(np.maximum(x,0),v[0]/256))if n==1 else(lambda x:np.interp(x,np.linspace(0,1,n),v/65535))
        k=struct.unpack('>H',p[o+8:o+10])[0];g,a,b,c,d,e,f=(list(s15(o+12,(1,3,4,5,7)[k]))+[0]*7)[:7]
        if k==0:return lambda x:np.power(np.maximum(x,0),g)
        if k<3:return lambda x:np.where(x>=-b/a,np.power(np.maximum(a*x+b,0),g),0)+(c if k==2 else 0)
        return lambda x:np.where(x>=d,np.power(np.maximum(a*x+b,0),g)+(e if k==4 else 0),c*x+(f if k==4 else 0))
    return np.linalg.inv(P3XYZ)@np.stack([s15(t[k][0]+8,3)for k in(b'rXYZ',b'gXYZ',b'bXYZ')],1),[egri_(t[k][0])for k in(b'rTRC',b'gTRC',b'bTRC')]
def p3_yap(x,p):                                    # kodlanmış RGB float + profil -> doğrusal P3
    c=None
    if p:
        try:c=icc_coz(p)
        except Exception as h:print('renk profili okunamadı, sRGB sayıldı:',h)
    if c is None:return p3e(dogrusal(x))
    return np.maximum(np.stack([c[1][i](x[...,i]).astype(F)for i in range(3)],-1)@c[0].T.astype(F),0)
def _yon(x,n):                                      # EXIF yönü
    if n in(5,6,7,8):x=x.swapaxes(0,1)
    if n in(2,3,6,7):x=x[:,::-1]
    if n in(3,4,7,8):x=x[::-1]
    return np.ascontiguousarray(x)
def oku(yol):
    e=os.path.splitext(yol)[1].lower()
    if e in('.dng','.cr2','.cr3','.nef','.arw','.raf','.rw2','.orf','.pef','.srw','.nrw'):
        import rawpy
        with rawpy.imread(yol)as r:x=r.postprocess(gamma=(1,1),no_auto_bright=True,output_bps=16,use_camera_wb=True,output_color=rawpy.ColorSpace.P3D65,highlight_mode=rawpy.HighlightMode.Blend)
        x=x.astype(F)/65535;return x*F(.8/max(np.percentile(isik(x),99),1e-3)),None
    from PIL import Image,ImageOps,ImageCms;import io;p=ex=None
    if e in('.heic','.heif'):                       # 10 bit iPhone HEIC 16 bit okunur; yönü libheif uygular
        import pillow_heif;i=pillow_heif.open_heif(yol,convert_hdr_to_8bit=False);x=np.asarray(i);ex=Image.Exif();i.info.get('exif')and ex.load(i.info['exif']);p=i.info.get('icc_profile');x=x.astype(F)/np.iinfo(x.dtype).max;x=x if x.ndim==3 else np.dstack([x]*3)
        return p3_yap(x[...,:3],p),ex
    if e in('.tif','.tiff','.png'):
        x=cv2.imread(yol,cv2.IMREAD_UNCHANGED);yon=1
        try:i=Image.open(yol);p=i.info.get('icc_profile');ex=i.getexif();yon=ex.get(274,1)
        except Exception:pass
        if x is None:raise ValueError('okunamadı: '+yol)
        if x.dtype!=np.uint8 or(e!='.png'and p is None):
            x=np.dstack([x]*3)if x.ndim==2 else x;al=x[...,3:4]if x.shape[2]==4 else None;fl=x.dtype.kind=='f';b=1. if fl else np.iinfo(x.dtype).max;x=x[...,2::-1].astype(F)/F(b)
            if al is not None:al=al.astype(F)/F(b);x=x*al+(1-al)
            return _yon(p3e(np.maximum(x,0))if fl and not p else p3_yap(x,p),yon),ex
    i=Image.open(yol);x=i.getexif();p=i.info.get('icc_profile');i=ImageOps.exif_transpose(i)
    if i.mode in('RGBA','LA','P','PA'):i=i.convert('RGBA');z=Image.new('RGBA',i.size,'white');i=Image.alpha_composite(z,i).convert('RGB')
    if p and(i.mode in('CMYK','L')or icc_coz(p)is None):   # CMYK, gri ya da tablo profili
        try:i=ImageCms.profileToProfile(i,ImageCms.ImageCmsProfile(io.BytesIO(p)),ImageCms.ImageCmsProfile(io.BytesIO(ICC_P3)),outputMode='RGB');p=ICC_P3
        except Exception as h:print('renk profili okunamadı, sRGB sayıldı:',h);p=None
    return p3_yap(np.asarray(i.convert('RGB')).astype(F)/255,p),x
def birlestir(yollar,sure):                         # farklı pozlanmış karelerden gerçek HDR; sure: pozlama süreleri (sn)
    k=[oku(y)[0]for y in yollar];o=int(np.argsort(sure)[len(sure)//2]);u=[(srgb(np.clip(isik(a),0,1))*255).astype(np.uint8)for a in k];mtb=cv2.createAlignMTB();T=P=0
    for j,(v,s)in enumerate(zip(k,sure)):
        if j!=o:dx,dy=mtb.calculateShift(u[o],u[j]);v=cv2.warpAffine(v,np.array([[1,0,dx],[0,1,dy]],F),v.shape[1::-1],borderMode=cv2.BORDER_REPLICATE)
        q=srgb(np.maximum(v,srgbye(v)));w=np.exp(-((srgb(isik(v))[...,None]-.5)/.22)**2)+1e-4;w=w if s==min(sure)else np.where(q.max(-1,keepdims=True)>.98,1e-7,w);T=T+w*v*F(sure[o]/s);P=P+w
    return Foto((T/P).astype(F),uzay='p3',gercek=True)
class Foto:
    def __init__(s,yol,uzay='srgb',gercek=False):    # dizi verilirse doğrusal sRGB (ya da uzay='p3'); gercek: içerik gerçek HDR
        s.ham,s.exif=(p3e(yol.astype(F))if uzay=='srgb'else yol.astype(F),None)if isinstance(yol,np.ndarray)else oku(yol);s.gercek=gercek;s.sq=np.zeros(s.ham.shape[:2],F);s.arkasiz=False;s.a=s.ham.copy();s.K=[];s._b={}
    @property
    def u(s):return (np.clip(srgb(srgbye(omuz(s.a))),0,1)*255+.5).astype(np.uint8)
    @property
    def u0(s):return (np.clip(srgb(srgbye(s.ham)*F(min(4,max(1,.3/max(np.median(isik(s.ham)),1e-3))))),0,1)*255+.5).astype(np.uint8)   # yapay zekâ karanlıkta da görsün
    def bellek(s,ad,g):
        if ad not in s._b:s._b[ad]=g()
        return s._b[ad]
    def incelt(s,m,r=.004,e=1e-4):return np.clip(kılavuz(srgb(np.clip(s.ham,0,1)),m,boy(m)*r,e),0,1)
    def yuz(s):return s.bellek('yuz',lambda:yuzler(s.u0))
    def poligon(s,ix,genis=0.,yumus=.01):           # yüz noktalarından maske
        T=np.zeros(s.ham.shape[:2],F)
        for l in s.yuz():
            en=np.ptp(l[:,0]);m=np.zeros_like(T)
            for i in ix:q=cv2.convexHull(l[i]);c=q.mean(0);cv2.fillConvexPoly(m,np.round(c+(q-c)*(1+genis)).astype(int),1.,cv2.LINE_AA)
            T=np.maximum(T,bul(m,en*yumus))
        return T
    GOZ=[[33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246],[263,249,390,373,374,380,381,382,362,398,384,385,386,387,388,466]];KAS=[[70,63,105,66,107,55,65,52,53,46],[300,293,334,296,336,285,295,282,283,276]]
    AGIZ=[[61,146,91,181,84,17,314,405,321,375,291,409,270,269,267,0,37,39,40,185]];ICAGIZ=[[78,95,88,178,87,14,317,402,318,324,308,415,310,311,312,13,82,81,80,191]];BURUN=[[64,98,97,2,326,327,294,1]];ALTGOZ=[[33,7,163,144,145,153,154,155,133,112,232,231,230,229,228,31],[263,249,390,373,374,380,381,382,362,341,452,451,450,449,448,261]]
    def maske(s,ad,**k):
        g=lambda:s._maske(ad,**k);return s.bellek(ad+str(sorted(k.items())),g)
    def _maske(s,ad,x=.5,y=.5,a=0.,b=1.,en=.1,ton_=0,yon='ust'):
        h,w=s.ham.shape[:2]
        if ad=='konu':return s.incelt(konu_ayir(s.u0),.003)
        if ad=='arka':return 1-s.maske('konu')
        if ad in('sac','ten','yuzten','kiyafet'):
            def B():
                r=bolgeler(s.u0)                    # önce bütün kare, sonra her yüzün çevresi daha ince; kenarı yumuşak karışır
                for l in s.yuz():
                    x0,y0=l.min(0);x1,y1=l.max(0);p=max(x1-x0,y1-y0);q=tuple(int(v)for v in(max(0,x0-p),max(0,y0-p),min(w,x1+p),min(h,y1+p*1.5)))
                    if min(q[2]-q[0],q[3]-q[1])<32:continue
                    k=np.zeros((h,w),F);k[q[1]:q[3],q[0]:q[2]]=1;k=cv2.copyMakeBorder(k,1,1,1,1,cv2.BORDER_REPLICATE);g=max(3,int(p*.25))|1;k=cv2.blur(cv2.erode(k,np.ones((g,g))),(g,g))[1:-1,1:-1];r=r*(1-k)+bolgeler(s.u0,q)*k
                return r
            r=s.bellek('bolge',B);return s.incelt({'sac':r[1],'ten':r[2]+r[3],'yuzten':r[3],'kiyafet':r[4]}[ad])
        if ad=='yuzduz':return np.clip(s.maske('yuzten')-s.poligon(s.GOZ+s.KAS+s.AGIZ,.3)-s.poligon(s.BURUN,.1),0,1)
        if ad in('goz','dudak','altgoz','dis'):return {'goz':lambda:s.poligon(s.GOZ,-.05,.006),'dudak':lambda:np.clip(s.poligon(s.AGIZ)-s.poligon(s.ICAGIZ),0,1),'altgoz':lambda:np.clip(s.poligon(s.ALTGOZ,0,.02)-s.poligon(s.GOZ,.15),0,1),'dis':lambda:s.poligon(s.ICAGIZ)*adim(.25,.5,srgb(isik(s.ham)))}[ad]()
        if ad=='gokyuzu':                           # üst kenara bağlı, düz dokulu, mavi/parlak bölge; konu hariç
            v=srgb(np.clip(s.ham,0,1));q=isik(v);d=bul(np.abs(q-bul(q,boy(q)/500)),boy(q)/300);mavi=v[...,2]-v[...,0];c=((q>.45)|((mavi>.03)&(q>.2)))&(d<.05)&(s.maske('konu')<.5)
            c=cv2.morphologyEx(c.astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5)));c=cv2.morphologyEx(c,cv2.MORPH_CLOSE,np.ones((max(9,h//40)|1,)*2));n,l=cv2.connectedComponents(c);t=np.bincount(l[:max(2,h//50)].ravel(),minlength=n);t[0]=0;m=np.isin(l,np.where(t>w*.01)[0]).astype(F);m=np.maximum(m,cv2.dilate(m,np.ones((int(w*.045)|1,)*2))*adim(.42,.58,q));return s.incelt(m*(1-s.maske('konu')),.003)
        if ad=='nokta':return s.incelt(cv2.resize(noktadan(s.u0,x,y),(w,h)))
        if ad=='parlak':return bul(adim(a,b,srgb(isik(s.ham))),2)
        if ad=='daire':Y,X=np.mgrid[0:h,0:w].astype(F);return 1-adim(en*.4,en,np.hypot(X/w-x,(Y/h-y)*h/w))
        if ad=='gecis':t=np.linspace(0,1,h,dtype=F)[:,None]*np.ones((1,w),F)if yon in('ust','alt')else np.linspace(0,1,w,dtype=F)[None]*np.ones((h,1),F);t=adim(a,b,t);return t if yon in('alt','sag')else 1-t
        raise ValueError('bilinmeyen maske: '+ad)
    def cizgi(s,noktalar,kalin=.006):h,w=s.ham.shape[:2];m=np.zeros((h,w),F);cv2.polylines(m,[np.round(np.array(noktalar)*[w,h]).astype(np.int32)],False,1.,max(1,int(kalin*w)),cv2.LINE_AA);return m
    def tel(s,noktalar,bant=.03,kalin=.012,esik=.035): # kabaca çizilen kablo/çatlak/saç telini bant içinde kendi bulur
        q=srgb(isik(s.ham)).astype(F);n=int(kalin*q.shape[1])|1;k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(n,n));d=np.maximum(cv2.morphologyEx(q,cv2.MORPH_BLACKHAT,k),0)
        m=((d>esik)&(s.cizgi(noktalar,bant)>.5)).astype(np.uint8);m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((n,n)));c,l,st,_=cv2.connectedComponentsWithStats(m);return np.isin(l,[i for i in range(1,c)if max(st[i][2:4])>n*2]).astype(F)
    def isik_maske(s,m,a=.5,b=.8):return m*(1-adim(a,b,srgb(isik(bul(s.ham,1)))))   # maskeyi zaten parlak yerlerden çeker, saç çevresinde hale olmaz
    def katman(s,ad,islem,maske=None,opak=1.):      # islem: ayar ya da ayar listesi
        b=s.a
        for i in(islem if isinstance(islem,(list,tuple))else[islem]):b=np.maximum(i(b,s),0).astype(F)
        assert np.isfinite(b).all(),ad;m=opak if maske is None else(maske*opak)[...,None];s.a=(s.a+(b-s.a)*m).astype(F);s.K.append(ad);return s
    def sil(s,maske,buyume=.002):                   # nesne silme; patlak parlaklıklar (>1) korunur
        m=cv2.dilate((maske>.3).astype(F),np.ones((max(3,int(boy(maske)*buyume)*2+1),)*2));r,q=lama(np.clip(srgb(omuz(s.a)),0,1),m);s.a=np.where(q[...,None]>1e-3,ters_omuz(dogrusal(r)),s.a).astype(F);s.sq=np.maximum(s.sq,q);s.K.append('sil');return s
    def leke(s,esik=3.6,en_cok=30,altyuz=True):      # sivilce/leke bulup siler; ben ve kalıcı izleri silmemek için esik yükselt
        m=s.maske('yuzduz')>.9;h,w=m.shape;s.lekeler=[]
        if not s.yuz()or m.sum()<100:return s
        L=cv2.cvtColor(srgb(np.clip(s.ham/max(np.percentile(isik(s.ham)[m],90),.01)*.5,0,1)),cv2.COLOR_RGB2LAB);T=np.zeros((h,w),F)
        for l in s.yuz():
            en=np.ptp(l[:,0]);z=np.zeros((h,w),np.uint8);cv2.fillConvexPoly(z,cv2.convexHull(l.astype(np.int32)),1);z=cv2.erode(z,np.ones((int(en*.06)|1,)*2))
            if not altyuz:z[int(l[2,1]):]=0
            v=m&(z>0)
            if v.sum()<100:continue
            d=(bul(L[...,1],en*.007)-bul(L[...,1],en*.03))+.7*(bul(L[...,0],en*.03)-bul(L[...,0],en*.007));t=d[v];e=np.median(t)+esik*1.4826*np.median(np.abs(t-np.median(t)));B=[];R=int(en*.055);tepe=(d>=cv2.dilate(d,np.ones((int(en*.03)|1,)*2)))&v&(d>e)
            for y,x in zip(*np.where(tepe)):        # her tepe: yarı yüksekliği küçük ve yuvarlak bir ada mı
                if min(x,y,w-1-x,h-1-y)<=R:continue
                k=d[y-R:y+R+1,x-R:x+R+1];_,lb,st,c=cv2.connectedComponentsWithStats((k>d[y,x]*.45).astype(np.uint8));i=lb[R,R];a,b,A=st[i][2],st[i][3],st[i][4]
                if max(a,b)<en*.07 and max(a,b)<2.2*min(a,b)and A>.5*a*b and A>(en*.006)**2:B.append((float(d[y,x]),(x-R+c[i][0],y-R+c[i][1]),max(a,b)))
            for g,c_,r in sorted(B,key=lambda q:-q[0])[:en_cok]:cv2.circle(T,tuple(int(v)for v in c_),int(r*.75+en*.006),1.,-1);s.lekeler.append((int(c_[0]),int(c_[1]),round(g,1)))
        if T.any():s.sil(T,0)
        return s
    def yumusat(s,k=.35):return s.katman('cilt',cilt(k),s.maske('yuzduz'))
    def goz(s,k=.35):return s.katman('göz',[pozlama(k*.8),netlik(k,.004),doygunluk(k*.4)],s.maske('goz')).katman('göz altı',pozlama(k*.45),s.maske('altgoz'))
    def arka_bulanik(s,k=.008):m=s.maske('konu');return s.katman('arka plan bulanık',bulanik(k,disari=m),1-m)
    def telli_konu(s,uzak=.035,yakin=.01):           # konu maskesi + maskenin kaçırdığı tek tek saç telleri
        def g():
            m=s.maske('konu');h=(s.maske('sac')>.5).astype(np.uint8);D=cv2.distanceTransform(1-h,cv2.DIST_L2,5)/boy(m);q=srgb(isik(s.ham));u=boy(m)/2048;d=np.abs(q-cv2.medianBlur(q.astype(F),5)if u<1.5 else q-bul(q,3*u));g_=cv2.dilate(s.maske('gokyuzu'),np.ones((5,5)))
            halka=np.maximum((1-adim(uzak*.5,uzak,D))*g_,1-adim(yakin*.4,yakin,D));return np.maximum(m,np.clip(bul(cv2.dilate(adim(.012,.05,d),np.ones((3,3))),.8*u),0,1)*halka)
        return s.bellek('telli',g)
    def derinlik(s,noktalar,guc=2.):                # (x,y,uzaklık 0-1) noktalarından yumuşak derinlik haritası
        h,w=s.ham.shape[:2];Y,X=np.mgrid[0:72,0:128].astype(F);P=np.array(noktalar,F);W_=np.stack([1/(((X/127-x)*w/h)**2+(Y/71-y)**2+4e-3)**guc for x,y,_ in P]);d=(W_*P[:,2,None,None]).sum(0)/W_.sum(0);return np.clip(cv2.resize(d.astype(F),(w,h),interpolation=cv2.INTER_CUBIC),0,1)
    def mercek_bulanik(s,k=.0075,derinlik=1.):m=s.telli_konu();return s.katman('mercek',mercek(k,derinlik,s.maske('konu')),1-m)
    def ten_maske(s):return np.clip(s.maske('ten')-s.poligon(s.GOZ,.1)-s.poligon(s.AGIZ,.12)-.7*s.poligon(s.KAS,.1),0,1)
    def goz_canlandir(s,k=.5):                      # göz: beyazı temizler, iris kontrastı ve var olan ışık noktası; parlak yeşil boya yok
        m=s.maske('goz');o=float(np.median(isik(s.a)[m>.8]))if(m>.8).any()else .1
        return s.katman('göz',[pozlama(.5*k),kontrast(.7*k,o*2**(.5*k)),netlik(.8*k,.004),doygunluk(-.15*k)],m).katman('göz altı',pozlama(.4*k),s.maske('altgoz'))
    def arka_degis(s,yol_ya_da_renk):
        h,w=s.a.shape[:2];y=yol_ya_da_renk
        if isinstance(y,str):b=oku(y)[0];o=max(h/b.shape[0],w/b.shape[1]);b=cv2.resize(b,None,fx=o,fy=o,interpolation=cv2.INTER_AREA if o<1 else cv2.INTER_CUBIC);i,j=(b.shape[0]-h)//2,(b.shape[1]-w)//2;b=np.maximum(b[i:i+h,j:j+w],0)
        else:b=np.ones_like(s.a)*p3e(dogrusal(np.array(y,F)))
        s.arkasiz=True;m=s.maske('konu');on=s.a*m[...,None];p=bul(on,boy(m)*.004)/np.maximum(bul(m,boy(m)*.004),1e-3)[...,None];k=adim(.0,.95,m)[...,None];s.a=((s.a*k+p*(1-k))*m[...,None]+b*(1-m[...,None])).astype(F);s.K.append('arka plan');return s   # kenarda konu rengi yayılır, eski arka plan saçakta kalmaz
    def geometri(s,aci=0.,kirp=None):               # aci derece; kirp (x0,y0,x1,y1) 0-1
        def g(a):
            h,w=a.shape[:2]
            if aci:t=np.deg2rad(abs(aci));o=max(np.cos(t)+h/w*np.sin(t),np.cos(t)+w/h*np.sin(t));a=cv2.warpAffine(a,cv2.getRotationMatrix2D((w/2,h/2),aci,o),(w,h),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
            if kirp:a=a[int(kirp[1]*h):int(kirp[3]*h),int(kirp[0]*w):int(kirp[2]*w)]
            return np.maximum(a,0)
        s.a,s.ham,s.sq=g(s.a),g(s.ham),g(s.sq);s._b={};return s
    def oto(s,guc=1.):                              # hızlı akıllı düzeltme: beyaz ayarı, yüz ışığı, ton, renk
        s.katman('beyaz ayarı',beyaz(.35*guc));Y=isik(s.a);y=s.yuz();m=s.maske('yuzten')>.7 if y else np.ones(Y.shape,bool)
        ev=float(np.clip(np.log2((.23 if y else .16)/max(np.median(Y[m]),1e-3)),-1,3))*.75*guc;genel=np.clip(ev*.3,-.5,.6);s.katman('genel ışık',pozlama(genel))
        if y:s.katman('konu ışığı',pozlama(ev-genel),s.isik_maske(s.maske('konu')))
        return s.katman('ton',[ton(.22*guc,-.35*guc),netlik(.25*guc),doygunluk(.03,.22*guc),kontrast(.08*guc)])
    # ---------- çıktı ----------
    def hdr_kazanc(s,L,hdr):                        # parlaklık kazancı haritası (1 = beyaz kâğıt)
        a=s.a;Y=isik(L);gk=np.clip(isik(a)/Y,1,hdr)
        if s.gercek:return gk.astype(F)              # gerçek HDR: ölçülen ışık, tahmin eklenmez
        n=boy(a);t=np.clip(kılavuz(Y,Y,n*.004,1e-3),0,1);h0=np.clip(isik(s.ham),0,1)
        if s.sq.any():                               # silinen nesnenin izi HDR haritasında kalmasın
            v=np.clip(cv2.dilate(s.sq,np.ones((5,5)))*3,0,1);b=n*.006;h0=h0*(1-v)+v*bul(h0*(1-v),b)/np.maximum(bul(1-v,b),1e-3)
        if s.arkasiz:h0=h0*s.maske('konu')
        h0=np.clip(kılavuz(h0,h0,n*.008,4e-3),0,1);e=np.maximum(adim(.6,1.,t),.75*adim(.5,1.,h0)*adim(.2,.55,t))   # asılda patlamış ışık kaynağı da sayılır
        alan=bul(e,n*.06)   # geniş parlak yüzey (bulutlu gök, duvar) az, küçük ışık/yansıma çok açılır
        k=1+(hdr-1)*e**1.3*(1-.8*adim(.05,.5,alan))
        if s.yuz():k=1+(k-1)*(1-.75*np.clip(s.maske('ten'),0,1))   # ten lamba gibi parlamasın
        return np.maximum(k,np.minimum(gk,hdr)).astype(F)
    def kaydet(s,taban,uzun=None,hdr=4.,model='high-fidelity-4x',tiff=True,son=keskin(.35),q=96,ayrinti=.85,tane=.5):
        """taban.jpg (sRGB) + taban_hdr.jpg (Ultra HDR, Display P3; eski ekranda normal görünür) + taban.tif (16 bit, Display P3). uzun: 7680 = 8K. hdr: en parlak yer beyazın kaç katı. ayrinti: modelin uydurma payı 0-1, tane: 8K'da ince film dokusu 0-1"""
        from PIL import Image;o=os.path.dirname(taban);o and os.makedirs(o,exist_ok=True);a=s.a;L=omuz(a);ht=None;kaz=s.hdr_kazanc(L,hdr)if hdr and hdr>1 else np.ones(L.shape[:2],F)
        if uzun and uzun>boy(a)*1.02:
            kat=uzun/boy(a);ht=None
            if s.yuz():ht=1-.8*np.clip(s.maske('ten')-s.poligon(s.GOZ+s.KAS,.12)-s.poligon(s.AGIZ),0,1)   # ten: model ve keskinlik düşük; göz, kaş, saç, dudak tam
            L=dogrusal(buyut(np.clip(srgb(L),0,1),uzun,model,ayrinti=ayrinti,harita=ht));h,w=L.shape[:2];kaz=cv2.resize(kaz,(w,h),interpolation=cv2.INTER_CUBIC).clip(1,max(hdr or 1,1))
            if tane and kat>1.5:                    # büyütme yüzeyi düzleştirir: iki ölçekli parlaklık tanesi
                g=np.random.default_rng(7);n1=bul(g.standard_normal((h,w),F),.8);n2=bul(g.standard_normal((h,w),F),1.8);n1=n1/n1.std()*.6+n2/n2.std()*.8;v=isik(L);L*=np.exp2(F(tane*.045)*n1*np.exp(-((np.log2(v)+2.5)/2.5)**2))[...,None];del n1,n2,v
        elif uzun and uzun<boy(a):t=uzun/boy(a);L=cv2.resize(L,None,fx=t,fy=t,interpolation=cv2.INTER_AREA);kaz=cv2.resize(kaz,L.shape[1::-1],interpolation=cv2.INTER_AREA)
        if son:
            K=son(L,s)
            if ht is not None:g=cv2.resize(ht,L.shape[1::-1])[...,None];K=L+(K-L)*g
            L=K
        L=np.clip(L,0,1).astype(F);h,w=L.shape[:2];h,w=h//2*2,w//2*2;L,kaz=L[:h,:w],kaz[:h,:w];rng=np.random.default_rng(1)
        def sekiz(f):                               # 8 bit + titretme: gökyüzünde bant olmaz
            u=np.empty((h,w,3),np.uint8)
            for i in range(0,h,512):v=srgb(f(L[i:i+512]));u[i:i+512]=np.clip(v*255+rng.random(v.shape,F),0,255).astype(np.uint8)
            return u
        ex=Image.Exif()
        for k,v in dict(s.exif or{}).items():       # makine/tarih kalır; yön ve konum (GPS) yazılmaz
            if k in(271,272,305,306,315,33432):ex[k]=v
        if s.exif:
            alt=dict(s.exif.get_ifd(34665));alt={k:v for k,v in alt.items()if k not in(37500,40962,40963,40965,40961)};alt and ex.get_ifd(34665).update(alt)
        eb=ex.tobytes()if len(ex)or(s.exif and ex.get_ifd(34665))else b''
        Image.fromarray(sekiz(srgbye)).save(taban+'.jpg',quality=q,subsampling=0,icc_profile=ICC_S,exif=eb);C=[taban+'.jpg']
        if tiff:
            v=np.empty((h,w,3),np.uint16)
            for i in range(0,h,512):v[i:i+512]=(srgb(L[i:i+512])*65535+.5).clip(0,65535).astype(np.uint16)
            cv2.imwrite(taban+'.tif',v[...,::-1],[cv2.IMWRITE_TIFF_COMPRESSION,8]);del v;C.append(taban+'.tif')
            with tempfile.NamedTemporaryFile(suffix='.icc')as t:
                t.write(ICC_P3);t.flush();r=subprocess.run(['exiftool','-q','-overwrite_original','-icc_profile<='+t.name,taban+'.tif'],capture_output=True,text=True)if shutil.which('exiftool')else None
                if r is None or r.returncode:raise RuntimeError('TIFF renk profili yazılamadı (exiftool): '+(r.stderr if r else 'kurulu değil'))
        if hdr and hdr>1:
            with tempfile.TemporaryDirectory()as t:
                with open(t+'/h.raw','wb')as f1:
                    for i in range(0,h,512):z=np.ones((min(512,h-i),w,4),np.float16);z[...,:3]=L[i:i+512]*kaz[i:i+512,:,None];f1.write(z.tobytes())
                np.dstack([sekiz(lambda x:x),np.full((h,w),255,np.uint8)]).tofile(t+'/s.raw');ek=[]
                if eb:open(t+'/e','wb').write(eb);ek=['-x',t+'/e']
                r=subprocess.run([UHDR,'-m','0','-p',t+'/h.raw','-y',t+'/s.raw','-w',str(w),'-h',str(h),'-a','4','-b','3','-t','0','-R','1','-C','1','-c','1','-q',str(q),'-Q','95','-s','2','-M','0','-L',str(int(203*hdr)),'-k','1','-K',str(hdr),'-z',taban+'_hdr.jpg']+ek,capture_output=True,text=True)
                if r.returncode or not os.path.exists(taban+'_hdr.jpg'):raise RuntimeError('HDR yazılamadı: '+r.stdout[-400:]+r.stderr[-400:])
            C.append(taban+'_hdr.jpg')
        for c in C:print(f'{c}  {w}x{h}  {os.path.getsize(c)/1e6:.1f} MB')
        return C
    def karsilastir(s,yol,en=1600):
        a=(np.clip(srgb(srgbye(s.ham)),0,1)*255+.5).astype(np.uint8);b=s.u;t=en/a.shape[1];f=lambda x:cv2.resize(x,None,fx=t,fy=t,interpolation=cv2.INTER_AREA);y=a.shape[0]>a.shape[1]
        cv2.imwrite(yol,(np.hstack if y else np.vstack)([f(a),f(b)])[...,::-1],[cv2.IMWRITE_JPEG_QUALITY,92]);return s
