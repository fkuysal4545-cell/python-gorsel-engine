import math
import numpy as np

def l_system(axiom="F",rules=None,iterations=4,angle=math.radians(24),length=5.0,seed=0):
    rules=rules or {"F":"FF+[+F-F-F]-[-F+F+F]"};text=str(axiom)
    for _ in range(max(0,min(7,int(iterations)))):
        text="".join(rules.get(c,c) for c in text)
        if len(text)>250000:text=text[:250000];break
    x=y=0.0;heading=-math.pi/2;stack=[];segments=[]
    for char in text:
        if char in "Ff":
            nx=x+math.cos(heading)*length;ny=y+math.sin(heading)*length
            if char=="F":segments.append(((x,y),(nx,ny)))
            x,y=nx,ny
        elif char=="+":heading+=angle
        elif char=="-":heading-=angle
        elif char=="[":stack.append((x,y,heading))
        elif char=="]" and stack:x,y,heading=stack.pop()
    return segments

def mandelbulb(points,power=8,iterations=8):
    p=np.asarray(points,dtype=np.float32)
    if p.shape[-1]!=3:raise ValueError("points must end in dimension 3")
    z=p.astype(np.float64).copy();radius=np.linalg.norm(z,axis=-1);escaped=np.zeros(radius.shape,dtype=bool)
    for _ in range(max(1,int(iterations))):
        active=(radius<2)&(~escaped)
        if not np.any(active):break
        za=z[active];r=np.linalg.norm(za,axis=-1);safe=np.maximum(r,1e-9);theta=np.arccos(np.clip(za[:,2]/safe,-1,1));phi=np.arctan2(za[:,1],za[:,0]);zr=np.power(safe,int(power));theta*=int(power);phi*=int(power)
        z[active]=zr[:,None]*np.stack((np.sin(theta)*np.cos(phi),np.sin(theta)*np.sin(phi),np.cos(theta)),axis=-1)+p[active];radius=np.linalg.norm(z,axis=-1);escaped|=radius>2
    return radius.astype(np.float32)

def mandelbulb_slice(width=160,height=120,time_value=0.0,scale=1.7):
    x=np.linspace(-1.5,1.5,int(width),dtype=np.float32);y=np.linspace(-1.2,1.2,int(height),dtype=np.float32);xx,yy=np.meshgrid(x,y);points=np.stack((xx,yy,np.full_like(xx,math.sin(time_value*.25)*.25)),axis=-1)
    return np.clip(1-mandelbulb(points*scale,iterations=7)*.5,0,1)
