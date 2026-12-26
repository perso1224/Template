# örnek: ters ışıkta karanlık kalmış portre. python ornek_portre.py girdi.png cikti/portre [uzun kenar]
import sys;from fotostudyo import *
f=Foto(sys.argv[1])
f.sil(f.tel([(0,.224),(.2,.29),(.41,.364)]),.006)                      # gökyüzündeki kablo
f.leke();f.katman('gürültü',gurultu(.45))
konu,sac,ten=f.maske('konu'),f.maske('sac'),f.ten_maske()
# 1 ışık: önce sahne, sonra konu; saç yarım açılır ki siyahı kalsın
f.katman('gökyüzü',gunes(.4),f.maske('gokyuzu'))
f.katman('sahne',[kaldir(1.2),netlik(.18)],1-np.maximum(konu,f.maske('gokyuzu')))
f.katman('dolgu ışığı',kaldir(3.9),konu*(1-.6*sac))
# 2 ten: renk birliği, sonra şekil, sonra yüzey
f.katman('ten rengi',ten_esit(.7,(200,160,139),m=ten),ten)
f.katman('dodge burn',dodge_burn(.6,.13),f.maske('ten'))
f.katman('ten kontrastı',[kontrast(.2,.15),netlik(.22),doku(.45)],f.maske('ten'));f.yumusat(.35);f.goz_canlandir(.55)
f.katman('dudak',doygunluk(-.12),f.maske('dudak'))
f.katman('saç',[kontrast(.25,.12),doku(.4)],f.isik_maske(sac,.35,.6))
f.katman('tişört',[netlik(.25),doygunluk(-.25)],f.isik_maske(f.maske('kiyafet'),.5,.7))
# 3 mercek: şehir uzak, sağdaki balkon yakın
f.mercek_bulanik(.0075,f.derinlik([(0,.2,1),(.3,.5,1),(.2,.95,.9),(.5,.5,1),(.74,.6,.85),(.86,.3,.6),(.95,.15,.42),(.93,.8,.42),(.8,.9,.5),(1,.5,.35)]))
# 4 renk ve bitiş
f.katman('ışıma',parilti(.06,.02));f.katman('film',[film(.45),doygunluk(.02,.12),tonla((218,.06),(38,.05))])
f.katman('kenar',kenar(.2,(.56,.5)));f.katman('gren',gren(.06))
f.karsilastir(sys.argv[2]+'_once_sonra.jpg');print(' > '.join(f.K))
if len(sys.argv)>3:f.kaydet(sys.argv[2],uzun=int(sys.argv[3]))
