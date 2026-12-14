import asyncio
import math
import os
import random
import threading
import time
from pathlib import Path

import numpy as np
import pygame

from core.engine import Scene
from effects.fabrik import fabrik_step

ROOT = Path(__file__).resolve().parent.parent
ORIGINALS = ROOT / "third_party" / "zel_deneme" / "originals"


def _snow_background(width, height, seed, ascii_mode=False):
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:height, 0:width]
    horizon = (y / max(1, height))[:, :, None]
    noise = rng.random((height, width), dtype=np.float32)[:, :, None]
    top = np.array([9, 15, 29], dtype=np.float32)
    bottom = np.array([45, 55, 73], dtype=np.float32)
    rgb = top * (1.0 - horizon) + bottom * horizon
    rgb += (noise - 0.5) * 10.0
    stars = rng.random((height, width)) > 0.997
    rgb[stars] = (190, 205, 225)
    if not ascii_mode:
        return pygame.surfarray.make_surface(np.clip(rgb, 0, 255).astype(np.uint8).swapaxes(0, 1))
    source = pygame.surfarray.make_surface(np.clip(rgb, 0, 255).astype(np.uint8).swapaxes(0, 1))
    cell_w, cell_h = 3, 4
    cols, rows = width // cell_w, height // cell_h
    small = pygame.transform.smoothscale(source, (cols, rows))
    font = pygame.font.SysFont("consolas", 6, bold=True)
    chars = " .:-=+*#%@"
    cache = {ch: font.render(ch, True, (230, 238, 248)) for ch in chars}
    canvas = pygame.Surface((width, height))
    canvas.fill((4, 8, 17))
    for row in range(rows):
        for col in range(cols):
            color = small.get_at((col, row))
            lum = 0.299 * color.r + 0.587 * color.g + 0.114 * color.b
            if lum < 12:
                continue
            index = min(len(chars) - 1, int(lum / 255.0 * len(chars)))
            glyph = cache[chars[index]].copy()
            glyph.fill((color.r, color.g, color.b), special_flags=pygame.BLEND_MULT)
            canvas.blit(glyph, (col * cell_w, row * cell_h))
    return canvas


class _SourceFrameScene(Scene):
    native_size = (720, 600)
    embedded_code_panel = True

    def __init__(self, engine, source_name, title, seed):
        super().__init__(engine)
        self.source_path = ORIGINALS / source_name
        self.title = title
        self.time = 0.0
        self.rng = random.Random(seed)
        self.scene_height = 420
        self.background = _snow_background(720, self.scene_height, seed, ascii_mode=source_name == "1.py")
        self.scene_frame = pygame.Surface((720, self.scene_height)).convert()
        self.snow = [
            [self.rng.randrange(720), self.rng.randrange(self.scene_height),
             self.rng.uniform(0.8, 2.2), self.rng.randrange(1, 3), self.rng.randrange(80, 180)]
            for _ in range(150)
        ]
        self.code_lines = self.source_path.read_text(encoding="utf-8").splitlines()
        self.font = pygame.font.SysFont("consolas", 13)
        self.small = pygame.font.SysFont("consolas", 12, bold=True)
        self.panel_y = 390 if source_name == "1.py" else 350
        self.scroll = 0.0
        self.glitch = 0
        self.code_surface = pygame.Surface((700, 190), pygame.SRCALPHA).convert_alpha()

    def update(self, dt):
        self.time += max(0.0, min(float(dt), 0.05))
        for flake in self.snow:
            flake[1] += flake[2]
            flake[0] += math.sin(self.time * 1.2 + flake[1] * 0.025) * 0.22
            if flake[1] > self.scene_height:
                flake[0] = self.rng.randrange(720)
                flake[1] = -2
        if self.glitch <= 0 and self.rng.random() < 0.03:
            self.glitch = self.rng.randint(3, 6)
        else:
            self.glitch = max(0, self.glitch - 1)

    def draw(self, surface):
        self.scene_frame.blit(self.background, (0, 0))
        for x, y, speed, size, alpha in self.snow:
            pygame.draw.rect(self.scene_frame, (205, 220, 240), (int(x), int(y), size, size))
        if getattr(self, "current_song", ""):
            song = pygame.font.SysFont("consolas", 12, bold=True).render("♪ " + self.current_song[:46], True, (210, 238, 220))
            self.scene_frame.blit(song, (14, 14))
        if self.glitch:
            for _ in range(3):
                gy = self.rng.randrange(0, self.scene_height - 20)
                gh = self.rng.randrange(3, 14)
                offset = self.rng.randrange(-12, 13)
                strip = self.scene_frame.subsurface((0, gy, 720, gh)).copy()
                self.scene_frame.blit(strip, (offset, gy))
        surface.fill((12, 14, 20))
        surface.blit(self.scene_frame, (0, 0))
        self.code_surface.fill((18, 20, 28, 225))
        pygame.draw.circle(self.code_surface, (255, 95, 86), (16, 14), 5)
        pygame.draw.circle(self.code_surface, (255, 189, 46), (32, 14), 5)
        pygame.draw.circle(self.code_surface, (39, 201, 63), (48, 14), 5)
        self.code_surface.blit(self.small.render(self.title, True, (200, 205, 215)), (68, 8))
        self.code_surface.blit(self.small.render("● source frame adapter", True, (110, 220, 140)), (500, 8))
        self.scroll = (self.scroll + 1.0) % max(1, len(self.code_lines) * 17)
        for i, line in enumerate(self.code_lines):
            y = 32 + i * 17 - int(self.scroll)
            if y < 22:
                y += len(self.code_lines) * 17
            if 22 <= y < self.code_surface.get_height() - 4:
                color = (197, 134, 192) if any(k in line for k in ("def ", "import ", "for ", "if ")) else (180, 210, 240)
                self.code_surface.blit(self.font.render(line[:88], True, color), (42, y))
        surface.blit(self.code_surface, (10, self.panel_y))


class ASCIIKaleidoscopeScene(_SourceFrameScene):
    def __init__(self, engine):
        super().__init__(engine, "1.py", "ascii_kale.py", 101)


class LastNightOfYearScene(_SourceFrameScene):
    native_size = (640, 560)

    def __init__(self, engine):
        super().__init__(engine, "2.py", "last_night_of_the_year.py", 202)
        self.native_size = (640, 560)
        self.scene_frame = pygame.Surface((640, 380)).convert()
        self.background = _snow_background(640, 380, 202)
        self.snow = [[self.rng.randrange(640), self.rng.randrange(380), self.rng.uniform(.8,2.0), self.rng.randrange(1,3), self.rng.randrange(70,145)] for _ in range(140)]
        self.code_surface = pygame.Surface((620, 200), pygame.SRCALPHA).convert_alpha()
        self.panel_y = 350
        self.media_manager = None
        self.current_song = ""
        try:
            from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager
            self.media_manager = GlobalSystemMediaTransportControlsSessionManager
        except Exception:
            self.media_manager = None
        self.media_thread = None
        self.media_stop = threading.Event()
        if self.media_manager is not None:
            self.media_thread = threading.Thread(target=self._watch_media, daemon=True)
            self.media_thread.start()

    async def _read_media(self):
        sessions = await self.media_manager.request_async()
        session = sessions.get_current_session()
        if session:
            info = await session.try_get_media_properties_async()
            title, artist = info.title or "", info.artist or ""
            return f"{artist} - {title}" if artist and title else title or artist
        return ""

    def _watch_media(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        while not self.media_stop.is_set():
            try:
                self.current_song = loop.run_until_complete(self._read_media())
            except Exception:
                self.current_song = ""
            self.media_stop.wait(2.0)
        loop.close()

    def on_exit(self):
        self.media_stop.set()


class CyberCrawlerScene(Scene):
    native_size = (960, 540)
    def __init__(self, engine):
        super().__init__(engine)
        self.time = 0.0
        self.joints = []
        self.targets = []
        self.lengths = np.full(4, 42.0, dtype=np.float32)
        for leg in range(6):
            x = 420.0 + (leg - 2.5) * 30.0
            y = 285.0 + (12.0 if leg % 2 else -12.0)
            points = np.array([[x, y], [x+8, y+34], [x+20, y+65], [x+38, y+92], [x+55, y+112]], dtype=np.float32)
            self.joints.append(points)
            self.targets.append(points[-1].copy())
        self.body_points = np.array([[-90,-22],[-55,-46],[48,-42],[88,-8],[68,32],[-66,38]],dtype=np.float32)

    def update(self, dt):
        self.time += max(0.0, min(float(dt), .05))
        for i, chain in enumerate(self.joints):
            phase = self.time * 2.1 + i * 1.05
            side = -1.0 if i < 3 else 1.0
            target = np.array([480.0 + (i-2.5)*35.0 + math.sin(phase)*24.0, 330.0 + side*math.cos(phase)*22.0 + math.sin(phase*2)*10.0], dtype=np.float32)
            self.targets[i] = target
            fabrik_step(chain, target, self.lengths, iters=5)

    def draw(self, surface):
        surface.fill((4, 9, 20))
        for y in range(0, 540, 36):
            pygame.draw.line(surface, (8, 26, 43), (0,y), (960,y), 1)
        for x in range(0, 960, 36):
            pygame.draw.line(surface, (8, 26, 43), (x,0), (x,540), 1)
        center = np.array([480.0, 255.0], dtype=np.float32)
        body = [(int(p[0]+center[0]), int(p[1]+center[1])) for p in self.body_points]
        pygame.draw.polygon(surface, (12, 44, 62), body)
        pygame.draw.polygon(surface, (45, 221, 242), body, 3)
        for i, chain in enumerate(self.joints):
            points = [(int(p[0]),int(p[1])) for p in chain]
            pygame.draw.lines(surface, (13, 35, 51), False, points, 10)
            pygame.draw.lines(surface, (30, 205, 232), False, points, 3)
            for p in points[1:-1]:
                pygame.draw.circle(surface, (175, 249, 255), p, 4)
            pygame.draw.circle(surface, (255, 90, 115), points[-1], 7)
        pygame.draw.circle(surface, (255, 70, 100), (480,255), 11)
        pygame.draw.circle(surface, (255,220,190), (480,255), 4)
        font=pygame.font.SysFont("consolas",18,bold=True)
        surface.blit(font.render("CYBER CRAWLER  //  FABRIK INVERSE KINEMATICS",True,(125,226,241)),(24,22))
