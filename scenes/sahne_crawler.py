import math
import numpy as np
import pygame
from PIL import Image,ImageDraw,ImageFilter
from core.engine import Scene

def fabrik(points,target,lengths,iterations=12):
    p=np.asarray(points,dtype=np.float32).copy();root=p[0].copy();target=np.asarray(target,dtype=np.float32);lengths=np.asarray(lengths,dtype=np.float32)
    if len(p)<2 or len(lengths)!=len(p)-1:return p
    total=float(lengths.sum());delta=target-root;dist=float(np.linalg.norm(delta))
    if dist>=total:
        direction=delta/(dist+1e-8)
        for i in range(1,len(p)):p[i]=p[i-1]+direction*lengths[i-1]
        return p
    for _ in range(max(1,int(iterations))):
        p[-1]=target
        for i in range(len(p)-2,-1,-1):
            d=p[i]-p[i+1];p[i]=p[i+1]+d/(np.linalg.norm(d)+1e-8)*lengths[i]
        p[0]=root
        for i in range(len(p)-1):
            d=p[i+1]-p[i];p[i+1]=p[i]+d/(np.linalg.norm(d)+1e-8)*lengths[i]
        if np.linalg.norm(p[-1]-target)<.5:break
    return p

class CyberCrawlerScene(Scene):
    def __init__(self,engine):
        super().__init__(engine);self.time=0.;self.target=np.array([engine.w*.5,engine.h*.5],np.float32);self.legs=[]
        for i in range(8):
            a=i*math.tau/8;root=np.array([engine.w*.5+math.cos(a)*18,engine.h*.52+math.sin(a)*14],np.float32)
            points=np.array([root,root+[math.cos(a)*25,math.sin(a)*25],root+[math.cos(a)*52,math.sin(a)*52],root+[math.cos(a)*78,math.sin(a)*78]],np.float32)
            self.legs.append((a,points,np.array([25,27,28],np.float32)))
    def update(self,dt):self.time+=min(.05,max(0,float(dt)))
    def handle_event(self,event):
        if event.type==pygame.MOUSEMOTION:self.target=np.asarray(event.pos,np.float32)
    def draw(self,surface):
        w,h=surface.get_size();s=2;canvas=Image.new("RGBA",(w*s,h*s),(3,6,13,255));d=ImageDraw.Draw(canvas,"RGBA");cx,cy=w*.5,h*.52
        for i,(angle,base,lengths) in enumerate(self.legs):
            phase=self.time*2.2+i*math.pi/4;foot=np.array([cx+math.cos(angle)*105+math.cos(phase)*15,cy+math.sin(angle)*76+math.sin(phase)*12],np.float32)
            if np.linalg.norm(self.target-foot)<125:foot=self.target*.55+foot*.45
            pts=base.copy();pts[0]=[cx+math.cos(angle)*15,cy+math.sin(angle)*12];pts=fabrik(pts,foot,lengths)
            coords=[(int(x*s),int(y*s)) for x,y in pts]
            d.line(coords,fill=(5,18,30,255),width=11*s,joint="curve");d.line(coords,fill=(38,211,225,235),width=3*s,joint="curve");d.line(coords,fill=(210,250,255,210),width=s,joint="curve")
            for x,y in coords[1:-1]:d.ellipse((x-4*s,y-4*s,x+4*s,y+4*s),fill=(190,245,250,255),outline=(20,90,110,255),width=s)
        d.ellipse((int((cx-23)*s),int((cy-18)*s),int((cx+23)*s),int((cy+18)*s)),fill=(12,24,38,255),outline=(105,220,230,255),width=2*s)
        glow=canvas.filter(ImageFilter.GaussianBlur(7*s));canvas=Image.alpha_composite(glow,canvas).resize((w,h),Image.Resampling.LANCZOS)
        pygame.surfarray.blit_array(surface,np.asarray(canvas.convert("RGB")).transpose(1,0,2))


def fabrik_step(joints,target,lengths,iters=4):
    return fabrik(joints,target,lengths,iterations=max(1,int(iters)))
