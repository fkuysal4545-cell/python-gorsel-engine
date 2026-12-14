from pathlib import Path
import cv2
import numpy as np
import pygame

from core.engine import Scene


class NeonContourSketchRenderer:
    def __init__(self, width=1280, height=720):
        self.w, self.h = width, height
        self._cache_id = None
        self._glow = None
        self.progress = 0.0

    def _build_cache(self, frame_rgb):
        h, w = frame_rgb.shape[:2]
        gray = cv2.GaussianBlur(cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2GRAY), (5, 5), 0)
        edges = cv2.Canny(gray, 55, 145)
        colored = np.zeros((h, w, 3), dtype=np.uint8)
        colored[edges > 0] = (40, 225, 255)
        b1 = cv2.GaussianBlur(colored, (0, 0), 3.0)
        b2 = cv2.GaussianBlur(colored, (0, 0), 11.0)
        self._glow = np.clip(colored.astype(np.int16) + b1 + b2, 0, 255).astype(np.uint8)
        self._cache_id = (frame_rgb.shape, int(frame_rgb[::32, ::32].sum()))
        self.progress = 0.0

    def update(self, dt, audio_level=0.2):
        self.progress = min(1.0, self.progress + dt * (0.35 + audio_level * 0.6))

    def render(self, surface, source_rgb=None):
        if source_rgb is None:
            surface.fill((8, 10, 16))
            return
        key = (source_rgb.shape, int(source_rgb[::32, ::32].sum()))
        if key != self._cache_id:
            self._build_cache(source_rgb)
        h, _ = self._glow.shape[:2]
        cut_y = int(h * self.progress)
        out = np.zeros_like(self._glow)
        out[:cut_y] = self._glow[:cut_y]
        if 2 < cut_y < h - 2:
            out[cut_y - 2:cut_y + 2] = (255, 255, 255)
        surf = pygame.surfarray.make_surface(np.transpose(out, (1, 0, 2)))
        if surf.get_size() != surface.get_size():
            surf = pygame.transform.smoothscale(surf, surface.get_size())
        surface.blit(surf, (0, 0))


class NeonContourSketchScene(Scene):
    name = "Neon Contour Sketch"
    native_size = (1280, 720)

    def __init__(self, engine):
        super().__init__(engine)
        self.engine = engine
        self.renderer = NeonContourSketchRenderer(*self.native_size)
        self._source_path = None
        self._source_rgb = None

    def update(self, dt):
        self.renderer.update(dt)

    def draw(self, surface):
        path = getattr(self.engine, "current_image_path", None)
        if path != self._source_path:
            self._source_path = path
            self._source_rgb = None
            if path and Path(path).is_file():
                frame = cv2.imread(str(path), cv2.IMREAD_COLOR)
                if frame is not None:
                    self._source_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        self.renderer.render(surface, self._source_rgb)
