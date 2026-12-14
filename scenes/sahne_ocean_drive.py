import math
import numpy as np
import pygame
from core.engine import Scene

class OceanDriveScene(Scene):
    def __init__(self,engine):
        super().__init__(engine);self.w=engine.w;self.h=engine.h;self.t=0.;self.cv2=None;self._map=None
        try:import cv2;self.cv2=cv2
        except Exception:pass
        self._road=np.zeros((self.h,self.w,3),np.uint8)
        self._map_surface=pygame.Surface((150,150),pygame.SRCALPHA)
    def update(self,dt):self.t+=max(0,min(.05,float(dt)))*(1+float(getattr(self.engine,"stem_state",{}).get("bass",0))*.6)
    def draw(self,surface):
        w,h=surface.get_size();horizon=int(h*.43);y=np.arange(h,dtype=np.float32)[:,None]
        sky=np.zeros((h,w,3),np.uint8)
        stops=np.array([[10,8,35],[65,18,85],[235,74,105],[255,174,105]],np.float32)
        v=np.clip(np.arange(h,dtype=np.float32)/max(1,horizon),0,1)
        for c in range(3):sky[:,:,c]=np.interp(v,[0,.38,.72,1],[stops[0,c],stops[1,c],stops[2,c],stops[3,c]])[:,None]
        sky[horizon:]=np.array([10,8,30],np.uint8)
        cx=w*.5+math.sin(self.t*.22)*w*.05
        sun_y=horizon*.63
        yy,xx=np.mgrid[:h,:w].astype(np.float32)
        dist=np.sqrt((xx-cx)**2+(yy-sun_y)**2)
        sun=np.clip((w*.13-dist)/3,0,1)
        for stripe in range(7):
            sy=int(sun_y+stripe*max(3,int(h*.012)))
            if sy<horizon and stripe and stripe%2==1:
                cv_line=(int(cx-w*.13),sy,int(cx+w*.13),sy)
                if self.cv2 is not None:self.cv2.line(sky,(cv_line[0],cv_line[1]),(cv_line[2],cv_line[3]),(10,8,30),max(1,int(h*.008)))
                else:pygame.draw.line(surface,(10,8,30),cv_line[:2],cv_line[2:],2)
        glow=(sun[...,None]*np.array([1.0,.28,.35],np.float32)[None,None,:]*255)
        sky=np.clip(sky.astype(np.float32)+glow,0,255).astype(np.uint8)
        road=sky.copy()
        for row in range(horizon,h):
            p=(row-horizon)/max(1,h-horizon);half=(w*.018+p*w*.52)
            left=int(cx-half);right=int(cx+half)
            road[row,max(0,left):min(w,right)]=[18,12,42]
            dash=((p*22-self.t*3)%1)<.42
            if dash:
                ww=max(1,int(p*w*.012));mid=int(cx)
                road[row,max(0,mid-ww):min(w,mid+ww)]=[255,180,210]
            edge=max(1,int(p*w*.006))
            road[row,max(0,left-edge):max(0,left)]=[255,45,170]
            road[row,min(w,right):min(w,right+edge)]=[20,210,255]
        if self.cv2 is not None:
            for side in (-1,1):
                for i in range(5):
                    z=(i*.22+(self.t*.12)%1)
                    scale=.18+z*1.3;x=int(cx+side*(w*.08+z*w*.58));base=int(horizon+z*(h-horizon))
                    top=int(base-scale*h*.55)
                    self.cv2.line(road,(x,base),(x,top),(7,8,24),max(1,int(scale*5)))
                    for k in range(6):
                        ang=k*math.tau/6;ex=int(x+math.cos(ang)*scale*w*.13);ey=int(top+math.sin(ang)*scale*h*.10)
                        self.cv2.line(road,(x,top),(ex,ey),(7,8,24),max(1,int(scale*3)))
        pygame.surfarray.blit_array(surface,road.transpose(1,0,2))
        self._draw_minimap(surface)
    def _draw_minimap(self,surface):
        panel=self._map_surface;panel.fill((4,8,18,185));pygame.draw.circle(panel,(80,220,230,150),(75,75),67,2)
        for i in range(8):
            a=self.t*.35+i*math.tau/8;r=23+(i%3)*12
            pygame.draw.circle(panel,(60,200,255,110),(int(75+math.cos(a)*r),int(75+math.sin(a)*r)),3)
        pygame.draw.polygon(panel,(255,90,170),( (75,48),(68,88),(75,80),(82,88) ))
        surface.blit(panel,(16,surface.get_height()-166))
    def on_resize(self,w,h):
        self.w,self.h=w,h;self._road=np.zeros((h,w,3),np.uint8)
