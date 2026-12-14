from pathlib import Path
import pygame
class MediaLoader:
 def __init__(self):self.frames=[];self.index=0;self.elapsed=0.;self.duration=.08
 def load(self,path):
  p=Path(path)
  if not p.is_file():raise FileNotFoundError(p)
  if p.suffix.lower() not in (".jpg",".jpeg",".png",".gif"):raise ValueError("unsupported image")
  self.frames=[]
  if p.suffix.lower()==".gif":
   from PIL import Image
   im=Image.open(p)
   for i in range(getattr(im,"n_frames",1)):
    im.seek(i);f=im.convert("RGBA");self.frames.append(pygame.image.fromstring(f.tobytes(),f.size,"RGBA").convert_alpha())
   self.duration=max(.02,im.info.get("duration",80)/1000)
  else:self.frames=[pygame.image.load(str(p)).convert_alpha()]
  self.index=0;return self.frames[0]
 def update(self,dt):
  if len(self.frames)>1:
   self.elapsed+=max(0,dt)
   while self.elapsed>=self.duration:self.elapsed-=self.duration;self.index=(self.index+1)%len(self.frames)
 def draw(self,surface,rect=None):
  if not self.frames:return False
  im=self.frames[self.index]
  if rect:im=pygame.transform.smoothscale(im,rect.size);surface.blit(im,rect)
  else:surface.blit(im,im.get_rect(center=surface.get_rect().center))
  return True
