from pathlib import Path
from urllib.request import Request, urlopen
import shutil
import pygame

ROOT = Path(__file__).resolve().parent
FONT_DIR = ROOT / "fonts"
FONTS = {
    "Inter-Medium.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/inter/Inter%5Bopsz%2Cwght%5D.ttf",
    "JetBrainsMono-Regular.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf",
}
LICENSES = {
    "OFL-Inter.txt": "https://raw.githubusercontent.com/google/fonts/main/ofl/inter/OFL.txt",
    "OFL-JetBrainsMono.txt": "https://raw.githubusercontent.com/google/fonts/main/ofl/jetbrainsmono/OFL.txt",
}

def download_fonts(timeout=8):
    FONT_DIR.mkdir(parents=True, exist_ok=True)
    results = {}
    for name, url in FONTS.items():
        target = FONT_DIR / name
        if target.is_file() and target.stat().st_size > 10000:
            results[name] = target
            continue
        try:
            request = Request(url, headers={"User-Agent": "PhloxVisualStudio/7.0"})
            with urlopen(request, timeout=timeout) as response:
                data = response.read()
            if len(data) < 10000:
                raise ValueError("font response was unexpectedly small")
            variable_path = FONT_DIR / (name.replace(".ttf", "-Variable.ttf"))
            variable_path.write_bytes(data)
            try:
                from fontTools.ttLib import TTFont
                from fontTools.varLib.instancer import instantiateVariableFont
                font = TTFont(str(variable_path))
                axes = {"wght": 500, "opsz": 14} if name.startswith("Inter") else {"wght": 400}
                static_font = instantiateVariableFont(font, axes, inplace=True)
                static_font.save(str(target))
                variable_path.unlink(missing_ok=True)
            except ImportError:
                target.write_bytes(data)
            results[name] = target
        except Exception:
            results[name] = None
    for name, url in LICENSES.items():
        target = FONT_DIR / name
        if not target.is_file():
            try:
                request = Request(url, headers={"User-Agent": "PhloxVisualStudio/7.0"})
                with urlopen(request, timeout=timeout) as response:
                    target.write_bytes(response.read())
            except Exception:
                pass
    return results

def resolve_font(name):
    path = FONT_DIR / name
    return str(path) if path.is_file() else None

def pygame_font(name, size):
    path = resolve_font(name)
    try:
        return pygame.font.Font(path, size) if path else pygame.font.Font(None, size)
    except (OSError, pygame.error):
        return pygame.font.Font(None, size)

if __name__ == "__main__":
    download_fonts()
