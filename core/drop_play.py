import ast
import importlib.util
import multiprocessing as mp
import os
import queue
import runpy
import sys
import traceback
import uuid
from pathlib import Path
import numpy as np
import pygame


def as_surface(value):
    if isinstance(value, pygame.Surface):
        return value
    if hasattr(value, "convert") and hasattr(value, "size"):
        value = np.asarray(value.convert("RGB"))
    array = np.ascontiguousarray(np.clip(np.asarray(value), 0, 255).astype(np.uint8))
    if array.ndim != 3 or array.shape[2] not in (3, 4):
        raise TypeError("Kare RGB veya RGBA görüntü olmalı.")
    mode = "RGB" if array.shape[2] == 3 else "RGBA"
    return pygame.image.frombuffer(array.tobytes(), (array.shape[1], array.shape[0]), mode).copy()


def pygame_worker(path, frames, events, stop):
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    try:
        import pygame as pg
        pg.init()
        state = {"surface": None}

        def set_mode(size, *args, **kwargs):
            state["surface"] = pg.Surface((max(1, int(size[0])), max(1, int(size[1]))), pg.SRCALPHA, 32)
            return state["surface"]

        def publish(*args, **kwargs):
            surface = state["surface"]
            if surface is None:
                return
            item = (surface.get_size(), pg.image.tostring(surface, "RGB"))
            try:
                frames.put_nowait(item)
            except queue.Full:
                try:
                    frames.get_nowait()
                    frames.put_nowait(item)
                except (queue.Empty, queue.Full):
                    pass

        def get_events(*args, **kwargs):
            result = []
            while True:
                try:
                    item = events.get_nowait()
                except queue.Empty:
                    break
                if item is None:
                    result.append(pg.event.Event(pg.QUIT))
                    break
                result.append(pg.event.Event(item[0], item[1]))
            if stop.is_set() and not any(e.type == pg.QUIT for e in result):
                result.append(pg.event.Event(pg.QUIT))
            return result

        pg.display.set_mode = set_mode
        pg.display.flip = publish
        pg.display.update = publish
        pg.display.get_surface = lambda: state["surface"]
        pg.display.set_caption = lambda *a, **k: None
        pg.event.get = get_events
        pg.quit = lambda: None
        pg.display.quit = lambda: None
        runpy.run_path(path, run_name="__main__")
    except BaseException:
        try:
            frames.put_nowait(("error", traceback.format_exc()))
        except queue.Full:
            pass


class PygameProcess:
    def __init__(self, path):
        ctx = mp.get_context("spawn")
        self.frames, self.events, self.stop_event = ctx.Queue(1), ctx.Queue(), ctx.Event()
        self.process = ctx.Process(target=pygame_worker, args=(str(path), self.frames, self.events, self.stop_event), daemon=True)
        self.latest = None
        self.native_size = None
        self.error = None
        self.process.start()

    def update(self, dt):
        while True:
            try:
                item = self.frames.get_nowait()
            except queue.Empty:
                break
            if item[0] == "error":
                self.error = item[1]
            else:
                size, data = item
                self.latest = pygame.image.frombuffer(data, size, "RGB").copy()
                self.native_size = size

    def draw(self, surface):
        if self.error:
            raise RuntimeError(self.error)
        if self.latest:
            surface.blit(pygame.transform.smoothscale(self.latest, surface.get_size()), (0, 0))

    def send_event(self, event):
        try:
            self.events.put_nowait((event.type, dict(getattr(event, "dict", {}))))
        except Exception:
            pass

    def close(self):
        self.stop_event.set()
        try:
            self.events.put_nowait(None)
        except Exception:
            pass
        self.process.join(1.5)
        if self.process.is_alive():
            self.process.terminate()
            self.process.join(1)
        self.frames.close()
        self.events.close()


class ModuleAdapter:
    def __init__(self, path):
        self.path = Path(path)
        self.elapsed = 0.0
        self.native_size = None
        self.legacy_surface = None
        self.originals = (pygame.display.set_mode, pygame.display.flip, pygame.display.update, pygame.display.get_surface, pygame.display.set_caption)
        pygame.display.set_mode = self.capture_set_mode
        pygame.display.flip = lambda *a, **k: None
        pygame.display.update = lambda *a, **k: None
        pygame.display.get_surface = lambda: self.legacy_surface
        pygame.display.set_caption = lambda *a, **k: None
        try:
            name = "drop_play_" + uuid.uuid4().hex
            spec = importlib.util.spec_from_file_location(name, self.path)
            self.module = importlib.util.module_from_spec(spec)
            sys.modules[name] = self.module
            spec.loader.exec_module(self.module)
        finally:
            pygame.display.set_mode, pygame.display.flip, pygame.display.update, pygame.display.get_surface, pygame.display.set_caption = self.originals
        if not any(callable(getattr(self.module, n, None)) for n in ("grid", "render_frame", "draw")):
            raise TypeError("grid/paint, render_frame veya draw arayüzü bulunamadı.")

    def capture_set_mode(self, size, *args, **kwargs):
        self.legacy_surface = pygame.Surface((int(size[0]), int(size[1])), pygame.SRCALPHA, 32)
        return self.legacy_surface

    def update(self, dt):
        self.elapsed += max(0.0, float(dt))
        callback = getattr(self.module, "update", None)
        if callable(callback):
            callback(float(dt))

    def draw(self, surface):
        m = self.module
        if callable(getattr(m, "grid", None)) and callable(getattr(m, "paint", None)):
            rows = int(getattr(m, "ROWS_CODE", getattr(m, "ROWS_FULL", 48)))
            frame = as_surface(m.paint(*m.grid(self.elapsed, rows)))
        elif callable(getattr(m, "render_frame", None)):
            frame = as_surface(m.render_frame(self.elapsed))
        else:
            m.draw(surface)
            if self.legacy_surface is not None and self.legacy_surface is not surface:
                frame = self.legacy_surface
            else:
                return
        self.native_size = frame.get_size()
        surface.blit(pygame.transform.smoothscale(frame, surface.get_size()), (0, 0))

    def close(self):
        pass


class DropPlayEngine:
    def __init__(self, surface):
        self.surface = surface
        self.adapter = None
        self.path = None
        self.elapsed = 0.0

    def load(self, path):
        path = Path(path).expanduser().resolve()
        if path.suffix.lower() != ".py" or not path.is_file():
            raise ValueError("Mevcut bir .py dosyası seçin.")
        self.close()
        tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
        names = {n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
        if names.intersection({"grid", "render_frame", "draw"}):
            self.adapter = ModuleAdapter(path)
        else:
            self.adapter = PygameProcess(path)
        self.path = path
        self.elapsed = 0.0

    def update(self, dt):
        if self.adapter:
            self.elapsed += dt
            self.adapter.update(dt)

    def draw(self, surface):
        if self.adapter:
            self.adapter.draw(surface)

    @property
    def native_size(self):
        return getattr(self.adapter, "native_size", None) if self.adapter else None

    def send_event(self, event):
        if isinstance(self.adapter, PygameProcess):
            self.adapter.send_event(event)

    def close(self):
        if self.adapter:
            self.adapter.close()
        self.adapter = None
        self.path = None
        self.elapsed = 0.0
