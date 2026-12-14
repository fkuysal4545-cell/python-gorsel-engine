import numpy as np
class SpectralFluxOnset:
 def __init__(self,fft_size=2048,history=24,sensitivity=1.5):
  self.fft_size=int(fft_size);self.previous=np.zeros(self.fft_size//2+1,np.float32);self.history=[];self.history_size=history;self.sensitivity=sensitivity;self.energy=0.;self.onset=False
 def process(self,samples):
  x=np.asarray(samples,dtype=np.float32).reshape(-1)
  if not np.isfinite(x).all():raise ValueError("samples must be finite")
  if x.size<self.fft_size:x=np.pad(x,(self.fft_size-x.size,0))
  x=x[-self.fft_size:];s=np.abs(np.fft.rfft(x*np.hanning(self.fft_size))).astype(np.float32)
  flux=float(np.maximum(s-self.previous,0).sum()/self.fft_size);self.previous=s
  base=np.mean(self.history) if self.history else 0.;dev=np.std(self.history) if self.history else 0.
  self.onset=len(self.history)>=4 and flux>base+self.sensitivity*max(dev,1e-5)
  self.history=(self.history+[flux])[-self.history_size:];self.energy=float(np.sqrt(np.mean(x*x)))
  return {"onset":self.onset,"flux":flux,"energy":self.energy}
