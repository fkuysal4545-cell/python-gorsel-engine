import numpy as np
def value_noise(points,scale=1,seed=0):
 p=np.asarray(points,dtype=np.float32)*scale
 if p.shape[-1] not in (2,3):raise ValueError("expected 2D or 3D points")
 b=np.floor(p).astype(np.int64);f=p-b;u=f*f*(3-2*f);out=np.zeros(p.shape[:-1],np.float32)
 for mask in range(1<<p.shape[-1]):
  bits=np.array([(mask>>i)&1 for i in range(p.shape[-1])]);c=b+bits;w=np.prod(np.where(bits,u,1-u),axis=-1);phase=c[...,0]*127.1+c[...,1]*311.7+seed*19.19
  if p.shape[-1]==3:phase+=c[...,2]*74.7
  z=np.sin(phase)*43758.5453;out+=w*(2*(z-np.floor(z))-1)
 return out
def fbm(points,octaves=5,lacunarity=2,gain=.5,seed=0):
 out=0.;amp=.5;freq=1.
 for i in range(int(octaves)):out=out+amp*value_noise(points,freq,seed+i*17);freq*=lacunarity;amp*=gain
 return out
def domain_warp(points,time_value=0,strength=1.5,octaves=5):
 p=np.asarray(points,dtype=np.float32);q=p+strength*np.stack((fbm(p+time_value,octaves),fbm(p+7.3-time_value,octaves)),axis=-1);return fbm(q,octaves)
def lorenz(steps=10000,dt=.005,sigma=10,rho=28,beta=8/3,initial=(.1,0,0)):
 out=np.empty((int(steps),3),np.float32);s=np.array(initial,dtype=float)
 for i in range(len(out)):
  x,y,z=s;s+=dt*np.array([sigma*(y-x),x*(rho-z)-y,x*y-beta*z]);out[i]=s
 return out
def aizawa(steps=10000,dt=.01,initial=(.1,0,0)):
 out=np.empty((int(steps),3),np.float32);x,y,z=initial
 for i in range(len(out)):
  dx=(z-.7)*x-3.5*y;dy=3.5*x+(z-.7)*y;dz=.6+.95*z-z**3/3-(x*x+y*y)*(1+.25*z)+.1*z*x**3;x,y,z=x+dt*dx,y+dt*dy,z+dt*dz;out[i]=(x,y,z)
 return out
def gray_scott(steps=1,size=96,feed=.055,kill=.062,diffusion=(.16,.08),seed=0):
 u=np.ones((size,size),np.float32);v=np.zeros_like(u);c=size//2;u[c-4:c+4,c-4:c+4]=.5;v[c-4:c+4,c-4:c+4]=.25
 for _ in range(int(steps)):
  def lap(a):return -.0*a-a+.2*(np.roll(a,1,0)+np.roll(a,-1,0)+np.roll(a,1,1)+np.roll(a,-1,1))+.05*(np.roll(np.roll(a,1,0),1,1)+np.roll(np.roll(a,1,0),-1,1)+np.roll(np.roll(a,-1,0),1,1)+np.roll(np.roll(a,-1,0),-1,1))
  lu,lv=lap(u),lap(v);r=u*v*v;u+=diffusion[0]*lu-r+feed*(1-u);v+=diffusion[1]*lv+r-(feed+kill)*v
 return u,v
