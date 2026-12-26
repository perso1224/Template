# örnek: ters ışıkta karanlık kalmış portre. python ornek_portre.py girdi.png cikti/portre [uzun kenar]
import sys;from fotostudyo import *
f=Foto(sys.argv[1])
f.sil(f.tel([(0,.224),(.2,.29),(.405,.362)]),.003)                      # gökyüzündeki kablo
f.leke();f.katman('gürültü',gurultu(.35))
f.oto()
f.katman('gökyüzü',[ton(isiklar=-.5),pozlama(-.35),netlik(.3),doygunluk(.12,.2)],f.maske('gokyuzu'))
f.katman('yüz tonu',[ton(golge=.25),isi(.06,.02)],f.maske('yuzten'));f.yumusat(.3);f.goz(.35)
f.katman('saç',[ton(golge=.12),doku(.35)],f.isik_maske(f.maske('sac'),.35,.6));f.arka_bulanik(.0035)
f.katman('film rengi',tonla((215,.07),(38,.08)),opak=.8);f.katman('kenar',kenar(.22,(.56,.5)))
f.karsilastir(sys.argv[2]+'_once_sonra.jpg');print(' > '.join(f.K))
if len(sys.argv)>3:f.kaydet(sys.argv[2],uzun=int(sys.argv[3]))
