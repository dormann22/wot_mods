import csv, os, sys, tempfile, wave
import numpy as np
sys.path.insert(0, os.getcwd())
import elemzo, bnk, extract
R=elemzo.RATE
ev=bnk.event_sounds(bnk.parse(extract.BANK))
rng=np.random.default_rng(1)
d=tempfile.mkdtemp(); rec=rng.normal(0,0.02,200*R).astype(np.float32); log=[]; truth=[]
names=['vo_start_battle','vo_gun_damaged','vo_enemy_killed_by_player','vo_enemy_hp_damaged_by_projectile_by_player','vo_target_captured']*4
t=5
for n in names:
    wid=sorted(ev[bnk.fnv(n)])[rng.integers(len(ev[bnk.fnv(n)]))]
    s=elemzo.read_wav('wav/%d.wav'%wid)[:8*R]
    rec[int((t+0.3)*R):int((t+0.3)*R)+len(s)]+=0.7*s
    log.append('%.3f;x;%s;getSound2D'%(1000+t,n)); truth.append(wid); t+=9.5
with wave.open(d+'/1000.000.wav','wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes((np.clip(rec,-1,1)*32767).astype('<i2').tobytes())
open(d+'/log.csv','w').write('\n'.join(log))
elemzo.main(d+'/log.csv', d)
hits=list(csv.DictReader(open('talalatok.csv',encoding='utf-8-sig'),delimiter=';'))
print('helyes:',sum(int(h['id'])==w for h,w in zip(hits,truth)),'/',len(truth),'min pont',min(float(h['pont']) for h in hits))
