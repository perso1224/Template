"""Fotoğraf stüdyosu: bulut makinede kodla kullanılan, katman + maske mantığında fotoğraf düzeltme motoru.
Bütün işlem doğrusal ışıkta, float32 ve sınırsız aralıkta yapılır (1.0 = kâğıt beyazı, üstü HDR'ye kalır).
    f=Foto('a.jpg'); f.katman('yüz ışığı',pozlama(1.2),f.maske('konu')); f.kaydet('cikti',uzun=7680)"""
import os,sys,subprocess,tempfile,hashlib,functools
import numpy as np,cv2
B=os.path.dirname(os.path.abspath(__file__));M=os.environ.get('FOTO_MODEL',B+'/modeller');UHDR=os.environ.get('UHDR',B+'/araclar/ultrahdr_app')
W=np.array([.2126,.7152,.0722],np.float32);F=np.float32
def srgb(x):x=np.clip(x,0,None);return np.where(x<=.0031308,x*12.92,1.055*np.power(np.maximum(x,1e-8),1/2.4)-.055).astype(F)
def dogrusal(x):return np.where(x<=.04045,x/12.92,np.power((np.maximum(x,0)+.055)/1.055,2.4)).astype(F)
def isik(a):return np.maximum(a@W,1e-6)
def omuz(x,d=.8):                                   # parlakları kırpmadan yumuşakça beyaza indirir
    return np.where(x<=d,x,d+(1-d)*(1-np.exp(-(np.maximum(x,d)-d)/(1-d)))).astype(F)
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
    o=(isik(s)>.02)&(s.max(-1)<.95);e=np.power((g[o]**5).mean(0),1/5)/(np.power((g[o]**5).mean(0),1/5).mean())+np.power((s[o]**5).mean(0),1/5)/np.power((s[o]**5).mean(0),1/5).mean();k=(2/e)**guc;k/=k@W;return a*k.astype(F)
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
    m=max(1.,float(a.max()));u=(srgb(a/m)*255+.5).astype(np.uint8);L=cv2.cvtColor(u,cv2.COLOR_RGB2LAB);t=L.astype(F)
    t[...,0]+=(cv2.fastNlMeansDenoising(L[...,0],None,3+9*k,5,15).astype(F)-t[...,0])*min(1,k*1.4)
    for i in(1,2):t[...,i]+=(kılavuz(L[...,0]/255.,t[...,i]/255,max(4,boy(a)/400),2e-4)*255-t[...,i])*renkli
    t[...,0]*=100/255;t[...,1:]-=128;return dogrusal(np.clip(cv2.cvtColor(t,cv2.COLOR_LAB2RGB),0,1))*F(m) if m==1 else np.where(a>1,a,dogrusal(np.clip(cv2.cvtColor(t,cv2.COLOR_LAB2RGB),0,1))*F(m))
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
def lama(u,m,pay=1.8):                              # u: RGB uint8, m: 0-1 maske; her leke kendi çevresinden, yerel çözünürlükte doldurulur
    o=u.copy();h,w=m.shape;n,_,st,_=cv2.connectedComponentsWithStats((cv2.dilate(m,np.ones((9,9)))>.3).astype(np.uint8));K=[]
    for x,y,a,b,_ in sorted(st[1:],key=lambda q:-q[4]):
        s=int(min(max(a,b,170)*pay,h,w));L=max(a,b)
        if L*1.25>min(h,w)or(L>700 and min(a,b)<L*.5):  # uzun şeyler (kablo, direk): 512'lik karelerle yürü
            t=min(512,h,w);K+=[(xx,yy,t)for yy in range(max(0,y-t//4),max(y-t//4,0)+b+t//2,t//2)for xx in range(max(0,x-t//4),max(x-t//4,0)+a+t//2,t//2)]
        else:K.append((int(x+a/2-s/2),int(y+b/2-s/2),s))
    kalan=(m>.3).astype(F)
    for x,y,s in K:
        x,y=int(np.clip(x,0,w-s)),int(np.clip(y,0,h-s));z=(slice(y,y+s),slice(x,x+s));mm=kalan[z]
        if mm.max()<.3:continue
        i=cv2.resize(o[z],(512,512),interpolation=cv2.INTER_AREA if s>512 else cv2.INTER_CUBIC).astype(F)/255;k=(cv2.resize(mm,(512,512))>.05).astype(F);r=_onnx('lama').run(None,{'image':i.transpose(2,0,1)[None],'mask':k[None,None]})[0][0].transpose(1,2,0)
        if r.max()<=2:r=r*255
        r=cv2.resize(np.clip(r,0,255).astype(F),(s,s),interpolation=cv2.INTER_CUBIC);q=np.clip(bul(cv2.dilate(mm,np.ones((3,3))),1.5),0,1)[...,None];o[z]=np.clip(o[z]*(1-q)+r*q+.5,0,255).astype(np.uint8);kalan[z]=0
    return o
def buyut(u,uzun,model='high-fidelity-4x',log=print,kare=192,pay=12):   # Real-ESRGAN ailesi ×4, kare kare; kaldığı yerden devam eder
    import ncnn,time;h,w=u.shape[:2];g=max(1,uzun/4/max(h,w));g=uzun/4/max(h,w)if uzun/max(h,w)<4 else 1
    if g<1:u=cv2.resize(u,None,fx=g,fy=g,interpolation=cv2.INTER_AREA)
    h,w=u.shape[:2];kls=f"{tempfile.gettempdir()}/buyut_{hashlib.md5(u.tobytes()+model.encode()).hexdigest()[:12]}";os.makedirs(kls,exist_ok=True)
    n=ncnn.Net();n.opt.num_threads=os.cpu_count();n.load_param(f'{M}/{model}.param');n.load_model(f'{M}/{model}.bin');p=cv2.copyMakeBorder(u,pay,pay+kare,pay,pay+kare,cv2.BORDER_REFLECT_101)
    o=np.zeros((h*4,w*4,3),np.uint8);K=[(y,x)for y in range(0,h,kare)for x in range(0,w,kare)];t=time.time()
    for i,(y,x)in enumerate(K):
        yol=f'{kls}/{y}_{x}.png'
        if os.path.exists(yol):z=cv2.imread(yol)
        else:
            a=np.ascontiguousarray(p[y:y+kare+2*pay,x:x+kare+2*pay].transpose(2,0,1).astype(F)/255);m=ncnn.Mat(a).clone();e=n.create_extractor();e.input('data',m);_,r=e.extract('output');r=np.array(r)
            if not(np.isfinite(r).all()and np.abs(r).max()<4):raise RuntimeError(f'büyütme bozuk çıktı {y},{x}')
            z=(np.clip(r,0,1).transpose(1,2,0)[pay*4:-pay*4,pay*4:-pay*4]*255+.5).astype(np.uint8);cv2.imwrite(yol+'.tmp.png',z,[cv2.IMWRITE_PNG_COMPRESSION,1]);os.replace(yol+'.tmp.png',yol)
        o[y*4:(y+kare)*4,x*4:(x+kare)*4]=z[:min(kare,h-y)*4,:min(kare,w-x)*4]
        if i%20==0:log(f'  büyütme {i+1}/{len(K)} kare, {time.time()-t:.0f} sn',flush=True)
    s=uzun/max(o.shape[:2]);return o if abs(s-1)<1e-3 else cv2.resize(o,(round(o.shape[1]*s),round(o.shape[0]*s)),interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_CUBIC)

# ---------- fotoğraf ----------
def oku(yol):
    e=os.path.splitext(yol)[1].lower()
    if e in('.dng','.cr2','.cr3','.nef','.arw','.raf','.rw2','.orf'):
        import rawpy
        with rawpy.imread(yol)as r:x=r.postprocess(gamma=(1,1),no_auto_bright=True,output_bps=16,use_camera_wb=True,highlight_mode=rawpy.HighlightMode.Blend)
        x=x.astype(F)/65535;return x*F(.8/max(np.percentile(isik(x),99),1e-3)),None
    if e in('.tif','.tiff'):x=cv2.imread(yol,cv2.IMREAD_UNCHANGED);x=cv2.cvtColor(x[...,:3],cv2.COLOR_BGR2RGB);return dogrusal(x.astype(F)/np.iinfo(x.dtype).max),None
    from PIL import Image,ImageOps,ImageCms;import io
    if e in('.heic','.heif','.avif'):import pillow_heif;pillow_heif.register_heif_opener()
    i=Image.open(yol);x=i.getexif();i=ImageOps.exif_transpose(i);p=i.info.get('icc_profile')
    if i.mode in('RGBA','LA','P'):i=i.convert('RGBA');z=Image.new('RGBA',i.size,'white');i=Image.alpha_composite(z,i)
    i=i.convert('RGB')
    if p:
        try:i=ImageCms.profileToProfile(i,ImageCms.ImageCmsProfile(io.BytesIO(p)),ImageCms.createProfile('sRGB'),outputMode='RGB')
        except Exception as h:print('renk profili okunamadı, sRGB sayıldı:',h)
    return dogrusal(np.asarray(i).astype(F)/255),x
def birlestir(yollar,sure):                         # farklı pozlanmış karelerden gerçek HDR; sure: pozlama süreleri (sn)
    k=[oku(y)[0]for y in yollar];o=int(np.argsort(sure)[len(sure)//2]);u=[(srgb(np.clip(a,0,1))*255).astype(np.uint8)for a in k];cv2.createAlignMTB().process(u,u);T=P=0
    for v,s in zip(u,sure):a=v.astype(F)/255;w=np.exp(-((isik(a)[...,None]-.5)/.22)**2)+1e-4;w=np.where(a.max(-1,keepdims=True)>.98,1e-5,w);T=T+w*dogrusal(a)*F(sure[o]/s);P=P+w
    return Foto((T/P).astype(F))
class Foto:
    def __init__(s,yol):s.ham,s.exif=(yol,None)if isinstance(yol,np.ndarray)else oku(yol);s.a=s.ham.copy();s.K=[];s._b={}
    @property
    def u(s):return (np.clip(srgb(omuz(s.a)),0,1)*255+.5).astype(np.uint8)
    @property
    def u0(s):return (np.clip(srgb(s.ham*F(min(4,max(1,.3/max(np.median(isik(s.ham)),1e-3))))),0,1)*255+.5).astype(np.uint8)   # yapay zekâ karanlıkta da görsün
    def bellek(s,ad,g):
        if ad not in s._b:s._b[ad]=g()
        return s._b[ad]
    def incelt(s,m,r=.004,e=1e-4):return np.clip(kılavuz(srgb(np.clip(s.ham,0,1)),m,boy(m)*r,e),0,1)
    def yuz(s):return s.bellek('yuz',lambda:yuzler(s.u0))
    def poligon(s,ix,genis=0.,yumus=.01):           # yüz noktalarından maske
        m=np.zeros(s.ham.shape[:2],F)
        for l in s.yuz():
            en=np.ptp(l[:,0])
            for i in ix:q=cv2.convexHull(l[i]);c=q.mean(0);cv2.fillConvexPoly(m,np.round(c+(q-c)*(1+genis)).astype(int),1.,cv2.LINE_AA)
            m=bul(m,en*yumus)
        return m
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
                y=s.yuz();q=None
                if y:x0,y0=np.min([l.min(0)for l in y],0);x1,y1=np.max([l.max(0)for l in y],0);p=max(x1-x0,y1-y0);q=tuple(int(v)for v in(max(0,x0-p),max(0,y0-p),min(w,x1+p),min(h,y1+p*1.5)))
                return bolgeler(s.u0,q)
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
        m=cv2.dilate((maske>.3).astype(F),np.ones((max(3,int(boy(maske)*buyume)*2+1),)*2));u=s.u;r=lama(u,m);q=(np.abs(r.astype(int)-u).max(-1)>0)[...,None];s.a=np.where(q,dogrusal(r.astype(F)/255),s.a).astype(F);s.K.append('sil');return s
    def leke(s,esik=3.6,en_cok=30,altyuz=True):      # sivilce/leke bulup siler; ben ve kalıcı izleri silmemek için esik yükselt
        m=s.maske('yuzduz')>.9;h,w=m.shape;s.lekeler=[]
        if not s.yuz():return s
        L=cv2.cvtColor(srgb(np.clip(s.ham/max(np.percentile(isik(s.ham)[m],90),.01)*.5,0,1)),cv2.COLOR_RGB2LAB);T=np.zeros((h,w),F)
        for l in s.yuz():
            en=np.ptp(l[:,0]);z=np.zeros((h,w),np.uint8);cv2.fillConvexPoly(z,cv2.convexHull(l.astype(np.int32)),1);z=cv2.erode(z,np.ones((int(en*.06)|1,)*2))
            if not altyuz:z[int(l[2,1]):]=0
            v=m&(z>0);d=(bul(L[...,1],en*.007)-bul(L[...,1],en*.03))+.7*(bul(L[...,0],en*.03)-bul(L[...,0],en*.007));t=d[v];e=np.median(t)+esik*1.4826*np.median(np.abs(t-np.median(t)));B=[];R=int(en*.055);tepe=(d>=cv2.dilate(d,np.ones((int(en*.03)|1,)*2)))&v&(d>e)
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
    def arka_degis(s,yol_ya_da_renk):
        h,w=s.a.shape[:2];y=yol_ya_da_renk
        if isinstance(y,str):b=oku(y)[0];o=max(h/b.shape[0],w/b.shape[1]);b=cv2.resize(b,None,fx=o,fy=o,interpolation=cv2.INTER_AREA if o<1 else cv2.INTER_CUBIC);i,j=(b.shape[0]-h)//2,(b.shape[1]-w)//2;b=np.maximum(b[i:i+h,j:j+w],0)
        else:b=np.ones_like(s.a)*dogrusal(np.array(y,F))
        m=s.maske('konu');on=s.a*m[...,None];p=bul(on,boy(m)*.004)/np.maximum(bul(m,boy(m)*.004),1e-3)[...,None];k=adim(.0,.95,m)[...,None];s.a=((s.a*k+p*(1-k))*m[...,None]+b*(1-m[...,None])).astype(F);s.K.append('arka plan');return s   # kenarda konu rengi yayılır, eski arka plan saçakta kalmaz
    def geometri(s,aci=0.,kirp=None):               # aci derece; kirp (x0,y0,x1,y1) 0-1
        def g(a):
            h,w=a.shape[:2]
            if aci:t=np.deg2rad(abs(aci));o=max(np.cos(t)+h/w*np.sin(t),np.cos(t)+w/h*np.sin(t));a=cv2.warpAffine(a,cv2.getRotationMatrix2D((w/2,h/2),aci,o),(w,h),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
            if kirp:a=a[int(kirp[1]*h):int(kirp[3]*h),int(kirp[0]*w):int(kirp[2]*w)]
            return np.maximum(a,0)
        s.a,s.ham=g(s.a),g(s.ham);s._b={};return s
    def oto(s,guc=1.):                              # hızlı akıllı düzeltme: beyaz ayarı, yüz ışığı, ton, renk
        s.katman('beyaz ayarı',beyaz(.35*guc));Y=isik(s.a);y=s.yuz();m=s.maske('yuzten')>.7 if y else np.ones(Y.shape,bool)
        ev=float(np.clip(np.log2((.23 if y else .16)/max(np.median(Y[m]),1e-3)),-1,3))*.75*guc;genel=np.clip(ev*.3,-.5,.6);s.katman('genel ışık',pozlama(genel))
        if y:s.katman('konu ışığı',pozlama(ev-genel),s.isik_maske(s.maske('konu')))
        return s.katman('ton',[ton(.22*guc,-.35*guc),netlik(.25*guc),doygunluk(.03,.22*guc),kontrast(.08*guc)])
    # ---------- çıktı ----------
    def kaydet(s,taban,uzun=None,hdr=4.,model='high-fidelity-4x',tiff=True,son=keskin(.35),q=96):
        """taban.jpg (normal) + taban_hdr.jpg (Ultra HDR, eski ekranda normal görünür) + taban.tif (16 bit). uzun: 7680 = 8K. hdr: en parlak yer beyazın kaç katı"""
        o=os.path.dirname(taban);o and os.makedirs(o,exist_ok=True);a=s.a;L=omuz(a);Y=isik(L);kaz=1+(hdr-1)*adim(.55,1.,Y)**1.6;kaz=np.maximum(kaz,np.minimum(isik(a)/Y,hdr)).astype(F)
        if uzun and uzun>boy(a)*1.02:
            u=(np.clip(srgb(L),0,1)*255+.5).astype(np.uint8);b=buyut(u,uzun,model).astype(F)/255;h,w=b.shape[:2];dus=cv2.resize(srgb(L),(w,h),interpolation=cv2.INTER_CUBIC);r=boy(a)/w if w>=h else boy(a)/h
            fark=bul(dus,1.2/r)-bul(b,1.2/r);L=dogrusal(np.clip(b+fark,0,1));kaz=cv2.resize(kaz,(w,h),interpolation=cv2.INTER_LINEAR);del b,dus,fark   # renk ve ton 32 bit asıldan, ayrıntı modelden
        elif uzun and uzun<boy(a):t=uzun/boy(a);L=cv2.resize(L,None,fx=t,fy=t,interpolation=cv2.INTER_AREA);kaz=cv2.resize(kaz,L.shape[1::-1],interpolation=cv2.INTER_AREA)
        L=np.clip(son(L,s)if son else L,0,1).astype(F);h,w=L.shape[:2];h,w=h//2*2,w//2*2;L,kaz=L[:h,:w],kaz[:h,:w];v=srgb(L);rng=np.random.default_rng(1)
        u=np.empty((h,w,3),np.uint8)
        for i in range(0,h,512):u[i:i+512]=np.clip(v[i:i+512]*255+rng.uniform(0,1,v[i:i+512].shape),0,255).astype(np.uint8)       # titretme: gökyüzünde bant olmaz
        cv2.imwrite(taban+'.jpg',u[...,::-1],[cv2.IMWRITE_JPEG_QUALITY,q,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]);C=[taban+'.jpg']
        if tiff:cv2.imwrite(taban+'.tif',(v[...,::-1]*65535+.5).astype(np.uint16),[cv2.IMWRITE_TIFF_COMPRESSION,8]);C.append(taban+'.tif')
        if hdr and hdr>1:
            with tempfile.TemporaryDirectory()as t:
                z=np.ones((h,w,4),np.float16);z[...,:3]=L*kaz[...,None];z.tofile(t+'/h.raw');np.dstack([u,np.full((h,w),255,np.uint8)]).tofile(t+'/s.raw')
                r=subprocess.run([UHDR,'-m','0','-p',t+'/h.raw','-y',t+'/s.raw','-w',str(w),'-h',str(h),'-a','4','-b','3','-t','0','-R','1','-C','0','-c','0','-q',str(q),'-Q','90','-s','2','-M','0','-L',str(int(203*hdr)),'-z',taban+'_hdr.jpg'],capture_output=True,text=True)
                if r.returncode or not os.path.exists(taban+'_hdr.jpg'):raise RuntimeError('HDR yazılamadı: '+r.stdout[-400:]+r.stderr[-400:])
            C.append(taban+'_hdr.jpg')
        for c in C:print(f'{c}  {w}x{h}  {os.path.getsize(c)/1e6:.1f} MB')
        return C
    def karsilastir(s,yol,en=1600):
        a=(np.clip(srgb(s.ham),0,1)*255).astype(np.uint8);b=s.u;t=en/a.shape[1];f=lambda x:cv2.resize(x,None,fx=t,fy=t,interpolation=cv2.INTER_AREA);y=a.shape[0]>a.shape[1]
        cv2.imwrite(yol,(np.hstack if y else np.vstack)([f(a),f(b)])[...,::-1],[cv2.IMWRITE_JPEG_QUALITY,92]);return s
