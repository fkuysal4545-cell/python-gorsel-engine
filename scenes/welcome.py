from pathlib import Path
import pygame

from core.engine import Scene
from assets.download_fonts import pygame_font

class WelcomeScene(Scene):
    def __init__(self, engine):
        super().__init__(engine)
        self.image = None
        self.path = None
        self.error = ""
        self.ascii_mode = False
        self.font = pygame_font("Inter-Medium.ttf", 28)
        self.small = pygame_font("Inter-Medium.ttf", 17)
        self.mono = pygame_font("JetBrainsMono-Regular.ttf", 13)
        self._cache_key = None
        self._cache = None
        from core.auto_director import AutoDirector
        from audio.stem_separator import StemSeparator
        from audio.loopback import LoopbackCapture
        from audio.lyrics_hud import LyricsHUD
        from audio.media_hud import MediaHUD
        from audio.media_session_worker import MediaSessionWorker
        self.director=AutoDirector()
        self.stems=StemSeparator()
        self.audio=LoopbackCapture(callback=self.stems.process)
        self._audio_attempted=False
        self.lyrics=LyricsHUD()
        self.media_hud=MediaHUD()
        self.media_worker=MediaSessionWorker(self.media_hud)
        self._last_track=""
        saved_path=getattr(engine,"current_image_path",None)
        if saved_path and Path(saved_path).is_file():
            self.load_image(saved_path)

    def load_image(self, path):
        source = Path(path)
        if not source.is_file() or source.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp", ".bmp"):
            self.error = "Desteklenmeyen veya bulunamayan görsel dosyası."
            return False
        try:
            loaded = pygame.image.load(str(source)).convert()
            self.image = loaded
            self.path = str(source.resolve())
            self.engine.current_image_path=self.path
            self.error = ""
            self._cache_key = None
            return True
        except (pygame.error, OSError) as exc:
            self.error = f"Görsel açılamadı: {exc}"
            return False

    def handle_event(self, event):
        if event.type == pygame.DROPFILE:
            self.load_image(event.file)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.image is None:
            self._choose_file()
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_o:
            self._choose_file()
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_a and self.image is not None:
            self.ascii_mode = not self.ascii_mode
            self._cache_key = None

    def _choose_file(self):
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk()
            root.withdraw()
            path = filedialog.askopenfilename(filetypes=[("Images", "*.png *.jpg *.jpeg *.webp *.bmp")])
            root.destroy()
            if path:
                self.load_image(path)
        except Exception as exc:
            self.error = f"Dosya seçici açılamadı: {type(exc).__name__}"

    def update(self,dt):
        effects=self.engine.settings.values.get("effects",{})
        self.director.enabled=bool(effects.get("Otomatik Müzik Yönetmeni",False))
        self.lyrics.enabled=bool(effects.get("Kinetik Şarkı Sözleri",False))
        if self.director.enabled or effects.get("Bas Şok Dalgası",False):
            if not self._audio_attempted:
                self.audio.start()
                self._audio_attempted=True
            self.engine.stem_state=self.stems.snapshot()
        self.director.update(dt,self.engine.stem_state)
        if self.lyrics.enabled:
            self.media_worker.start()
            if self.media_hud.available:
                track=f"{self.media_hud.artist} {self.media_hud.title}".strip()
                if track and track!=self._last_track:
                    self.lyrics.set_track(self.media_hud.title,self.media_hud.artist)
                    self._last_track=track
                playback=self.media_hud.position if self.media_hud.duration>0 else None
                self.lyrics.update(dt,float(self.engine.stem_state.get("bass",0.0)),playback)
            else:self.lyrics.update(dt,float(self.engine.stem_state.get("bass",0.0)))

    def _render_image(self, surface):
        width, height = surface.get_size()
        key = (self.path, width, height, self.ascii_mode, self.engine.settings.values.get("color_theme", "Orijinal (Temasız)"))
        if key == self._cache_key and self._cache is not None:
            return self._cache
        source = self.image
        sw, sh = source.get_size()
        scale = max(width / sw, height / sh)
        size = (max(1, round(sw * scale)), max(1, round(sh * scale)))
        fitted = pygame.transform.smoothscale(source, size)
        crop = pygame.Surface((width, height)).convert()
        crop.blit(fitted, ((width-size[0])//2, (height-size[1])//2))
        if self.ascii_mode:
            from effects.ascii_renderer import ColorASCII
            renderer = getattr(self, "_ascii_renderer", None)
            if renderer is None:
                self._ascii_renderer = ColorASCII(6, 8)
            crop = self._ascii_renderer.render(crop, (width, height), True)
        from core.color_lut import apply_lut
        pixels=pygame.surfarray.array3d(crop).transpose(1,0,2)
        graded=apply_lut(pixels,self.engine.settings.values.get("color_theme","Orijinal (Temasız)"))
        crop=pygame.surfarray.make_surface(graded.transpose(1,0,2))
        self._cache = crop
        self._cache_key = key
        return crop

    def draw(self, surface):
        if self.image is not None:
            image=self._render_image(surface)
            if self.director.enabled and self.director.zoom>1.002:
                width,height=surface.get_size()
                zoom=min(1.16,max(1.0,float(self.director.zoom)))
                scaled=pygame.transform.smoothscale(image,(int(width*zoom),int(height*zoom)))
                surface.blit(scaled,scaled.get_rect(center=surface.get_rect().center))
            else:surface.blit(image,(0,0))
            if self.director.enabled and self.director.glitch>.12:
                self.engine.post.trigger_glitch(1)
                self.engine.post.apply_vhs_glitch(surface)
            shade = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            shade.fill((2, 5, 13, 30))
            surface.blit(shade, (0, 0))
            hint = self.mono.render("O  DOSYA SEC     A  ASCII     TAB  STUDIO", True, (230, 242, 250))
            panel = pygame.Surface((hint.get_width()+28, 34), pygame.SRCALPHA)
            panel.fill((5, 10, 22, 185))
            surface.blit(panel, (18, surface.get_height()-52))
            surface.blit(hint, (32, surface.get_height()-44))
            if self.lyrics.enabled:
                self.media_hud.draw(surface)
                self.lyrics.draw(surface,energy=float(self.engine.stem_state.get("bass",0.0)))
            return
        surface.fill((7, 10, 19))
        width, height = surface.get_size()
        glow = pygame.Surface((width, height), pygame.SRCALPHA)
        pygame.draw.circle(glow, (0, 170, 185, 22), (width//2, height//2-30), min(width,height)//3)
        surface.blit(glow, (0,0))
        title = self.font.render("PHLOX  /  VISUAL STUDIO", True, (230, 242, 250))
        surface.blit(title, title.get_rect(center=(width//2, height//2-82)))
        line = self.small.render("Görseli buraya sürükleyip bırakın", True, (205, 222, 235))
        surface.blit(line, line.get_rect(center=(width//2, height//2-12)))
        sub = self.small.render("veya seçmek için tıklayın", True, (120, 160, 180))
        surface.blit(sub, sub.get_rect(center=(width//2, height//2+20)))
        zone = pygame.Rect(0,0,min(560,width-48),150)
        zone.center=(width//2,height//2+12)
        pygame.draw.rect(surface,(22,34,51),zone,border_radius=18)
        pygame.draw.rect(surface,(75,190,205),zone,1,border_radius=18)
        icon = self.font.render("+",True,(105,225,230))
        surface.blit(icon,icon.get_rect(center=(width//2,height//2-58)))
        if self.error:
            error = self.small.render(self.error[:90],True,(255,125,145))
            surface.blit(error,error.get_rect(center=(width//2,height//2+115)))
        footer = self.mono.render("PNG  JPG  JPEG  WEBP  BMP     |     TAB: CONTROL DECK",True,(90,125,145))
        surface.blit(footer,footer.get_rect(center=(width//2,height-34)))


    def on_exit(self):
        self.audio.stop()
        self.media_worker.close()
        self.lyrics.close()
