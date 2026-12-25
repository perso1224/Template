# Deneme parçası: atari sesleri + VST synth + gerçek enstrüman örnekleri. 8 ölçü, kesintisiz döngü
from studyo import *
p=Parca(126,32,kuyruk=2.5,dongu=True)
AK=[('A2',['A3','C4','E4']),('F2',['F3','A3','C4']),('C3',['G3','C4','E4']),('G2',['G3','B3','D4'])]*2
bas=[(o*4+i/2,nota(AK[o][0])+(12 if i%4==3 else 0)-12,.42,112 if i%2 else 96) for o in range(8) for i in range(8)]
akor=[(o*4+t,n,.7,88) for o in range(8) for t in(0,1.5,3) for n in AK[o][1]]
arp=[(o*4+i/4,nota(AK[o][1][[0,1,2,1][i%4]])+12*(1+(i%8>3)),.22,70+25*(i%4==0)) for o in range(8) for i in range(16)]
M=[(0,'E5',.75),(.75,'A5',.75),(1.5,'G5',.5),(2,'E5',1),(3,'D5',.5),(3.5,'E5',.5),(4,'C5',1.5),(5.5,'D5',.5),(6,'C5',.5),(6.5,'A4',1.5),(8,'G4',.75),(8.75,'C5',.75),(9.5,'E5',.5),(10,'G5',1.5),(11.5,'E5',.5),(12,'D5',1.5),(13.5,'B4',.5),(14,'D5',.75),(14.75,'E5',1.1)]
mel=[(t,n,d*.92,110) for t,n,d in M]+[(16+t,nota(n)+(12 if 8<=t<11 else 0),d*.92,112) for t,n,d in M]
p.kanal('davul',p.davul(kick='X---X---X---X-x-',trampet='----X-------X--x',zil='--x-x-x---x-x-xx',acikzil='--x-----------x-'),-17,efekt=[('ZamCompX2',{'Threshold':-14,'Ratio':3,'Attack':12,'Release':90})])
p.kanal('bas',p.synth('basic12',bas,amp_sustain=.6,amp_decay=.4,amp_release=.08,filter_cutoff=.2,reverb_wet=0),-19,pompa=(1,.55))
p.kanal('akor',p.synth('warm1',akor,reverb_wet=0),-24,efekt=[('DragonflyPlateReverb',{'Decay':1.4})],pompa=(1,.4),kes=180)
p.kanal('arp',p.atari(arp,duty=.25,sonum=14),-28,pan=.3,kes=300,efekt=[('ZamDelay',{'Time':357,'Feedback':.35,'Dry/Wet':.35,'LPF':5000})])
p.kanal('melodi',p.atari(mel,duty=.5,sonum=3,titre=.25),-20,pan=-.08,efekt=[('ZamDelay',{'Time':238,'Feedback':.25,'Dry/Wet':.22,'LPF':6000})])
p.kanal('marimba',p.gm(12,[(t,nota(n)-12,1,84) for t,n,d,_ in mel if t>=16]),-26,pan=-.35,efekt=[('DragonflyHallReverb',{'Late Level':25})])
if __name__=='__main__':p.kaydet('deneme.wav')
