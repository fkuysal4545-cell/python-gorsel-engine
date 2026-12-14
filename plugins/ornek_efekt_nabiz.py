import math
import pygame

class Plugin:
    name="Nabız Efekti"
    enabled=False
    def __init__(self,engine):
        self.engine=engine
        self.time=0.0
        self.font=pygame.font.Font(None,24)
    def update(self,dt):
        self.time+=max(0.0,float(dt))
    def draw(self,surface):
        center=(surface.get_width()//2,surface.get_height()//2)
        pulse=0.5+0.5*math.sin(self.time*3.2)
        radius=int(34+22*pulse)
        pygame.draw.circle(surface,(255,75,155),center,radius,2)
        pygame.draw.circle(surface,(255,155,205),center,max(5,radius//3),1)
