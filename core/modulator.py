import math
class ModulationMatrix:
 def __init__(self): self.sources={}; self.routes=[]; self.targets={}
 @staticmethod
 def lfo(wave,t,f=1,phase=0):
  p=(t*f+phase)%1
  if wave=="sin": return math.sin(math.tau*p)
  if wave=="tri": return 1-4*abs(p-.5)
  if wave=="saw": return 2*p-1
  if wave=="square": return 1 if p<.5 else -1
  raise ValueError("unknown LFO")
 def set_source(self,n,v):
  v=float(v)
  if not math.isfinite(v): raise ValueError("non-finite source")
  self.sources[n]=v
 def add_route(self,source,target,scale=1,offset=0,clamp=(-1e30,1e30),smoothing=0,combine="replace"):
  lo,hi=clamp
  if lo>hi or smoothing<0 or smoothing>=1 or combine not in ("replace","add","multiply"): raise ValueError("invalid route")
  self.routes.append(dict(source=source,target=target,scale=scale,offset=offset,lo=lo,hi=hi,smooth=smoothing,combine=combine,value=0,ready=False))
 def update(self,dt,targets=None):
  if targets is not None:self.targets=targets
  for r in self.routes:
   v=max(r["lo"],min(r["hi"],self.sources.get(r["source"],0)*r["scale"]+r["offset"]))
   if r["ready"] and r["smooth"]: v=r["value"]+(v-r["value"])*(1-math.exp(-max(0,dt)/r["smooth"]))
   r["value"]=v;r["ready"]=True
   old=self.targets.get(r["target"],0)
   self.targets[r["target"]]=v if r["combine"]=="replace" else old+v if r["combine"]=="add" else old*v
  return self.targets
