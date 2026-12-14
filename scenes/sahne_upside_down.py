import math
import random
import pygame
from core.engine import Scene

class UpsideDownScene(Scene):
    def __init__(self,engine):
        super().__init__(engine);self.w=engine.w;self.h=engine.h;self.t=0.;self.flash=0.;self.bolt=[]
        self.spores=[[random.uniform(0,self.w),random.uniform(0,self.h),random.uniform(12,36),random.uniform(1.5,4.)] for _ in range(130)]
    def _spawn_lightning(self):
        x=random.uniform(self.w*.2,self.w*.8);y=0.;self.bolt=[(x,y)]
        while y<self.h*.72:
            x+=random.uniform(-34,34);y+=random.uniform(18,42);self.bolt.append((x,y))
        self.flash=1.
    def update(self,dt):
        dt=max(0,min(.05,float(dt)));self.t+=dt
        if random.random()<.018+float(getattr(self.engine,"stem_state",{}).get("bass",0))*.04:self._spawn_lightning()
        self.flash=max(0.,self.flash-dt*3.8)
        for sp in self.spores:
            sp[0]+=math.sin(self.t*1.4+sp[1]*.02)*18*dt;sp[1]-=sp[2]*dt
            if sp[1]<-10:sp[1]=self.h+10;sp[0]=random.uniform(0,self.w)
    def draw(self,surface):
        surface.fill((12,6,14));layer=pygame.Surface(surface.get_size(),pygame.SRCALPHA)
        if self.flash>.05:
            layer.fill((140,15,25,int(75*self.flash)))
            if len(self.bolt)>1:
                pygame.draw.lines(layer,(255,60,80,int(180*self.flash)),False,self.bolt,6)
                pygame.draw.lines(layer,(255,220,220,int(255*self.flash)),False,self.bolt,2)
        for x,y,_,sz in self.spores:pygame.draw.circle(layer,(190,200,225,130),(int(x),int(y)),max(1,int(sz)))
        surface.blit(layer,(0,0),special_flags=pygame.BLEND_ADD)
