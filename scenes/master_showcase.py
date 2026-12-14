import math,random,time
import numpy as np,pygame
from core.engine import Scene,VisualEngine
from core.modulator import ModulationMatrix
from core.spatial_grid import SpatialHashGrid
from core.themes import ThemeManager
from core.exporter import VideoExporter
from audio.onset import SpectralFluxOnset
from audio.media_hud import MediaHUD
from effects.organic_math import lorenz
class MasterShowcase(Scene):
 def __init__(self,engine,seed=None):
  super().__init__(engine);self.seed=int(seed if seed is not None else time.time_ns()&0xffffffff);self.seed_all();self.theme=ThemeManager();self.matrix=ModulationMatrix();self.matrix.add_route("lfo","zoom",.05,1,(.9,1.1),.2);self.matrix.add_route("mouse_speed","speed",.7,1,(.5,2.5),.15);self.onset=SpectralFluxOnset();self.media=MediaHUD();self.exporter=None;self.recording=False;self.dither=False;self.glitch=False;self.vhs=False;self.feedback=False;self.rotation=0.;self.mouse_speed=0.;self.font=pygame.font.Font(None,22);self.small=pygame.font.Font(None,17);self.count=900;self.positions=np.column_stack((np.random.uniform(0,engine.w,self.count),np.random.uniform(0,engine.h,self.count))).astype(np.float32);self.velocities=np.random.normal(0,20,(self.count,2)).astype(np.float32);self.grid=SpatialHashGrid(65);self.time=0.;self.attractor=lorenz(1800,.006);self._last_mouse=pygame.mouse.get_pos();self.export_error=None
 def seed_all(self):random.seed(self.seed);np.random.seed(self.seed)
 def new_seed(self):
  self.seed=random.SystemRandom().randrange(2**32);self.seed_all();self.positions[:]=np.column_stack((np.random.uniform(0,self.engine.w,self.count),np.random.uniform(0,self.engine.h,self.count)));self.velocities[:]=np.random.normal(0,20,(self.count,2))
 def handle_event(self,e):
  if e.type==pygame.KEYDOWN:
   if e.key==pygame.K_F5:self.new_seed()
   elif e.key==pygame.K_t:self.theme.next()
   elif e.key==pygame.K_d:self.dither=not self.dither
   elif e.key==pygame.K_g:self.glitch=not self.glitch
   elif e.key==pygame.K_v:self.vhs=not self.vhs
   elif e.key==pygame.K_F9:self.feedback=not self.feedback;self.engine.post.clear_feedback()
   elif e.key==pygame.K_F12:
    try:
     if not self.recording:self.exporter=VideoExporter();self.exporter.start("master_showcase.mp4");self.recording=True
     else:self.exporter.close();self.exporter=None;self.recording=False
    except Exception as ex:self.export_error=str(ex);self.recording=False
   elif e.key==pygame.K_SPACE:self.engine.timeline.toggle_pause()
 def update(self,dt):
  self.time+=dt;m=np.asarray(pygame.mouse.get_pos(),np.float32);self.mouse_speed=min(1200,float(np.linalg.norm(m-self._last_mouse))/max(dt,1e-4));self._last_mouse=m;self.matrix.set_source("lfo",math.sin(self.time*.8));self.matrix.set_source("mouse_speed",self.mouse_speed/1200);v=self.matrix.update(dt,{"zoom":1.,"speed":1.});self.rotation+=dt*v["speed"];self.positions+=self.velocities*dt*v["speed"];self.positions[:,0]%=self.engine.w;self.positions[:,1]%=self.engine.h;self.velocities+=np.column_stack((np.sin(self.positions[:,1]*.008+self.time),np.cos(self.positions[:,0]*.007-self.time))).astype(np.float32)*dt*13;self.velocities*=.995
  if self.glitch and self.onset.onset:self.engine.post.trigger_glitch(5)
 def draw(self,surface):
  c=self.theme.current;surface.fill(c["background"]);pairs=self.grid.pairs(self.positions,82)
  for i,j in pairs[:2500]:pygame.draw.line(surface,c["secondary"],self.positions[i].astype(int),self.positions[j].astype(int),1)
  for x,y in self.positions.astype(np.int32):pygame.draw.circle(surface,c["primary"],(int(x),int(y)),2)
  center=(surface.get_width()//2,surface.get_height()//2);r=int(min(surface.get_size())*.16*(1+.05*math.sin(self.time*2)))
  for k in range(3):pygame.draw.circle(surface,c["accent"],center,int(r*(1+k*.16)),1)
  for i in range(12):
   a=self.rotation+i*math.tau/12;pygame.draw.line(surface,c["primary"],center,(int(center[0]+math.cos(a)*r),int(center[1]+math.sin(a)*r)),2)
  surface.blit(self.font.render("PYTHON GORSEL ENGINE V5.0 ULTIMATE",True,c["accent"]),(24,20));surface.blit(self.small.render(f"SEED {self.seed}  FPS {self.engine.clock.get_fps():.0f}  THEME {self.theme.names[self.theme.index]}  PARTICLES {self.count}",True,c["primary"]),(24,50));surface.blit(self.small.render(f"F9 FEEDBACK {self.feedback}  D DITHER {self.dither}  G GLITCH {self.glitch}  V VHS {self.vhs}",True,c["accent"]),(24,74))
  for i,line in enumerate(("curl flow / spatial hash / modulation matrix","SDF metaballs / spectral flux / film optics","deterministic seed / feedback / CRT / attractors")):surface.blit(self.small.render(line,True,c["secondary"]),(24,surface.get_height()-76+i*18))
  self.media.draw(surface,self.small)
  if self.feedback:self.engine.post.apply_feedback(surface,True)
  if self.vhs:self.engine.post.trigger_glitch(1);self.engine.post.apply_vhs_glitch(surface)
  if self.dither:self.engine.post.apply_bayer_dither(surface,c["palette"],22)
  if self.glitch:self.engine.post.apply_vhs_glitch(surface)
  self.engine.post.apply_crt(surface)
  if self.recording and self.exporter:
   try:self.exporter.write(surface)
   except Exception as ex:self.export_error=str(ex);self.exporter.close();self.exporter=None;self.recording=False
 def on_exit(self):
  if self.exporter:self.exporter.close();self.exporter=None
def main():
 e=VisualEngine(1080,720,"Python Görsel Engine V5.0 Ultimate",60);e.set_scene(MasterShowcase(e));e.run()
if __name__=="__main__":main()
