import pygame

from core.engine import Scene, VisualEngine
from effects.contour_reveal import ContourReveal

class ContourRevealScene(Scene):
    def __init__(self,engine,image_path=None):
        super().__init__(engine)
        self.reveal=ContourReveal(size=(engine.w,engine.h))
        self.error=None
        if image_path:
            self.load_image(image_path)

    def load_image(self,path):
        try:
            self.reveal.load(path)
            self.engine.current_image_path=str(path)
            self.error=None
            return True
        except Exception as exc:
            self.error=f"{type(exc).__name__}: {exc}"
            return False

    def handle_event(self,event):
        if event.type==pygame.DROPFILE:
            self.load_image(event.file)

    def update(self,dt):
        self.reveal.update(dt)

    def draw(self,surface):
        self.reveal.set_theme(self.engine.settings.values.get('theme','CYBERPUNK'))
        self.reveal.draw(surface)
        font=pygame.font.Font(None,18)
        status="F10 WALLPAPER EXPORT  F11 BORDERLESS PREVIEW  DROP PHOTO"
        if not getattr(self.engine,"clean_capture",False):surface.blit(font.render(status,True,(80,205,220)),(18,18))
        if self.error:
            surface.blit(font.render(self.error[:100],True,(255,100,120)),(18,40))

def main():
    import sys
    image_path=sys.argv[1] if len(sys.argv)>1 else None
    engine=VisualEngine(1080,720,"Neon Contour Reveal",60)
    engine.set_scene(ContourRevealScene(engine,image_path))
    engine.run()

if __name__=="__main__":
    main()
