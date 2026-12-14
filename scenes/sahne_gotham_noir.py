import math
import random
import pygame
from core.engine import Scene

class GothamNoirScene(Scene):
    def __init__(self,engine):
        super().__init__(engine);self.w=engine.w;self.h=engine.h;self.t=0.
        self.rain=[[random.uniform(0,self.w),random.uniform(0,self.h),random.uniform(520,880)] for _ in range(180)]
    def update(self,dt):
        dt=max(0,min(.05,float(dt)));self.t+=dt*(1+float(getattr(self.engine,"stem_state",{}).get("bass",0))*.8)
        for d in self.rain:
            d[0]-=95*dt;d[1]+=d[2]*dt
            if d[1]>self.h:d[1]=-20;d[0]=random.uniform(0,self.w+120)
    def draw(self,surface):
        surface.fill((8,10,16));layer=pygame.Surface(surface.get_size(),pygame.SRCALPHA)
        cx=self.w*.52+math.sin(self.t*.7)*180;cy=self.h*.28+math.cos(self.t*.5)*45
        bx,by=self.w*.18,self.h*.95
        pygame.draw.polygon(layer,(230,220,150,38),[(bx-16,by),(bx+16,by),(cx+115,cy),(cx-115,cy)])
        pygame.draw.ellipse(layer,(250,240,175,115),(cx-115,cy-68,230,136))
        bat=[(cx,cy-26),(cx+14,cy-10),(cx+58,cy-28),(cx+85,cy-6),(cx+52,cy+16),(cx+24,cy+8),(cx,cy+28),(cx-24,cy+8),(cx-52,cy+16),(cx-85,cy-6),(cx-58,cy-28),(cx-14,cy-10)]
        pygame.draw.polygon(layer,(10,12,18,240),bat)
        for x,y,_ in self.rain:pygame.draw.line(layer,(140,165,210,110),(x,y),(x-4,y+18),1)
        surface.blit(layer,(0,0))
