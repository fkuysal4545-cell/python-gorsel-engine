import pygame
from core.engine import Scene
from effects.contour_reveal import ContourReveal

class ContourRevealScene(Scene):
    def __init__(self,engine,image_path=None):
        super().__init__(engine);self.reveal=ContourReveal(size=(engine.w,engine.h));self.error=None
        if image_path:self.load_image(image_path)
    def load_image(self,path):
        try:self.reveal.load(path);self.engine.current_image_path=str(path);self.error=None;return True
        except Exception as exc:self.error=f"{type(exc).__name__}: {exc}";return False
    def handle_event(self,event):
        if event.type==pygame.DROPFILE:self.load_image(event.file)
    def update(self,dt):self.reveal.update(dt)
    def draw(self,surface):
        self.reveal.set_theme(self.engine.settings.values.get("theme","CYBERPUNK"));self.reveal.draw(surface)
        if self.error and not getattr(self.engine,"clean_capture",False):
            font=pygame.font.Font(None,20);surface.blit(font.render(self.error[:100],True,(255,100,120)),(18,18))
