import importlib.util
import os
import sys
import types
from pathlib import Path

import numpy as np
import pygame
from PIL import ImageFont

from core.engine import Scene

ROOT = Path(__file__).resolve().parent.parent
ZEL_ROOT = ROOT / "third_party" / "zel_deneme" / "originals"
CLOWNFISH_PATH = ROOT / "third_party" / "ascii_lab" / "01-clownfish" / "clownfish.py"
CLOWNFISH_PREVIEW_PATH = ROOT / "scenes" / "renderers" / "clownfish_preview.py"
_MODULES = {}


def _font_paths():
    candidates = (
        "C:/Windows/Fonts/consola.ttf",
        "C:/Windows/Fonts/consolab.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "DejaVuSansMono.ttf",
        "consola.ttf",
    )
    return [p for p in candidates if os.path.isfile(p)]


def _load_source(path, name):
    path = Path(path).resolve()
    key = (str(path), name)
    if key in _MODULES:
        return _MODULES[key]
    real_exists = os.path.exists
    real_truetype = ImageFont.truetype
    fonts = _font_paths()
    fallback = fonts[0] if fonts else None
    def exists(candidate):
        return real_exists(candidate) or (
            fallback is not None and isinstance(candidate, str)
            and candidate.startswith("/usr/share/fonts/")
        )
    def truetype(font, *args, **kwargs):
        selected = font
        if isinstance(font, str) and not real_exists(font):
            if fallback is None:
                raise OSError("No compatible monospace font is installed.")
            selected = fallback
        return real_truetype(selected, *args, **kwargs)
    os.path.exists = exists
    ImageFont.truetype = truetype
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        if spec is None or spec.loader is None:
            raise ImportError(f"Cannot load original source: {path}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        module.ImageFont = types.SimpleNamespace(
            truetype=truetype,
            load_default=ImageFont.load_default,
        )
    finally:
        os.path.exists = real_exists
        ImageFont.truetype = real_truetype
    _MODULES[key] = module
    return module


def _rgb_array(frame):
    if hasattr(frame, "convert") and hasattr(frame, "getdata"):
        frame = np.asarray(frame.convert("RGB"))
    arr = np.asarray(frame)
    if arr.ndim != 3 or arr.shape[2] < 3:
        raise ValueError(f"Original renderer returned an unsupported frame shape: {arr.shape}")
    arr = arr[..., :3]
    if arr.dtype != np.uint8:
        values = np.nan_to_num(arr, copy=False)
        if values.size and float(values.max()) <= 1.5:
            values = values * 255.0
        arr = np.clip(values, 0, 255).astype(np.uint8)
    return np.ascontiguousarray(arr)


def _blit_rgb(surface, frame, nearest=False, gpu_upscale=False):
    arr = _rgb_array(frame)
    height, width = arr.shape[:2]
    surface.fill((0, 0, 0))
    target_w, target_h = surface.get_size()
    scale = min(target_w / max(1, width), target_h / max(1, height))
    size = (max(1, int(round(width * scale))), max(1, int(round(height * scale))))
    if gpu_upscale:
        try:
            import cv2
            from scenes.gpu_upscale import upscale_rgb
            reduced = cv2.resize(arr, (max(1, width // 2), max(1, height // 2)), interpolation=cv2.INTER_AREA)
            expanded = upscale_rgb(reduced, size)
            if expanded is not None:
                arr = expanded
                width, height = size
        except Exception:
            pass
    source = pygame.image.frombuffer(arr.tobytes(), (width, height), "RGB")
    if size == source.get_size():
        rendered = source
    elif nearest:
        rendered = pygame.transform.scale(source, size)
    else:
        rendered = pygame.transform.smoothscale(source, size)
    surface.blit(rendered, ((target_w - size[0]) // 2, (target_h - size[1]) // 2))


def window_to_native(engine, position, native_size):
    window_w, window_h = engine.screen.get_size()
    native_w, native_h = native_size
    scale = min(window_w / max(1, native_w), window_h / max(1, native_h))
    offset_x = (window_w - native_w * scale) * 0.5
    offset_y = (window_h - native_h * scale) * 0.5
    x = (float(position[0]) - offset_x) / max(scale, 1e-9)
    y = (float(position[1]) - offset_y) / max(scale, 1e-9)
    return (
        min(max(x, 0.0), float(native_w - 1)),
        min(max(y, 0.0), float(native_h - 1)),
    )


class _PreviewFrameCache:
    def _init_preview_cache(self):
        self.render_stride = 2
        self._render_tick = 0
        self._cached_frame = None
        self._cached_mode = None

    def _draw_cached(self, surface, render):
        engine = self.engine
        recording = (
            getattr(engine, "global_exporter", None) is not None
            or getattr(getattr(engine, "wallpaper_publisher", None), "state", None) in ("capturing", "processing")
            or bool(getattr(engine.active_scene, "recording", False))
        )
        stride = 1 if recording else self.render_stride
        preview_fast = not recording
        mode = (stride, preview_fast)
        self._render_tick += 1
        should_render = (
            self._cached_frame is None
            or mode != self._cached_mode
            or stride == 1
            or self._render_tick % stride == 1
        )
        if should_render:
            render(surface, preview_fast)
            self._cached_frame = surface.copy()
            self._cached_mode = mode
        else:
            surface.blit(self._cached_frame, (0, 0))


class ClownfishScene(_PreviewFrameCache, Scene):
    embedded_code_panel = True
    native_size = (1080, 1920)
    source_path = CLOWNFISH_PATH

    def __init__(self, engine):
        super().__init__(engine)
        self.module = _load_source(CLOWNFISH_PREVIEW_PATH, "phlox_ascii_lab_clownfish_preview")
        self.full_module = None
        self.time = 0.0
        self._init_preview_cache()

    def update(self, dt):
        self.time += max(0.0, min(float(dt), 0.05))

    def draw(self, surface):
        show_code = bool(self.engine.settings.values.get("effects", {}).get("Canlı Kod Paneli", False))
        def render(target, preview_fast):
            if preview_fast:
                frame = self.module.frame(self.time, code=show_code, preview_fast=True)
            else:
                if self.full_module is None:
                    self.full_module = _load_source(CLOWNFISH_PATH, "phlox_ascii_lab_clownfish_full")
                frame = self.full_module.frame(self.time, code=show_code)
            _blit_rgb(target, frame, gpu_upscale=preview_fast)
        self._draw_cached(surface, render)


class CrimsonEyeSourceScene(Scene):
    native_size = (648, 704)
    source_path = ZEL_ROOT / "3.py"

    def __init__(self, engine):
        super().__init__(engine)
        self.module = _load_source(self.source_path, "phlox_zel_crimson_eye")
        self.state = self.module.setup()
        self.time = 0.0
        self.mx = self.module.EX
        self.my = self.module.EY
        self.speed = 0.0
        self.clicks = []
        self.previous = (self.mx, self.my)

    def update(self, dt):
        self.time += max(0.0, min(float(dt), 0.05))
        self.speed *= 0.85
        self.clicks = [t for t in self.clicks if self.time - t < 1.5]

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.mx, self.my = window_to_native(self.engine, event.pos, self.native_size)
            self.speed = float(np.hypot(self.mx - self.previous[0], self.my - self.previous[1])) * 60.0
            self.previous = (self.mx, self.my)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.clicks.append(self.time)

    def draw(self, surface):
        frame = self.module.render_live(
            self.time, self.mx, self.my, self.speed, self.clicks, self.state
        )
        _blit_rgb(surface, frame)


class ChristmasCatMusicBoxScene(Scene):
    native_size = (1280, 720)
    source_path = ZEL_ROOT / "4.py"

    def __init__(self, engine):
        super().__init__(engine)
        self.module = _load_source(self.source_path, "phlox_zel_christmas_cat")
        self.scene_state = self.module.build_scene()
        self.particles = self.module.ParticlePool(240)
        self.time = 0.0
        self.last_dt = 1.0 / 60.0
        self.audio = None
        try:
            self.audio = self.module.SoundEngine()
            self.audio.start_music()
        except Exception:
            self.audio = None

    def update(self, dt):
        delta = max(0.0, min(float(dt), 0.05))
        self.last_dt = delta
        self.time = (self.time + delta) % float(self.module.LOOP_DUR)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_m and self.audio is not None:
            self.audio.toggle_mute()
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_r:
            self.time = 0.0

    def draw(self, surface):
        small = self.module.render_frame(self.time, self.last_dt, self.scene_state, self.particles)
        _blit_rgb(surface, small, nearest=True)

    def on_exit(self):
        if self.audio is not None:
            try:
                self.audio.toggle_mute()
            except Exception:
                pass


class ASCIIHeart30LanguagesScene(Scene):
    native_size = (720, 1280)
    source_path = ZEL_ROOT / "5.py"

    def __init__(self, engine):
        super().__init__(engine)
        self.module = _load_source(self.source_path, "phlox_zel_ascii_heart")
        self.time = 0.0

    def update(self, dt):
        self.time = (self.time + max(0.0, min(float(dt), 0.05))) % float(self.module.DUR)

    def draw(self, surface):
        frame = self.module.compose(self.module.render(self.time), self.time)
        _blit_rgb(surface, frame)


class PlushKitten3DScene(_PreviewFrameCache, Scene):
    embedded_code_panel = True
    native_size = (720, 1280)
    source_path = ZEL_ROOT / "6.py"

    def __init__(self, engine):
        super().__init__(engine)
        self.module = _load_source(ROOT / "scenes" / "renderers" / "plush_kitten_preview.py", "phlox_zel_plush_kitten_preview")
        self.full_module = None
        self.time = 0.0
        self._init_preview_cache()

    def update(self, dt):
        self.time = (self.time + max(0.0, min(float(dt), 0.05))) % float(self.module.DUR)

    def draw(self, surface):
        show_code = bool(self.engine.settings.values.get("effects", {}).get("Canlı Kod Paneli", False))
        def render(target, preview_fast):
            if preview_fast:
                if show_code:
                    frame = self.module.frame_image(int(self.time * self.module.FPS), preview_fast=True)
                else:
                    frame = self.module.render(self.time, preview_fast=True)[0]
            else:
                if self.full_module is None:
                    self.full_module = _load_source(self.source_path, "phlox_zel_plush_kitten_full")
                if show_code:
                    frame = self.full_module.frame_image(int(self.time * self.full_module.FPS))
                else:
                    frame = self.full_module.render(self.time)[0]
            _blit_rgb(target, frame, gpu_upscale=preview_fast)
        self._draw_cached(surface, render)


class OceanDrive1986SourceScene(_PreviewFrameCache, Scene):
    embedded_code_panel = True
    native_size = (720, 1280)
    source_path = ZEL_ROOT / "8.py"

    def __init__(self, engine):
        super().__init__(engine)
        self.module = _load_source(ROOT / "scenes" / "renderers" / "ocean_drive_preview.py", "phlox_zel_ocean_drive_1986_preview")
        self.full_module = None
        self.time = 0.0
        self._init_preview_cache()

    def update(self, dt):
        self.time = (self.time + max(0.0, min(float(dt), 0.05))) % float(self.module.DUR)

    def draw(self, surface):
        show_code = bool(self.engine.settings.values.get("effects", {}).get("Canlı Kod Paneli", False))
        def render(target, preview_fast):
            if preview_fast:
                if show_code:
                    frame = self.module.frame_image(int(self.time * self.module.FPS), preview_fast=True)
                else:
                    frame = self.module.render(self.time, preview_fast=True)[0]
            else:
                if self.full_module is None:
                    self.full_module = _load_source(self.source_path, "phlox_zel_ocean_drive_full")
                if show_code:
                    frame = self.full_module.frame_image(int(self.time * self.full_module.FPS))
                else:
                    frame = self.full_module.render(self.time)[0]
            _blit_rgb(target, frame, gpu_upscale=preview_fast)
        self._draw_cached(surface, render)


class TwoOfUsScene(Scene):
    embedded_code_panel = True
    native_size = (720, 1280)
    source_path = ZEL_ROOT / "9.py"

    def __init__(self, engine):
        super().__init__(engine)
        self.module = _load_source(self.source_path, "phlox_zel_two_of_us")
        self.time = 0.0

    def update(self, dt):
        self.time = (self.time + max(0.0, min(float(dt), 0.05))) % float(self.module.DUR)

    def draw(self, surface):
        show_code = bool(self.engine.settings.values.get("effects", {}).get("Canlı Kod Paneli", False))
        if show_code:
            frame = self.module.frame_image(int(self.time * self.module.FPS))
        else:
            frame = self.module.render(self.time)[0]
        _blit_rgb(surface, frame)
