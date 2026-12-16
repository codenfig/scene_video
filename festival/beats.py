import numpy as np, json, subprocess,sys
from scipy.signal import find_peaks
a=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',sys.argv[1],'-ac','1','-ar','24000','-f','f32le','-']),dtype='f')
x=np.lib.stride_tricks.sliding_window_view(a,1200)[::240]
spec=np.abs(np.fft.rfft(x*np.hanning(1200),axis=1))[:,:400]
e=np.maximum(0,np.diff(np.log1p(spec*4),axis=0)).mean(axis=1)
e=np.minimum(e,np.percentile(e,98))
p=find_peaks(e,distance=14,prominence=np.percentile(e,52)*.5)[0]
acf=np.correlate(e-e.mean(),e-e.mean(),'full')[len(e)-1:]
print('periods',sorted([(round(acf[i],2),i) for i in range(31,106)],reverse=True)[:9])
period=np.argmax(acf[34:63])+34
best=(0,None)
for dt in np.arange(period-1,period+1,.025):
 for off in range(round(dt)):
  ids=np.arange(off,len(e)-1,dt).astype(int)
  score=e[ids].sum()
  if score>best[0]:best=(score,dt,off)
print(best)
ids=np.arange(best[2],len(e),best[1])
beats=[]
for i in ids:
 near=p[np.argmin(abs(p-i))]
 beats.append(round((i*.5+near*.5+3 if abs(near-i)<6 else i+3)*.3)+1)
# Spectral novelty and recurring melodic material in two-second bars.
bars=spec[:len(spec)//200*200].reshape(-1,200,400).mean(1)
bands=np.log1p(bars.reshape(len(bars),40,10).mean(2))
unit=bands/(np.linalg.norm(bands,axis=1,keepdims=True)+1e-6)
sim=unit@unit.T
nov=np.linalg.norm(np.diff(unit,axis=0),axis=1)
transitions=(find_peaks(nov,distance=4,prominence=.04)[0]+1)*2
recurrence=np.where(abs(np.subtract.outer(np.arange(len(bars)),np.arange(len(bars))))>8,sim,0).max(1)
print(transitions,beats[:6])
json.dump(dict(frames=beats,changes=transitions.tolist(),refrain_candidates=(find_peaks(recurrence*bands.mean(1),distance=7)[0]*2).tolist(),bpm=6000/best[1]),open('beats.json','w'))
