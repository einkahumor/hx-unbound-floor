import os,sys,numpy as np
os.environ['HX_KEYS']='pairs'; sys.path.insert(0,os.path.expanduser('~/Code/hx-unbound-floor-ucg/helix-floor/floor/auto'))
import key_block_check as k
R=48000; g=np.random.default_rng(1)
def pink(n):
    s=np.fft.rfft(g.standard_normal(n)); f=np.fft.rfftfreq(n,1/R); s[1:]/=np.sqrt(f[1:]); s[0]=0; x=np.fft.irfft(s,n); return x/np.abs(x).max()*.1
def fl(x,d,sign=-1):           # d in ms, array or scalar; sign as Phasing
    t=np.arange(len(x)); return x+sign*np.interp(t-np.broadcast_to(d,len(x))*R/1000,t,x)
for d in (0.25,0.5,1,2.5,5,9): print('steady',d,[tuple(round(v,2) for v in k.comb(fl(pink(R),d,s))) for s in (-1,1)])
print('no flanger',k.comb(pink(R)))
for hz in (0.5,1.5,2.0,4.0):
    x=pink(8*R); d=3+2*np.sin(2*np.pi*hz*np.arange(len(x))/R); tr=k.track(fl(x,d)); print('LFO',hz,round(k.rate(tr),2),np.percentile(tr,[10,50,90]).round(2))
