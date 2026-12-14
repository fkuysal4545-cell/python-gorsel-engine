import threading
import numpy as np

class StemSeparator:
    def __init__(self,samplerate=44100,fft_size=4096,smoothing=0.28):
        self.samplerate=int(samplerate);self.fft_size=int(fft_size);self.smoothing=float(smoothing)
        if self.samplerate<=0 or self.fft_size<256 or not 0<self.smoothing<=1:raise ValueError("invalid configuration")
        self._lock=threading.Lock();self._values={"drums":0.0,"bass":0.0,"vocals":0.0,"melody":0.0};self._available=False;self._last_flux=0.0
    def process(self,samples,samplerate=None):
        x=np.asarray(samples,dtype=np.float32).reshape(-1)
        if x.size==0 or not np.isfinite(x).all():return self.snapshot()
        rate=int(samplerate or self.samplerate)
        if rate!=self.samplerate:x=np.interp(np.linspace(0,x.size-1,self.fft_size),np.arange(x.size),x).astype(np.float32)
        elif x.size!=self.fft_size:x=np.pad(x[-self.fft_size:],(max(0,self.fft_size-x.size),0))[-self.fft_size:]
        spectrum=np.fft.rfft(x*np.hanning(self.fft_size));freq=np.fft.rfftfreq(self.fft_size,1/self.samplerate);mag=np.abs(spectrum)
        bands={"drums":(35,150),"bass":(35,250),"vocals":(250,4000),"melody":(2500,12000)};out={}
        for key,(lo,hi) in bands.items():
            mask=(freq>=lo)&(freq<hi);isolated=np.zeros_like(spectrum);isolated[mask]=spectrum[mask];signal=np.fft.irfft(isolated,n=self.fft_size)
            out[key]=float(np.sqrt(np.mean(signal*signal))*4)
        low=mag[(freq>=35)&(freq<150)];flux=float(np.maximum(low-self._last_flux,0).mean()) if low.size else 0.0;self._last_flux=float(low.mean()) if low.size else 0.0
        out["drums"]=min(1.0,out["drums"]*1.7+flux*.08);out["bass"]=min(1.0,out["bass"]*2.2);out["vocals"]=min(1.0,out["vocals"]*2.4);out["melody"]=min(1.0,out["melody"]*2.2)
        with self._lock:
            for key,value in out.items():self._values[key]+= (value-self._values[key])*self.smoothing
            self._available=True
        return self.snapshot()
    def snapshot(self):
        with self._lock:return {"available":self._available,**self._values}
    def reset(self):
        with self._lock:
            self._available=False
            for key in self._values:self._values[key]=0.0
