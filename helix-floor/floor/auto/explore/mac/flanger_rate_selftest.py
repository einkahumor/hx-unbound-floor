import sys,os
sys.path[:0]=[os.path.expanduser('~/Code/hx-unbound-floor-ucg/helix-floor/floor/auto')]
import numpy as np, key_block_check as kb
R=48000; r=np.random.default_rng(3)
def pink(n):
    X=np.fft.rfft(r.standard_normal(n)); f=np.fft.rfftfreq(n,1/R); f[0]=1; return np.fft.irfft(X/np.sqrt(f),n)
def fl(d,sign=-1,mix=.5,noise=0.0):
    n=len(d); x=pink(n); t=np.arange(n)-d*R/1000; y=np.interp(t,np.arange(n),x)
    return x*(1-mix)+sign*mix*y+noise*x.std()*r.standard_normal(n)
for shape in ('tri','sin','exp'):
  for hz in (0.5,1.0,1.5,1.63,2.0,3.0,4.0):
    for lo,hi in ((.35,3.8),(.31,9.6)):
        n=8*R; ph=(np.arange(n)*hz/R+.3)%1
        tr=2*np.abs(ph-.5); u={'tri':tr,'sin':.5+.5*np.cos(2*np.pi*ph),'exp':(np.exp(3*tr)-1)/(np.exp(3)-1)}[shape]
        x=fl(lo+(hi-lo)*u,noise=.02)
        g=kb.rate(x); print(shape,hz,(lo,hi),'%.2f %.2f'%g,'' if abs(g[0]-hz)<.05 else '<<<')
x=pink(8*R); print('none',kb.rate(x))
