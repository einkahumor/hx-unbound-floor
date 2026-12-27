import sys,os
sys.path[:0]=[os.path.expanduser('~/Code/hx-unbound-floor-ucg/helix-floor/floor/auto')]
import numpy as np, key_block_check as kb
R=48000; r=np.random.default_rng(7)
def pink(n):
    X=np.fft.rfft(r.standard_normal(n)); f=np.fft.rfftfreq(n,1/R); f[0]=1; return np.fft.irfft(X/np.sqrt(f),n)
def score(x):
    c=np.mean([kb.cepstrum(v) for v in np.split(x,len(x)//R)],0); a,b=int(.15*48),int(12*48); i=a+int(np.argmax(c[a:b])); g=c[b:4*b]
    return c[i]/g.std(), (c[i]-g.mean())/g.std()
for s in (1,6):
    v=np.array([score(pink(s*R)) for _ in range(60)]); print(s,'s noise only: old max %.1f mean %.1f | minus mean: max %.1f mean %.1f'%(v[:,0].max(),v[:,0].mean(),v[:,1].max(),v[:,1].mean()))
q=[kb.rate(pink(8*R))[1] for _ in range(40)]; print('rate noise only: max %.3f mean %.3f'%(max(q),np.mean(q)))
