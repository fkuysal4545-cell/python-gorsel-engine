import numpy as np
class SpatialHashGrid:
 def __init__(self,cell_size=64):
  self.cell_size=float(cell_size)
  if self.cell_size<=0:raise ValueError("cell_size must be positive")
  self.cells={}
 def build(self,positions):
  p=np.asarray(positions,dtype=np.float32)
  if p.ndim!=2 or p.shape[1]!=2 or not np.isfinite(p).all():raise ValueError("positions must be finite Nx2")
  self.cells={}; c=np.floor(p/self.cell_size).astype(np.int64)
  for i,(x,y) in enumerate(c):self.cells.setdefault((int(x),int(y)),[]).append(i)
  return self
 def pairs(self,positions,radius):
  p=np.asarray(positions,dtype=np.float32);r=float(radius)
  if r<=0:raise ValueError("radius must be positive")
  self.build(p); reach=int(np.ceil(r/self.cell_size));r2=r*r;out=[]
  for i,(x,y) in enumerate(np.floor(p/self.cell_size).astype(np.int64)):
   for dx in range(-reach,reach+1):
    for dy in range(-reach,reach+1):
     for j in self.cells.get((int(x+dx),int(y+dy)),()):
      if j>i and np.sum((p[j]-p[i])**2)<=r2:out.append((i,j))
  return np.asarray(out,dtype=np.int32).reshape(-1,2)
