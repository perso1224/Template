# Kareleri birleştirir: elde çekim titremesi, yavaş yaklaşma, gren, ses. python kurgu.py KARE_KLASÖRÜ ÇIKTI
import cv2,numpy as np,subprocess,sys,os
K,OUT=sys.argv[1:3];h=os.path.dirname(os.path.abspath(__file__));W,H,F,SH=1080,1920,30,96;N=SH*3;rng=np.random.default_rng(4)
im={}
def kare(s,f):
    if (s,f) not in im:
        a=cv2.imread(f'{K}/{s}{f:03d}.png',cv2.IMREAD_UNCHANGED)[...,:3];im[s,f]=(a.astype(np.float32)/(65535 if a.dtype==np.uint16 else 255))
    return im[s,f]
# titreme: toplam sürede tam sayıda dönen dalgalar, video başa sarınca sıçramaz
wv=[(c,a,rng.random(3)*6.28) for c,a in((2,5.),(5,3.2),(9,1.8),(17,.9),(31,.45),(47,.25))]
def sway(i):
    t=i/N*2*np.pi;return[sum(a*np.sin(c*t+p[k]) for c,a,p in wv) for k in range(3)]
yy,xx=np.mgrid[0:H,0:W].astype(np.float32);v=1-.16*np.clip((((xx/W-.5)/.62)**2+((yy/H-.5)/.62)**2)-.35,0,1)[...,None]
def ses():
    rd=lambda n:np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f'{h}/ses/{n}','-ac','1','-ar','48000','-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).copy()
    L=int(N/F*48000);o=rd('oda.mp3')[24000:24000+L+48000];x=np.linspace(0,1,48000);o2=o[:L].copy();o2[:48000]=o[:48000]*np.sqrt(x)+o[L:L+48000]*np.sqrt(1-x);y=np.stack([o2,np.roll(o2,900)],1)*1.6
    T=[]
    for n in('tik1.mp3','tik2.mp3'):
        a=rd(n);p=int(np.argmax(np.abs(a)>.15*np.abs(a).max()));T.append(a[max(0,p-24):p+14000]/np.abs(a).max())
    for k in range(N//12):
        s=k//8;a=T[int(rng.random()>.6)];r=rng.uniform(.97,1.03)*(1,.93,.96)[s];a=np.interp(np.arange(0,len(a)-1,r),np.arange(len(a)),a);g=(.34,.52,.40)[s]*rng.uniform(.88,1.08)
        q=np.zeros((len(a)+4000,2));side=(1 if k%2 else -1)*(1 if s<2 else -1);q[:len(a)]=a[:,None]*[1-.12*side,1+.12*side]
        for d,e in((430,.16),(890,.11),(1510,.07),(2400,.045)):q[d:d+len(a),k%2]+=a*e;q[d+70:d+70+len(a),1-k%2]+=a*e
        i=(k*12*48000//F+np.arange(len(q)))%L;np.add.at(y,i,q*g)
    print('ses tepe',np.abs(y).max());y=np.tanh(y*1.1);return y.astype(np.float32)
y=ses();y.tofile('/tmp/sarkac.f32')
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(F),'-i','-','-f','f32le','-ar','48000','-ac','2','-i','/tmp/sarkac.f32','-c:v','libx264','-crf','15','-preset','slow','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709','-c:a','aac','-b:a','192k','-movflags','+faststart',OUT],stdin=subprocess.PIPE)
for i in range(N):
    s,j=i//SH,i%SH;a=kare('abc'[s],j%24);z=W/a.shape[1]*(1.045+.035*(j/SH if s!=1 else 1-j/SH));dx,dy,r=sway(i)
    M=cv2.getRotationMatrix2D((a.shape[1]/2,a.shape[0]/2),r*.045,z);M[:,2]+=[W/2-a.shape[1]/2+dx,H/2-a.shape[0]/2+dy]
    b=cv2.warpAffine(a,M,(W,H),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REFLECT);b=b+.35*(b-cv2.GaussianBlur(b,(0,0),1.3))   # hafif netlik
    n=cv2.GaussianBlur(rng.standard_normal((H,W,1),np.float32),(0,0),.7)[...,None]*1.9+rng.standard_normal((H,W,3),np.float32)*.25
    lum=np.clip(b.mean(2,keepdims=True),0,1);b=b*v+n*.0085*(1.25-lum);p.stdin.write((np.clip(b,0,1)*255+.5).astype(np.uint8).tobytes())
p.stdin.close();sys.exit(p.wait())
