import ast
import builtins
import importlib.util
import multiprocessing as mp
import os
import queue
import runpy
import sys
import traceback
import uuid
import types
from pathlib import Path
import numpy as np
import pygame

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
IMAGE_GLOBALS = ("IMAGE_PATH", "IMG_PATH", "PHOTO_PATH", "SOURCE_IMAGE")


class DummyOptionalValue:
    def __getattr__(self, name):
        return self

    def __call__(self, *args, **kwargs):
        return self

    def __await__(self):
        async def empty():
            return self
        return empty().__await__()

    def __iter__(self):
        return iter(())

    def __bool__(self):
        return False

    def __getitem__(self, key):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False


class DummyOptionalModule(types.ModuleType):
    def __getattr__(self, name):
        return DummyOptionalValue()


def install_missing_optional_modules(source, project_dir):
    tree = ast.parse(source)
    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)
    project_dir = Path(project_dir)
    roots = sorted({name.split(".")[0] for name in imports})
    missing = []
    for root in roots:
        if root in sys.modules or root in sys.stdlib_module_names:
            continue
        try:
            spec = importlib.util.find_spec(root)
        except (ImportError, ValueError, ModuleNotFoundError):
            spec = None
        if spec is None and not (project_dir / (root + ".py")).exists() and not (project_dir / root).is_dir():
            missing.append(root)
    for root in missing:
        module = DummyOptionalModule(root)
        module.__path__ = []
        sys.modules[root] = module
    for name in sorted({name for name in imports if name.split(".")[0] in missing}, key=lambda value: (value.count("."), value)):
        parts = name.split(".")
        for index in range(2, len(parts) + 1):
            dotted = ".".join(parts[:index])
            if dotted not in sys.modules:
                module = DummyOptionalModule(dotted)
                module.__path__ = []
                sys.modules[dotted] = module
            parent = sys.modules[".".join(parts[:index - 1])]
            setattr(parent, parts[index - 1], sys.modules[dotted])
    return tuple(missing)


def resolve_image(path, bound):
    candidate = Path(path).expanduser() if isinstance(path, (str, os.PathLike)) else None
    if candidate is not None and candidate.exists():
        return str(candidate)
    if bound and candidate is not None and candidate.suffix.lower() in IMAGE_EXTENSIONS:
        return str(bound)
    return path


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


def pygame_worker(path, image_path, frames, events, stop):
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    try:
        os.chdir(str(Path(path).resolve().parent))
        sys.path.insert(0, os.getcwd())
        if image_path:
            os.environ["PHLOX_IMAGE_PATH"] = str(image_path)
        import pygame as pg
        pg.init()
        original_load = pg.image.load
        pg.image.load = lambda filename, *a, **k: original_load(resolve_image(filename, image_path), *a, **k)
        original_open = builtins.open
        original_path_open = Path.open
        builtins.open = lambda file, *a, **k: original_open(resolve_image(file, image_path), *a, **k)
        Path.open = lambda path_obj, *a, **k: original_path_open(Path(resolve_image(path_obj, image_path)), *a, **k)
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
        namespace = {"__name__": "__main__", "__file__": str(Path(path).resolve())}
        if image_path:
            namespace.update({key: str(image_path) for key in IMAGE_GLOBALS})
        source = Path(path).read_text(encoding="utf-8-sig")
        install_missing_optional_modules(source, Path(path).resolve().parent)
        exec(compile(source, path, "exec"), namespace)
    except BaseException:
        try:
            frames.put_nowait(("error", traceback.format_exc()))
        except queue.Full:
            pass


class PygameProcess:
    def __init__(self, path, image_path=None):
        ctx = mp.get_context("spawn")
        self.frames, self.events, self.stop_event = ctx.Queue(1), ctx.Queue(), ctx.Event()
        self.process = ctx.Process(target=pygame_worker, args=(str(path), image_path, self.frames, self.events, self.stop_event), daemon=True)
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
    def __init__(self, path, image_path=None):
        self.path = Path(path).resolve()
        self.image_path = str(Path(image_path).resolve()) if image_path else None
        self.elapsed = 0.0
        self.native_size = None
        self.legacy_surface = None
        self.cwd = os.getcwd()
        self.old_path = list(sys.path)
        self.old_image_env = os.environ.get("PHLOX_IMAGE_PATH")
        os.chdir(str(self.path.parent))
        sys.path.insert(0, str(self.path.parent))
        if self.image_path:
            os.environ["PHLOX_IMAGE_PATH"] = self.image_path
        self.originals = (pygame.display.set_mode, pygame.display.flip, pygame.display.update, pygame.display.get_surface, pygame.display.set_caption)
        self.original_load = pygame.image.load
        self.original_open = builtins.open
        self.original_path_open = Path.open
        pygame.display.set_mode = self.capture_set_mode
        pygame.display.flip = lambda *a, **k: None
        pygame.display.update = lambda *a, **k: None
        pygame.display.get_surface = lambda: self.legacy_surface
        pygame.display.set_caption = lambda *a, **k: None
        pygame.image.load = lambda filename, *a, **k: self.original_load(resolve_image(filename, self.image_path), *a, **k)
        builtins.open = lambda file, *a, **k: self.original_open(resolve_image(file, self.image_path), *a, **k)
        Path.open = lambda path_obj, *a, **k: self.original_path_open(Path(resolve_image(path_obj, self.image_path)), *a, **k)
        try:
            name = "drop_play_" + uuid.uuid4().hex
            spec = importlib.util.spec_from_file_location(name, self.path)
            self.module = importlib.util.module_from_spec(spec)
            sys.modules[name] = self.module
            spec.loader.exec_module(self.module)
            if not any(callable(getattr(self.module, n, None)) for n in ("grid", "render_frame", "draw")):
                raise TypeError("grid/paint, render_frame veya draw arayüzü bulunamadı.")
            if self.image_path:
                for key in IMAGE_GLOBALS:
                    if key in vars(self.module):
                        setattr(self.module, key, self.image_path)
        except BaseException:
            self.restore_display_hooks()
            os.chdir(self.cwd)
            sys.path[:] = self.old_path
            raise
        else:
            self.restore_display_hooks()
    def restore_display_hooks(self):
        pygame.display.set_mode, pygame.display.flip, pygame.display.update, pygame.display.get_surface, pygame.display.set_caption = self.originals
        pygame.image.load = self.original_load
        builtins.open = self.original_open
        Path.open = self.original_path_open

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
        os.chdir(self.cwd)
        sys.path[:] = self.old_path


class DropPlayEngine:
    def __init__(self, surface):
        self.surface = surface
        self.adapter = None
        self.path = None
        self.image_path = None
        self.elapsed = 0.0

    def load(self, path, image_path=None):
        path = Path(path).expanduser().resolve()
        if path.suffix.lower() != ".py" or not path.is_file():
            raise ValueError("Mevcut bir .py dosyası seçin.")
        self.close()
        self.image_path = str(Path(image_path).resolve()) if image_path else None
        tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
        names = {n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
        if names.intersection({"grid", "render_frame", "draw"}):
            self.adapter = ModuleAdapter(path, self.image_path)
        else:
            self.adapter = PygameProcess(path, self.image_path)
        self.path = path
        self.elapsed = 0.0

    def bind_image(self, image_path):
        if not self.path:
            raise RuntimeError("Önce bir .py projesi çalıştırın.")
        image_path = Path(image_path).expanduser().resolve()
        if image_path.suffix.lower() not in IMAGE_EXTENSIONS or not image_path.is_file():
            raise ValueError("JPG, PNG veya WEBP görsel seçin.")
        self.image_path = str(image_path)
        os.environ["PHLOX_IMAGE_PATH"] = self.image_path
        self.load(self.path, self.image_path)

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
