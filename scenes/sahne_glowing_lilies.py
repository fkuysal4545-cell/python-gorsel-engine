import math
import random
import pygame
from core.engine import Scene

class GlowingLiliesScene(Scene):
    def __init__(self,engine):
        super().__init__(engine);self.w=engine.w;self.h=engine.h;self.t=0.0
        self.lilies=[{"x":self.w*(.12+.19*i),"h":self.h*random.uniform(.38,.58),"phase":random.uniform(0,math.tau),"hue":(180,90,255) if i%2==0 else (70,220,255)} for i in range(5)]
        self.glow=pygame.Surface((self.w,self.h),pygame.SRCALPHA)
    def update(self,dt):
        self.t+=max(0,min(.05,float(dt)))*(1+float(getattr(self.engine,"stem_state",{}).get("bass",0))*1.5)
    def draw(self,surface):
        surface.fill((5,8,20));self.glow.fill((0,0,0,0))
        for lily in self.lilies:
            sway=math.sin(self.t*1.3+lily["phase"])*38;bx,by=lily["x"],self.h
            tx,ty=bx+sway,self.h-lily["h"]
            pts=[(bx+sway*(u**1.7),by-lily["h"]*u) for u in (i/15 for i in range(16))]
            pygame.draw.lines(self.glow,(40,180,130,140),False,pts,3)
            r,g,b=lily["hue"]
            for p in range(6):
                ang=p*math.tau/6+math.sin(self.t+lily["phase"])*.2
                px,py=tx+math.cos(ang)*42,ty+math.sin(ang)*26
                pygame.draw.line(self.glow,(r,g,b,190),(tx,ty),(px,py),4)
                pygame.draw.circle(self.glow,(255,240,160,230),(int(px),int(py)),4)
            pygame.draw.circle(self.glow,(r,g,b,55),(int(tx),int(ty)),65)
        surface.blit(self.glow,(0,0),special_flags=pygame.BLEND_ADD)
    def on_resize(self,w,h):
        self.w,self.h=w,h;self.glow=pygame.Surface((w,h),pygame.SRCALPHA)
