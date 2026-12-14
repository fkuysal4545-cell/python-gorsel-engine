import numpy as np
try:
 from numba import njit
 NUMBA_AVAILABLE=True
except Exception:
 NUMBA_AVAILABLE=False
 def njit(*args,**kwargs):
  if args and callable(args[0]):return args[0]
  return lambda function:function

@njit(cache=True)
def integrate_particles(positions,velocities,dt):
 for i in range(positions.shape[0]):
  positions[i,0]+=velocities[i,0]*dt
  positions[i,1]+=velocities[i,1]*dt
 return positions

def accelerated_integrate(positions,velocities,dt):
 p=np.asarray(positions,dtype=np.float32).copy()
 v=np.asarray(velocities,dtype=np.float32)
 if p.shape!=v.shape or p.ndim!=2:raise ValueError("positions and velocities must have equal NxD shape")
 if NUMBA_AVAILABLE:return integrate_particles(p,v,float(dt))
 return p+v*float(dt)
