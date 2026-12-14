import math
import pygame
import numpy as np
from core.engine import Scene
from effects.fractals import l_system,mandelbulb_slice
from audio.loopback import LoopbackCapture
from audio.stem_separator import StemSeparator

class FractalNatureScene(Scene):
    def __init__(self,engine):
        super().__init__(engine);self.time=0.0;self.growth=0.0;self.bass=0.0;self.melody=0.0;self.segments=l_system(iterations=5,length=4.0);self.font=pygame.font.Font(None,22);self.surface=None;self._mandel_timer=0.0;self.stems=StemSeparator();self.audio=LoopbackCapture(callback=self.stems.process)
    def on_enter(self):
        self.audio.start()
    def update(self,dt):
        self.time+=dt;self.growth=min(1.0,self.growth+dt*.12);stems=self.stems.snapshot();self.engine.stem_state=stems;self.bass=float(stems.get("bass",0));self.melody=float(stems.get("melody",0));self._mandel_timer+=dt
        if self._mandel_timer>.12:self._mandel_timer=0;self.surface=mandelbulb_slice(150,110,self.time)
    def draw(self,surface):
        surface.fill((3,5,15));center=(surface.get_width()//2,surface.get_height()//2+100);scale=min(surface.get_width()/700,surface.get_height()/520);angle=math.sin(self.time*.35)*.12+self.bass*.28
        for i,(a,b) in enumerate(self.segments[:int(len(self.segments)*self.growth)]):
            ax=int(center[0]+(a[0]*math.cos(angle)-a[1]*math.sin(angle))*scale);ay=int(center[1]+(a[0]*math.sin(angle)+a[1]*math.cos(angle))*scale);bx=int(center[0]+(b[0]*math.cos(angle)-b[1]*math.sin(angle))*scale);by=int(center[1]+(b[0]*math.sin(angle)+b[1]*math.cos(angle))*scale);color=(35+int(self.melody*80),180+int(self.bass*60),170+int(self.melody*70));pygame.draw.line(surface,color,(ax,ay),(bx,by),1)
            if i%11==0:pygame.draw.circle(surface,(170,250,240),(bx,by),2+int(self.bass*3))
        if self.surface is not None:
            rgb=np.repeat((self.surface*255).astype(np.uint8)[:,:,None],3,axis=2);image=pygame.surfarray.make_surface(np.transpose(rgb,(1,0,2)));image.set_alpha(170);surface.blit(image,(surface.get_width()-190,22))
        surface.blit(self.font.render("FRACTAL NATURE | L-SYSTEM + MANDELBULB",True,(110,230,230)),(22,20))
    def on_exit(self):
        self.audio.stop()
    def handle_event(self,event):
        if event.type==pygame.KEYDOWN and event.key==pygame.K_r:self.growth=0.0
