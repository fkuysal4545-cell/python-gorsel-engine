import numpy as np
def sphere_sdf(points,center=(0,0,0),radius=1):
 p=np.asarray(points,dtype=np.float32);c=np.asarray(center,dtype=np.float32)
 if p.shape[-1]!=3 or radius<=0:raise ValueError("expected (...,3) and positive radius")
 return np.linalg.norm(p-c,axis=-1)-radius
def box_sdf(points,half_size=(1,1,1)):
 q=np.abs(np.asarray(points))-np.asarray(half_size);return np.linalg.norm(np.maximum(q,0),axis=-1)+np.minimum(np.max(q,axis=-1),0)
def smooth_min(a,b,k):
 if not np.isfinite(k) or k<=0:raise ValueError("k must be positive")
 h=np.maximum(k-np.abs(np.asarray(a)-np.asarray(b)),0)/k
 return np.minimum(a,b)-h*h*k*.25
def metaball_field(points,centers,radii,blend=.35):
 vals=[sphere_sdf(points,c,r) for c,r in zip(centers,radii)]
 if not vals:raise ValueError("empty metaballs")
 out=vals[0]
 for v in vals[1:]:out=smooth_min(out,v,blend)
 return out
