# Newton sarkacı: gerçekçi sahne (Blender Cycles). Kullanım: python sahne.py ÇEKİM KARELER GENİŞLİK ÖRNEK KLASÖR
import bpy,bmesh,math,sys,os
from mathutils import Vector,Euler
shot,fr,W,spp,out=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),sys.argv[5]
here=os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;C=S.collection
FPS,PER=30,24   # sarkaç periyodu 0,8 sn = 24 kare (ip boyu 15,9 cm)
def obj(n,d,m=None,p=(0,0,0),par=None):
    o=bpy.data.objects.new(n,d);C.objects.link(o);o.location=p;o.parent=par
    if m:d.materials.append(m)
    return o
class N:                       # kısa düğüm yazımı
    def __init__(s,m):m.use_nodes=True;s.t=m.node_tree;s.t.nodes.clear()
    def __call__(s,k,sets={},**i):
        n=s.t.nodes.new(k)
        for a,b in sets.items():setattr(n,a,b)
        for a,b in i.items():
            a=a.replace('_',' ') if a.replace('_',' ') in n.inputs else a
            q=n.inputs[int(a[1:])] if a[0]=='i' and a[1:].isdigit() else n.inputs[a]
            if isinstance(b,bpy.types.NodeSocket):s.t.links.new(b,q)
            else:q.default_value=b
        return n
    def ramp(s,f,*st):
        n=s('ShaderNodeValToRGB',i0=f);e=n.color_ramp.elements
        while len(e)<len(st):e.new(.5)
        for x,(p,c) in zip(e,st):x.position=p;x.color=(c,c,c,1) if not isinstance(c,tuple) else (*c,1)
        return n.outputs[0]
def mat(name,f):
    m=bpy.data.materials.new(name);n=N(m);o=n('ShaderNodeOutputMaterial');b=n('ShaderNodeBsdfPrincipled');n.t.links.new(b.outputs[0],o.inputs[0]);f(n,b,lambda k,v:n.t.links.new(v,b.inputs[k]) if isinstance(v,bpy.types.NodeSocket) else setattr(b.inputs[k],'default_value',v));return m
def noise(n,sc,det=6,v=None,rough=.55,dist=0):
    v=v or n('ShaderNodeTexCoord').outputs['Object'];return n('ShaderNodeTexNoise',Vector=v,Scale=sc,Detail=det,Roughness=rough,Distortion=dist).outputs[0]
def bump(n,h,st,d):return n('ShaderNodeBump',Height=h,Strength=st,Distance=d).outputs[0]
def steel(n,b,I):     # parlak çelik: parmak izi, toz ve kılcal çizik
    f=noise(n,90,8);g=noise(n,420,3);I('Base Color',(.80,.79,.775,1));I('Metallic',1.0)
    r=n('ShaderNodeMath',{'operation':'ADD'},i0=n.ramp(f,(.45,.035),(.68,.15)),i1=n.ramp(g,(.62,0.),(.78,.09))).outputs[0];I('Roughness',r);I('Normal',bump(n,noise(n,700,4),.05,.00004))
def chrome(n,b,I):I('Base Color',(.72,.72,.73,1));I('Metallic',1.0);I('Roughness',n.ramp(noise(n,120,7),(.4,.07),(.7,.2)))
def oak(n,b,I):
    im=bpy.data.images.load(here+'/mese.jpg');im2=im.copy();im2.colorspace_settings.name='Non-Color'
    mp=n('ShaderNodeMapping',Vector=n('ShaderNodeTexCoord').outputs['Object'],Location=(.53,.47,0),Rotation=(0,0,math.radians(8)),Scale=(1/1.15,1/1.15*im.size[0]/im.size[1],1)).outputs[0]
    c=n('ShaderNodeTexImage',{'image':im,'extension':'MIRROR'},Vector=mp).outputs[0];h=n('ShaderNodeTexImage',{'image':im2,'extension':'MIRROR'},Vector=mp).outputs[0]
    I('Base Color',n('ShaderNodeHueSaturation',Color=c,Saturation=.95,Value=.82).outputs[0]);s=noise(n,14,8)
    I('Roughness',n('ShaderNodeMath',{'operation':'ADD'},i0=n.ramp(h,(.2,.5),(.8,.30)),i1=n.ramp(s,(.4,0.),(.7,.13))).outputs[0]);I('Normal',bump(n,h,.35,.0006))
def walnut(n,b,I):
    v=n('ShaderNodeMapping',Vector=n('ShaderNodeTexCoord').outputs['Object'],Scale=(3,38,38)).outputs[0];w=noise(n,3,9,v,.62,.6);I('Base Color',n.ramp(w,(.3,(.022,.011,.006)),(.52,(.075,.035,.017)),(.75,(.15,.075,.036))));I('Roughness',n.ramp(w,(.3,.42),(.7,.26)));I('Coat Weight',.35);I('Coat Roughness',.12);I('Normal',bump(n,w,.12,.0004))
def ceramic(n,b,I):
    k=noise(n,900,2);I('Base Color',n.ramp(k,(.68,(.71,.68,.62)),(.735,(.20,.13,.08))));I('Roughness',.16);I('Coat Weight',.5);I('Coat Roughness',.05);I('Normal',bump(n,noise(n,38,3),.12,.0012))
def coffee(n,b,I):I('Base Color',(.018,.007,.003,1));I('Roughness',.03);I('IOR',1.33)
def cover(n,b,I):I('Base Color',(.022,.045,.052,1));I('Roughness',.55);I('Normal',bump(n,n('ShaderNodeTexVoronoi',Vector=n('ShaderNodeTexCoord').outputs['Object'],Scale=1100).outputs[0],.35,.00025))
def paper(n,b,I):
    v=n('ShaderNodeMapping',Vector=n('ShaderNodeTexCoord').outputs['Object'],Scale=(.02,.02,1)).outputs[0];q=noise(n,5200,1,v);I('Base Color',n.ramp(q,(.35,(.50,.45,.36)),(.6,(.80,.76,.67))));I('Roughness',.9)
def yarn(n,b,I):I('Base Color',(.62,.62,.6,1));I('Roughness',.35);I('Transmission Weight',.45);I('IOR',1.5)
def flat(c,r=.4,m=0.):
    def f(n,b,I):I('Base Color',(*c,1));I('Roughness',r);I('Metallic',m)
    return f
M={k:mat(k,f) for k,f in dict(steel=steel,chrome=chrome,oak=oak,walnut=walnut,ceramic=ceramic,coffee=coffee,cover=cover,paper=paper,yarn=yarn,wall=flat((.6,.57,.52),.9),yellow=flat((.78,.36,.02),.32),lead=flat((.03,.03,.03),.4),woodtip=flat((.6,.4,.22),.7),frame=flat((.7,.68,.64),.5)).items()}
def box(n,s,m,p,bev=.002,seg=4,rz=0,par=None):
    b=bmesh.new();bmesh.ops.create_cube(b,size=1);bmesh.ops.scale(b,vec=s,verts=b.verts);d=bpy.data.meshes.new(n);b.to_mesh(d);b.free();o=obj(n,d,M[m],p,par);o.rotation_euler.z=rz
    if bev:q=o.modifiers.new('b','BEVEL');q.width=bev;q.segments=seg;[setattr(f,'use_smooth',True) for f in d.polygons];w=o.modifiers.new('w','WEIGHTED_NORMAL')
    return o
def tube(n,pts,r,m,par=None,cyc=False,res=8,typ='POLY'):
    c=bpy.data.curves.new(n,'CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=res;c.use_fill_caps=True;s=c.splines.new(typ);s.points.add(len(pts)-1);s.use_cyclic_u=cyc;s.use_smooth=True
    for a,p in zip(s.points,pts):a.co=(*p,1)
    return obj(n,c,M[m],par=par)
def lathe(n,prof,m,p,seg=128):
    b=bmesh.new();v=[b.verts.new((r,0,z)) for r,z in prof];e=[b.edges.new(x) for x in zip(v,v[1:])];bmesh.ops.spin(b,geom=v+e,axis=(0,0,1),cent=(0,0,0),dvec=(0,0,0),angle=2*math.pi,steps=seg,use_duplicate=False);bmesh.ops.remove_doubles(b,verts=b.verts,dist=1e-6);bmesh.ops.recalc_face_normals(b,faces=b.faces);d=bpy.data.meshes.new(n);b.to_mesh(d);b.free();[setattr(f,'use_smooth',True) for f in d.polygons];return obj(n,d,M[m],p)
# --- masa ve sarkaç
box('masa',(1.9,1.0,.035),'oak',(0,.12,-.0175),.004,5)
R=.0125;H=.159;ZR=.2035;Y=.046;XW=.098
box('taban',(.215,.125,.018),'walnut',(0,0,.012),.0035,6)
for x in(-.092,.092):
    for y in(-.048,.048):lathe('ayak',[(0,0),(.007,0),(.0075,.001),(.0075,.0035),(0,.0035)],'lead',(x,y,-.0003),32)
def arc(cx,cz,r,a0,a1,k=12):return[(cx+r*math.cos(a0+(a1-a0)*i/k),cz+r*math.sin(a0+(a1-a0)*i/k)) for i in range(k+1)]
for y in(-Y,Y):
    rc=.022;p=[(-XW,.018)]+arc(-XW+rc,ZR-rc,rc,math.pi,math.pi/2)+arc(XW-rc,ZR-rc,rc,math.pi/2,0)+[(XW,.018)];tube('ray',[(x,y,z) for x,z in p],.0032,'chrome',res=12)
    for x in(-XW,XW):lathe('bilezik',[(.0032,0),(.0062,0),(.0066,.0006),(.0066,.0026),(.006,.0034),(.0032,.0034)],'chrome',(x,y,.021),48)
NB={'a':1,'b':2,'c':3}[shot];AMP=math.radians({'a':38,'b':33,'c':30}[shot]);balls=[]
sph=bpy.data.meshes.new('top');b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=6,radius=R);b.to_mesh(sph);b.free();[setattr(f,'use_smooth',True) for f in sph.polygons];sph.materials.append(M['steel'])
for i in range(5):
    e=obj('mil%d'%i,None,p=((i-2)*2*R*1.0004,0,ZR));balls.append(e);o=obj('top%d'%i,sph,None,(0,0,-H),e);o.rotation_euler=(i*1.3,i*2.1,i*.7)
    k=lathe('kep',[(0,.0042),(.0011,.0042),(.0015,.0036),(.0021,.0008),(.0024,-.0003)],'chrome',(0,0,-H+R),32);k.parent=e
    for y in(-Y,Y):
        tube('ip',[(0,0,-H+R+.0036),(0,y,-.0030)],.00022,'yarn',e,res=3);tube('dugum',[(.0034*math.cos(a*math.pi/8),y+.0002*a,.0034*math.sin(a*math.pi/8)) for a in range(33)],.00028,'yarn',res=3).location=((i-2)*2*R*1.0004,0,ZR)
def pose(f):
    t=(f%PER)/PER
    for i,e in enumerate(balls):
        s=math.sin(2*math.pi*t);th=0
        if s>0 and i>=5-NB:th=AMP*s
        if s<0 and i<NB:th=AMP*s
        if th==0:th=math.radians(.22)*math.sin(2*math.pi*(t*2+i*.11))   # dokunan topların minik titremesi
        e.rotation_euler=(0,-th,0)
        e.keyframe_insert('rotation_euler',frame=f)
for f in range(-1,PER*4+2):pose(f)
for e in balls:
    for c in e.animation_data.action.fcurves:
        for k in c.keyframe_points:k.interpolation='LINEAR'
# --- masadaki eşyalar
mx,my=(-.15,.20)
lathe('kupa',[(0,.004),(.028,.004),(.031,0),(.034,.0005),(.0375,.006),(.0405,.03),(.0412,.06),(.0415,.088),(.0410,.0905),(.0398,.0905),(.0386,.088),(.0378,.05),(.036,.014),(.03,.0085),(0,.008)],'ceramic',(mx,my,0),160)
lathe('kahve',[(0,.074),(.0365,.074),(.0385,.0747)],'coffee',(mx,my,0),96)
h=tube('kulp',[(.039+.030*math.sin(a*math.pi/14)**.8,0,.018+.056*a/14) for a in range(15)],.0052,'ceramic',res=10);h.location=(mx,my,0);h.rotation_euler.z=math.radians(-35);h.scale.y=1.35
nb=obj('defter',None,p=(.185,.20,0));nb.rotation_euler.z=math.radians(-17)
box('kapak1',(.15,.21,.0022),'cover',(0,0,.0012),.0009,3,par=nb);box('sayfa',(.144,.204,.0125),'paper',(-.001,0,.0086),.0004,2,par=nb);box('kapak2',(.15,.21,.0022),'cover',(0,0,.0160),.0009,3,par=nb);box('sirt',(.003,.21,.0165),'cover',(-.0752,0,.0087),.0012,4,par=nb)
pe=obj('kalem',None,p=(.175,.185,.0212));pe.rotation_euler=(0,math.pi/2,math.radians(58))
for r,z0,z1,m in((.0037,-.08,.062,'yellow'),(.0039,-.092,-.08,'chrome'),(.0035,-.099,-.092,'woodtip')):lathe('k',[(0,z0),(r-.0003,z0),(r,z0+.0004),(r,z1-.0004),(0,z1)],m,(0,0,0),6 if m=='yellow' else 32).parent=pe
lathe('uc',[(.0036,.062),(.0011,.079)],'woodtip',(0,0,0),32).parent=pe;lathe('uc2',[(.0011,.079),(.0002,.084),(0,.084)],'lead',(0,0,0),16).parent=pe
# --- ışık: gerçek mekân fotoğrafı + pencereden güneş (çerçeve gölgesi masaya düşer)
w=bpy.data.worlds.new('w');S.world=w;n=N(w);o=n('ShaderNodeOutputWorld')
hd=bpy.data.images.load(os.path.join(bpy.utils.system_resource('DATAFILES'),'studiolights','world','interior.exr'))
rot={'a':200,'b':200,'c':200}[shot];mp=n('ShaderNodeMapping',Vector=n('ShaderNodeTexCoord').outputs['Generated'],Rotation=(0,0,math.radians(rot)));bg=n('ShaderNodeBackground',Color=n('ShaderNodeTexEnvironment',{'image':hd,'interpolation':'Cubic'},Vector=mp.outputs[0]).outputs[0],Strength=.75);n.t.links.new(bg.outputs[0],o.inputs[0])
sd=Vector((-.62,.55,.52)).normalized();l=bpy.data.lights.new('gunes','SUN');l.energy=5.5;l.angle=math.radians(.6);l.color=(1,.83,.62);s=obj('gunes',l);s.rotation_euler=(-sd).to_track_quat('-Z','Y').to_euler()
g=obj('pencere',None,p=sd*1.7+Vector((0,.05,.05)));g.rotation_euler=(-sd).to_track_quat('-Z','Y').to_euler()
for a in(-.36,-.02,.32):box('d',(.045,1.6,.03),'frame',(a,0,0),0,par=g)
for a in(-.42,.02,.40):box('y',(1.6,.045,.03),'frame',(0,a,0),0,par=g)
for q in((-1.36,0,2,3),(1.32,0,2,3),(0,1.9,3,3),(0,-1.92,3,3)):box('kenar',(q[2],q[3],.03),'frame',(q[0],q[1],0),0,par=g)
for ob in g.children:ob.visible_camera=False;ob.visible_glossy=False;ob.visible_diffuse=False
# --- kamera
cd=bpy.data.cameras.new('k');cam=obj('k',cd);S.camera=cam;cd.sensor_fit='VERTICAL';cd.sensor_height=36;cd.clip_start=.01;cd.dof.use_dof=True;cd.dof.aperture_blades=9
pos,tgt,lens,fst,foc={'a':((.27,-.56,.265),(.012,0,.098),39,4.0,(.02,-.01,.05)),'b':((.10,-.27,.105),(.030,0,.063),42,5.6,(.03,-.012,.05)),'c':((-.30,-.42,.135),(.004,.0,.090),37,3.5,(-.03,-.01,.05))}[shot]
pos,tgt,foc=map(Vector,(pos,tgt,foc));cam.location=pos;cam.rotation_euler=(tgt-pos).to_track_quat('-Z','Y').to_euler();cd.lens=lens;cd.dof.aperture_fstop=fst;fw=(tgt-pos).normalized();cd.dof.focus_distance=(foc-pos).dot(fw)
# --- render
r=S.render;r.engine='CYCLES';r.resolution_x=W;r.resolution_y=W*16//9;r.fps=FPS;r.use_motion_blur=True;r.motion_blur_shutter=.5;r.use_persistent_data=True;r.image_settings.file_format='PNG';r.image_settings.color_depth='16'
c=S.cycles;c.device='CPU';c.samples=spp;c.use_adaptive_sampling=True;c.adaptive_threshold=.015;c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.max_bounces=8;c.glossy_bounces=6;c.diffuse_bounces=3;c.transmission_bounces=6;c.sample_clamp_indirect=6;c.blur_glossy=.6;c.caustics_reflective=True
S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast';S.view_settings.exposure=float(os.environ.get('EXP','.3'))
os.makedirs(out,exist_ok=True);import time
for f in eval(fr) if '(' in fr else [int(x) for x in fr.split(',')]:
    p=f'{out}/{shot}{f:03d}.png'
    if os.path.exists(p):continue
    S.frame_set(f);r.filepath=p;t=time.time();bpy.ops.render.render(write_still=True);print('KARE',shot,f,round(time.time()-t,1),flush=True)
