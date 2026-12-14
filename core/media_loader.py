from pathlib import Path
import numpy as np
import pygame
from effects.film_optics import apply_halation, apply_chromatic_dispersion

class MediaLoader:
    def __init__(self, ascii_mode=False, snow=False, post=True):
        self.frames = []
        self.index = 0
        self.elapsed = 0.0
        self.duration = 0.08
        self.ascii_mode = bool(ascii_mode)
        self.snow_enabled = bool(snow)
        self.post_enabled = bool(post)
        self.snow = np.empty((0, 2), dtype=np.float32)
        self.font = pygame.font.SysFont("consolas", 8, bold=True)
        self.charset = " .:-=+*#%@"
        self.last_surface = None
        self.source_path = None
        self._render_cache_key = None
        self._render_cache_surface = None
        self._scanline_cache = {}

    def load(self, path):
        p = Path(path)
        if not p.is_file():
            raise FileNotFoundError(p)
        if p.suffix.lower() not in (".jpg", ".jpeg", ".png", ".gif"):
            raise ValueError("unsupported image")
        self.source_path = str(p.resolve())
        self._render_cache_key = None
        self._render_cache_surface = None
        self.frames = []
        if p.suffix.lower() == ".gif":
            from PIL import Image
            im = Image.open(p)
            for i in range(getattr(im, "n_frames", 1)):
                im.seek(i)
                frame = im.convert("RGBA")
                self.frames.append(pygame.image.fromstring(frame.tobytes(), frame.size, "RGBA").convert_alpha())
                self.duration = max(0.02, im.info.get("duration", 80) / 1000)
        else:
            self.frames = [pygame.image.load(str(p)).convert_alpha()]
        self.index = 0
        self.elapsed = 0.0
        return self.frames[0]

    def set_effects(self, ascii_mode=None, snow=None, post=None):
        if ascii_mode is not None: self.ascii_mode = bool(ascii_mode)
        if snow is not None: self.snow_enabled = bool(snow)
        if post is not None: self.post_enabled = bool(post)

    def _ascii(self, image, target_size):
        tw, th = target_size
        cw, ch = 6, 9
        cols, rows = max(1, tw//cw), max(1, th//ch)
        thumb = pygame.transform.smoothscale(image, (cols, rows))
        pixels = pygame.surfarray.array3d(thumb).astype(np.float32)
        lum = (pixels[...,0]*0.2126 + pixels[...,1]*0.7152 + pixels[...,2]*0.0722).T
        output = pygame.Surface((cols*cw, rows*ch), pygame.SRCALPHA)
        for y in range(rows):
            for x in range(cols):
                idx = min(len(self.charset)-1, int(lum[y,x]/256*len(self.charset)))
                color = tuple(np.clip(pixels[x,y]*1.25, 0, 255).astype(np.uint8))
                glyph = self.font.render(self.charset[idx], True, color)
                output.blit(glyph, (x*cw, y*ch))
        return pygame.transform.smoothscale(output, target_size)

    def update(self, dt):
        if len(self.frames) > 1:
            self.elapsed += max(0.0, dt)
            while self.elapsed >= self.duration:
                self.elapsed -= self.duration
                self.index = (self.index + 1) % len(self.frames)
        if self.snow_enabled:
            self.snow[:,1] += 90.0 * max(0.0, dt)
            if len(self.snow):
                self.snow[:,1] %= 1.0

    def draw(self, surface, rect=None, zoom=1.0, fit_mode='Fit'):
        if not self.frames:
            return False
        target = rect or self.frames[self.index].get_rect(center=surface.get_rect().center)
        image = self.frames[self.index]
        source_w,source_h=image.get_size()
        target_w,target_h=target.size
        factor=min(target_w/source_w,target_h/source_h) if fit_mode=="Fit" else max(target_w/source_w,target_h/source_h)
        factor=max(0.05,min(8.0,float(zoom)))*factor
        render_size=(max(1,int(source_w*factor)),max(1,int(source_h*factor)))
        cache_key=(self.index,render_size,round(float(zoom),3),fit_mode,self.ascii_mode,self.post_enabled)
        if cache_key!=self._render_cache_key or self._render_cache_surface is None:
            if self.ascii_mode:
                rendered=self._ascii(image,render_size)
            else:
                rendered=pygame.transform.smoothscale(image,render_size)
            if self.post_enabled:
                apply_chromatic_dispersion(rendered,amount=1)
                apply_halation(rendered,threshold=205,strength=0.12,radius=14)
            self._render_cache_surface=rendered.convert_alpha() if pygame.display.get_surface() is not None else rendered
            self._render_cache_key=cache_key
        rendered=self._render_cache_surface
        previous_clip=surface.get_clip()
        surface.set_clip(target)
        surface.blit(rendered,rendered.get_rect(center=target.center))
        surface.set_clip(previous_clip)
        if self.snow_enabled:
            count = max(40, surface.get_width()//8)
            if len(self.snow) != count:
                rng = np.random.default_rng(7123)
                self.snow = np.column_stack((rng.random(count), rng.random(count))).astype(np.float32)
            for x, y in self.snow:
                px, py = int(x*surface.get_width()), int(y*surface.get_height())
                surface.set_at((px, py), (180, 205, 235))
        if self.post_enabled:
            overlay=self._scanline_cache.get(target.size)
            if overlay is None:
                overlay=pygame.Surface(target.size,pygame.SRCALPHA)
                for y in range(0,target.height,4):
                    pygame.draw.line(overlay,(0,0,0,38),(0,y),(target.width,y))
                self._scanline_cache[target.size]=overlay
            surface.blit(overlay,target.topleft)
        return True
