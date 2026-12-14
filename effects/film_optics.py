import numpy as np
import pygame
def apply_halation(surface,threshold=190,strength=.35,radius=12):
 p=pygame.surfarray.array3d(surface).astype(np.float32);m=np.clip((p.max(2)-threshold)/max(1,255-threshold),0,1);g=pygame.surfarray.make_surface(np.clip(p*m[...,None],0,255).astype(np.uint8));small=pygame.transform.smoothscale(g,(max(1,surface.get_width()//radius),max(1,surface.get_height()//radius)));bloom=pygame.transform.smoothscale(small,surface.get_size());red=pygame.Surface(surface.get_size());red.fill((255,70,35));red.blit(bloom,(0,0),special_flags=pygame.BLEND_MULT);red.set_alpha(int(255*max(0,min(1,strength))));surface.blit(red,(0,0),special_flags=pygame.BLEND_ADD);return surface
def apply_chromatic_dispersion(surface,amount=2):
 p=pygame.surfarray.array3d(surface);w,h=surface.get_size();yy,xx=np.mgrid[0:h,0:w];shift=np.clip(((xx-w/2)**2+(yy-h/2)**2)/(max(1,w*h/4))*amount,0,12).astype(int);o=p.copy()
 for x in range(w):
  d=int(shift[0,x]);o[x,:,0]=p[min(w-1,x+d),:,0];o[x,:,2]=p[max(0,x-d),:,2]
 pygame.surfarray.blit_array(surface,o);return surface
