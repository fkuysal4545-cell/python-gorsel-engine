import math
import random
import pygame
from core.engine import Scene

class TitanOmnitrixScene(Scene):
    def __init__(self,engine):
        super().__init__(engine);self.w=engine.w;self.h=engine.h;self.t=0.;self.bolt_alpha=0.;self.bolts=[]
    def _trigger_lightning(self):
        cx,cy=self.w*.5,self.h*.5;self.bolts=[]
        for _ in range(4):
            ang=random.uniform(0,math.tau);x,y=cx,cy;pts=[(x,y)]
            for _ in range(12):
                x+=math.cos(ang)*32+random.uniform(-22,22);y+=math.sin(ang)*32+random.uniform(-22,22);pts.append((x,y))
            self.bolts.append(pts)
        self.bolt_alpha=1.
    def update(self,dt):
        bass=float(getattr(self.engine,"stem_state",{}).get("bass",0));self.t+=max(0,min(.05,float(dt)))*(1.2+bass*2.5)
        if bass>.55 and self.bolt_alpha<.2:self._trigger_lightning()
        self.bolt_alpha=max(0.,self.bolt_alpha-max(0,float(dt))*3.5)
    def draw(self,surface):
        surface.fill((6,12,10));layer=pygame.Surface(surface.get_size(),pygame.SRCALPHA);cx,cy=self.w//2,self.h//2
        if self.bolt_alpha>.05:
            for pts in self.bolts:
                pygame.draw.lines(layer,(255,200,40,int(190*self.bolt_alpha)),False,pts,5)
                pygame.draw.lines(layer,(255,250,210,int(255*self.bolt_alpha)),False,pts,2)
        for idx,rad in enumerate((90,135,175)):
            pygame.draw.circle(layer,(40,255,110,90-idx*20),(cx,cy),rad,2)
            for k in range(8):
                ang=self.t*(1. if idx%2==0 else -.8)+k*(math.pi/4)
                pygame.draw.circle(layer,(80,255,140,220),(int(cx+math.cos(ang)*rad),int(cy+math.sin(ang)*rad)),4)
        s=54;pygame.draw.polygon(layer,(50,255,120,170),[(cx-s,cy-s),(cx+s,cy-s),(cx,cy),(cx+s,cy+s),(cx-s,cy+s),(cx,cy)])
        surface.blit(layer,(0,0),special_flags=pygame.BLEND_ADD)
