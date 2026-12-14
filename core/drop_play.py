import ast
import importlib.util
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
IMAGE_GLOBALS = ("IMAGE_PATH", "IMG_PATH", "PHOTO_PATH", "SOURCE_IMAGE")
IMAGE_REFERENCE = re.compile(r"""(?i)(?:["'])([^"'\r\n]+\.(?:jpg|jpeg|png|webp))(?:["'])""")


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


class DummyOptionalModule(type(sys)):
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


def _image_references(path):
    source = Path(path).read_text(encoding="utf-8-sig", errors="replace")
    references = set(IMAGE_REFERENCE.findall(source)) | set(re.findall(r'(?i)([A-Za-z0-9_./-]+\.(?:jpg|jpeg|png|webp))', source))
    if Path(path).suffix.lower() == ".py":
        try:
            tree = ast.parse(source)
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    value = node.value.strip()
                    if Path(value).suffix.lower() in IMAGE_EXTENSIONS and len(value) < 300:
                        references.add(value)
        except SyntaxError:
            pass
    return references


class ProcessAdapter:
    def __init__(self, path, image_path=None, force_wide=False):
        self.path = Path(path).expanduser().resolve()
        if not self.path.is_file():
            raise FileNotFoundError(self.path)
        suffix = self.path.suffix.lower()
        if suffix not in (".py", ".bat"):
            raise ValueError("Yalnızca .py ve .bat dosyaları çalıştırılabilir.")
        self.image_path = str(Path(image_path).expanduser().resolve()) if image_path else None
        self.created_images = []
        env = os.environ.copy()
        env["PHLOX_IMAGE_PATH"] = self.image_path or ""
        env["PYTHONUTF8"] = "1"
        env["PYTHONUNBUFFERED"] = "1"
        env["PHLOX_FORCE_16_9"] = "1" if force_wide else "0"
        self.force_wide = bool(force_wide)
        self._prepare_images()
        if suffix == ".py":
            executable = sys.executable
            if getattr(sys, "frozen", False):
                executable = shutil.which("python.exe") or shutil.which("python")
                if not executable:
                    self._cleanup_images()
                    raise FileNotFoundError("Gerçek python.exe bulunamadı. Python 3 kurulumu PATH üzerinde olmalı.")
            elif Path(executable).name.lower() in ("pythonw.exe", "pythonw"):
                executable = str(Path(executable).with_name("python.exe"))
            command = [executable, "-c", "import ast, sys\nfrom pathlib import Path\np = Path(sys.argv[1]).resolve()\nsys.argv = [str(p)]\nsys.path.insert(0, str(p.parent))\nt = ast.parse(p.read_text(encoding='utf-8-sig'), filename=str(p))\ndef names(target):\n    if isinstance(target, ast.Name): return [target.id.upper()]\n    if isinstance(target, (ast.Tuple, ast.List)): return sum((names(x) for x in target.elts), [])\n    return []\nfor node in t.body:\n    if isinstance(node, ast.Assign):\n        ns = sum((names(x) for x in node.targets), [])\n        if isinstance(node.value, (ast.Tuple, ast.List)) and len(node.value.elts) == len(ns):\n            for i, n in enumerate(ns):\n                if n in ('W', 'WIDTH'): node.value.elts[i] = ast.Constant(1920)\n                elif n in ('H', 'HEIGHT'): node.value.elts[i] = ast.Constant(1080)\n        elif len(ns) == 1:\n            if ns[0] in ('W', 'WIDTH'): node.value = ast.Constant(1920)\n            elif ns[0] in ('H', 'HEIGHT'): node.value = ast.Constant(1080)\n    elif isinstance(node, ast.AnnAssign):\n        ns = names(node.target)\n        if len(ns) == 1 and ns[0] in ('W', 'WIDTH'): node.value = ast.Constant(1920)\n        elif len(ns) == 1 and ns[0] in ('H', 'HEIGHT'): node.value = ast.Constant(1080)\nast.fix_missing_locations(t)\nexec(compile(t, str(p), 'exec'), {'__name__':'__main__', '__file__':str(p), '__package__':None})", str(self.path)] if self.force_wide else [executable, str(self.path)]
        else:
            if os.name != "nt":
                self._cleanup_images()
                raise OSError(".bat dosyaları yalnızca Windows üzerinde çalıştırılabilir.")
            command = [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/c", str(self.path)]
        options = {"cwd": str(self.path.parent), "env": env}
        if os.name == "nt":
            options["creationflags"] = subprocess.CREATE_NEW_CONSOLE
        else:
            options["start_new_session"] = True
        try:
            self.process = subprocess.Popen(command, **options)
        except BaseException:
            self._cleanup_images()
            raise

    def _prepare_images(self):
        if not self.image_path or not Path(self.image_path).is_file():
            return
        for reference in _image_references(self.path):
            relative = Path(reference)
            if relative.is_absolute() or ".." in relative.parts:
                continue
            target = (self.path.parent / relative).resolve()
            try:
                target.relative_to(self.path.parent)
            except ValueError:
                continue
            if target.exists():
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(self.image_path, target)
            self.created_images.append(target)

    def _cleanup_images(self):
        for path in self.created_images:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
        self.created_images.clear()

    @property
    def alive(self):
        return self.process.poll() is None

    def close(self):
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=2)
        self._cleanup_images()


class DropPlayEngine:
    def __init__(self, surface=None):
        self.surface = surface
        self.adapter = None
        self.path = None
        self.image_path = None
        self.elapsed = 0.0

    def load(self, path, image_path=None, force_wide=False):
        path = Path(path).expanduser().resolve()
        if path.suffix.lower() not in (".py", ".bat") or not path.is_file():
            raise ValueError("Mevcut bir .py veya .bat dosyası seçin.")
        self.close()
        self.image_path = str(Path(image_path).expanduser().resolve()) if image_path else None
        self.adapter = ProcessAdapter(path, self.image_path, force_wide=force_wide)
        self.path = path
        self.elapsed = 0.0

    def bind_image(self, image_path, force_wide=False):
        if not self.path:
            raise RuntimeError("Önce bir .py veya .bat projesi çalıştırın.")
        image_path = Path(image_path).expanduser().resolve()
        if image_path.suffix.lower() not in IMAGE_EXTENSIONS or not image_path.is_file():
            raise ValueError("JPG, PNG veya WEBP görsel seçin.")
        path = self.path
        self.image_path = str(image_path)
        self.load(path, self.image_path, force_wide=force_wide)

    def update(self, dt):
        self.elapsed += max(0.0, float(dt))
        if self.adapter and not self.adapter.alive:
            self.adapter.close()
            self.adapter = None
            self.path = None

    def draw(self, surface):
        return None

    @property
    def native_size(self):
        return None

    def send_event(self, event):
        return None

    def close(self):
        if self.adapter:
            self.adapter.close()
        self.adapter = None
        self.path = None
        self.elapsed = 0.0
