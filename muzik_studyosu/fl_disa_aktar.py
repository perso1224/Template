"""Çehre'yi FL Studio için dışa aktarır: kanal WAV'ları ve MIDI. python fl_disa_aktar.py KLASOR"""
import sys,os
HEDEF=sys.argv[1]
exec(open(os.path.dirname(os.path.abspath(__file__))+"/cehre2.py").read().split("if __name__")[0])

import mido
GRUP={'01_Kick':['kick'],'02_808_Bas':['808'],'03_Clap':['clap'],'04_HiHat':['hat','rulo'],'05_Acik_Hat':['oh'],'06_Rim':['rim'],'07_Piyano_Melodi':['lead'],'08_Melodi_Yanki':['throw','pthrow'],'09_Koro':['koro'],'10_Pluck_Arp':['pluk'],'11_Cello':['cello'],'12_Pad':['pad'],'13_Bakirlar':['bras'],'14_Efektler':['darbe','riser','fx','alkisfx','plak']}
assert sorted(sum(GRUP.values(),[]))==sorted(p.k),set(p.k)^set(sum(GRUP.values(),[]))
T={g:sum(p.k[a] for a in l) for g,l in GRUP.items()};kz=.89/max(max(np.abs(t).max() for t in T.values()),np.abs(sum(T.values())).max())   # hepsine aynı kazanç: üst üste konunca denge korunur, patlamaz
for g,t in T.items():subprocess.run(['ffmpeg','-v','error','-y','-f','f64le','-ar',str(SR),'-ac','2','-i','-','-ar','44100','-c:a','pcm_s16le',f'{HEDEF}/1_Kanallar/{g}_105bpm.wav'],input=(t*kz).T.tobytes(),check=True)
print('kazanç dB',round(20*np.log10(kz),1))
NT={'Piyano Melodi':L,'Koro':k,'Pluck Arp':yay(PLUK),'Cello':yay(CELLO),'Bakirlar':br,'Pad':ped,'808 Bas':bas,'Kick':[(t,36,.25,int(v*110)) for t,v in kick],'Clap':[(t,39,.25,int(v*110)) for t,v in cl],'HiHat':[(t,42,.1,int(min(1,v)*110)) for t,v in hh]+[(t+i*ad,42,min(.1,ad*.9),int((.3+.45*i/n)*110)) for t,n,ad,b in rul for i in range(n)],'Acik Hat':[(t,46,.5,int(v*110)) for t,v in oh],'Rim':[(t,37,.1,int(v*110)) for t,v in rim]}
def iz(ad,N,kanal):
    tr=mido.MidiTrack();tr.append(mido.MetaMessage('track_name',name=ad));E=[]
    for t,n,d,v in N:n=nota(n) if isinstance(n,str) else int(n);a=round(t*480);E+=[(a,1,n,int(np.clip(v,1,127))),(max(a+10,round((t+d)*480)),0,n,0)]
    E.sort();q=0
    for a,on,n,v in E:tr.append(mido.Message('note_on' if on else 'note_off',note=n,velocity=v,channel=kanal,time=a-q));q=a
    return tr
def bas_izi():
    m=mido.MidiFile(ticks_per_beat=480);t=mido.MidiTrack();t.append(mido.MetaMessage('set_tempo',tempo=mido.bpm2tempo(105)));t.append(mido.MetaMessage('time_signature',numerator=4,denominator=4));m.tracks.append(t);return m
hep=bas_izi()
for i,(ad,N) in enumerate(NT.items()):
    hep.tracks.append(iz(ad,N,i+(i>8)));m=bas_izi();m.tracks.append(iz(ad,N,0));m.save(f"{HEDEF}/2_MIDI/{ad.replace(' ','_')}.mid")
hep.save(f'{HEDEF}/2_MIDI/00_HEPSI.mid')
